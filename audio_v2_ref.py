"""Reference audio layer v2: keyed header (V8-1) + sync marker and Reed-Solomon ECC (V8-6).

Layout: frame 0 guard (unused) | frame 1 sync marker | frames 2.. data slots.
Data slots: header = first 64 slots of perm(K_hdr), body = perm(K_perm) over the rest.
"""
import hashlib
import hmac
import os

import numpy as np
from scipy.fft import dct, idct

from audio_ecc import (SYNC_BITS, EccError, SyncError, bits_to_bytes,
                       bytes_to_bits, coded_len, derive_sync, find_sync,
                       rs_decode, rs_encode)

N = 512              # frame size in samples
BAND_LO = 40         # first mid-band DCT coefficient used
BPF = 64             # embedded bits per frame
STEP = 40.0          # QIM step
HDR_LEN = 8
VERSION = 2
PEAK_LIMIT = 32000   # clipping guard
MODES = {"pqc": 0, "hybrid-x25519": 1, "hybrid-qkdsim": 2}
MODE_NAMES = {v: k for k, v in MODES.items()}
assert SYNC_BITS == BPF


class AudioFormatError(Exception):
    """Input audio is not mono 16-bit integer PCM."""


class HeaderError(Exception):
    """Header is invalid (wrong key, damaged or no hidden data)."""


class CapacityError(Exception):
    """Payload does not fit; nothing was written."""


def derive_audio_keys(ss: bytes):
    def kdf(label: bytes) -> bytes:
        return hmac.new(ss, label, hashlib.sha256).digest()[:16]
    return kdf(b"hdr-pos"), kdf(b"body-perm"), kdf(b"hdr-mask")


def _perm(key: bytes, n: int) -> np.ndarray:
    seed = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
    return np.random.default_rng(seed).permutation(n)


def _mask(k_mask: bytes) -> bytes:
    return hmac.new(k_mask, b"mask", hashlib.sha256).digest()[:HDR_LEN]


def _xor(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def _layout(k_hdr: bytes, k_perm: bytes, n_slots: int):
    hdr = _perm(k_hdr, n_slots)[: HDR_LEN * 8]
    free = np.ones(n_slots, dtype=bool)
    free[hdr] = False
    rest = np.flatnonzero(free)
    body = rest[_perm(k_perm, len(rest))]
    return hdr, body


def _validate(samples):
    if not isinstance(samples, np.ndarray):
        raise AudioFormatError("audio must be a numpy array")
    if samples.ndim != 1:
        raise AudioFormatError("stereo/multichannel audio is not supported (use mono)")
    if samples.dtype != np.int16:
        raise AudioFormatError("only 16-bit integer PCM is supported (float rejected)")


def _qim_embed(c, bits):
    off = bits.astype(np.float64) * (STEP / 2)
    return np.round((c - off) / STEP) * STEP + off


def _qim_decode(c):
    d0 = np.abs(c - np.round(c / STEP) * STEP)
    d1 = np.abs(c - (np.round((c - STEP / 2) / STEP) * STEP + STEP / 2))
    return (d1 < d0).astype(np.uint8)


def capacity_bytes(n_samples: int) -> int:
    """Largest container size (bytes) that fits, including RS parity."""
    f = n_samples // N
    if f < 3:
        return 0
    usable = ((f - 2) * BPF - HDR_LEN * 8) // 8
    n = usable
    while n > 0 and coded_len(n) > usable:
        n -= 1
    return n


def embed(samples: np.ndarray, container: bytes, ss: bytes, mode: str = "pqc") -> np.ndarray:
    _validate(samples)
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode}")
    if len(samples) and int(np.abs(samples.astype(np.int32)).max()) > PEAK_LIMIT:
        raise AudioFormatError("clip too loud for safe embedding (clipping guard)")
    k_hdr, k_perm, k_mask = derive_audio_keys(ss)
    f = len(samples) // N
    if f < 3:
        raise CapacityError("clip too short")
    n_slots = (f - 2) * BPF
    coded = rs_encode(container)
    if len(coded) * 8 > n_slots - HDR_LEN * 8:
        raise CapacityError(
            f"payload too large: max {capacity_bytes(len(samples))} B, got {len(container)} B")

    header = bytes([VERSION, MODES[mode], 0, 0]) + len(container).to_bytes(4, "big")
    hdr_slots, body_slots = _layout(k_hdr, k_perm, n_slots)
    bits = np.frombuffer(os.urandom(n_slots), dtype=np.uint8) & 1   # random fill
    bits = bits.copy()
    bits[hdr_slots] = bytes_to_bits(_xor(header, _mask(k_mask)))
    bits[body_slots[: len(coded) * 8]] = bytes_to_bits(coded)

    frames = samples[: f * N].reshape(f, N).astype(np.float64)
    x = dct(frames, axis=1, norm="ortho")
    lo, hi = BAND_LO, BAND_LO + BPF
    x[1, lo:hi] = _qim_embed(x[1, lo:hi], derive_sync(k_hdr))
    x[2:, lo:hi] = _qim_embed(x[2:, lo:hi], bits.reshape(f - 2, BPF))
    rec = np.rint(idct(x, axis=1, norm="ortho")).reshape(-1)
    out = samples.copy()
    out[: f * N] = np.clip(rec, -32768, 32767).astype(np.int16)
    return out


def _frame_bits(samples, off):
    frame = samples[off: off + N]
    if len(frame) < N:
        return np.zeros(0, dtype=np.uint8)
    c = dct(frame.astype(np.float64), norm="ortho")[BAND_LO: BAND_LO + BPF]
    return _qim_decode(c)


def extract(samples: np.ndarray, ss: bytes):
    """Returns (mode_name, container_bytes). Raises SyncError, HeaderError, EccError."""
    _validate(samples)
    k_hdr, k_perm, k_mask = derive_audio_keys(ss)
    off = find_sync(lambda o: _frame_bits(samples, o), derive_sync(k_hdr), range(0, N + 1))
    data = samples[off + N:]
    f2 = len(data) // N
    if f2 < 1:
        raise SyncError("no data frames after sync marker")
    x = dct(data[: f2 * N].reshape(f2, N).astype(np.float64), axis=1, norm="ortho")
    bits = _qim_decode(x[:, BAND_LO: BAND_LO + BPF]).reshape(-1)

    hdr_slots, body_slots = _layout(k_hdr, k_perm, f2 * BPF)
    header = _xor(bits_to_bytes(bits[hdr_slots]), _mask(k_mask))
    if header[0] != VERSION or header[1] not in MODE_NAMES:
        raise HeaderError("invalid header (wrong key or no hidden data)")
    n = int.from_bytes(header[4:8], "big")
    if n == 0 or coded_len(n) * 8 > len(body_slots):
        raise HeaderError("invalid payload length in header")
    coded = bits_to_bytes(bits[body_slots[: coded_len(n) * 8]])
    container = rs_decode(coded)
    if len(container) != n:
        raise EccError("length mismatch after ECC")
    return MODE_NAMES[header[1]], container
