"""Audio layer v3 (Week 6): header position from a secret stego key (F-11), sync marker + Reed-Solomon (F-07),
10% payload limit (F-01). audio_core.py and audio_v2.py are unchanged.

Layout: frame 0 guard (unused) | frame 1 sync marker | frames 2.. data (header + body, keyed positions).
Recovers start trims of 0..1023 samples and small bit damage (ECC). End trims, insertions and MP3 stay unsupported.
"""
import hashlib
import hmac

import numpy as np
from reedsolo import RSCodec, ReedSolomonError

from audio_layer import audio_core as A
from audio_layer import audio_v2 as V2

MAX_EMBED_FRACTION = 0.10      # of total capacity (header + body, after ECC). Decision from the Day 1 capacity design.
SYNC_BITS = 64
SYNC_MAX_ERRORS = 8
NSYM, BLOCK = 32, 255          # RS(255,223)

InputValidationError = V2.InputValidationError
LowPayloadPolicyError = V2.LowPayloadPolicyError


class SyncError(ValueError):
    """Sync marker not found (wrong stego key, heavy damage, no hidden data or too much trimming)."""


class EccError(ValueError):
    """Damage is beyond what Reed-Solomon can repair."""


class StegoKeyError(ValueError):
    """The stego key must be exactly 32 bytes."""


def _check_key(k):
    if not isinstance(k, (bytes, bytearray)) or len(k) != 32:
        raise StegoKeyError("stego key must be 32 bytes")


def _kdf(k, label, n):
    return hmac.new(bytes(k), label, hashlib.sha256).digest()[:n]


def header_seed_from_key(stego_key):
    _check_key(stego_key)
    return _kdf(stego_key, b"PQCS-v3-header-pos", 16)


def sync_marker(stego_key):
    _check_key(stego_key)
    return np.unpackbits(np.frombuffer(_kdf(stego_key, b"PQCS-v3-sync", SYNC_BITS // 8), dtype=np.uint8))


def coded_len(n):
    return n + (-(-n // (BLOCK - NSYM))) * NSYM


def rs_encode(data):
    return bytes(RSCodec(NSYM).encode(bytes(data)))


def rs_decode(coded):
    try:
        return bytes(RSCodec(NSYM).decode(bytes(coded))[0])
    except ReedSolomonError as exc:
        raise EccError("too many errors to correct") from exc


def _embed_marker(clip, stego_key, step):
    frame = clip[A.FRAME:2 * A.FRAME]
    F, X = A._transform(frame)
    A._qim_set(X, F, np.arange(SYNC_BITS), sync_marker(stego_key), step)
    return A._write(frame, X, F, 3)


def _marker_at(stego, off, marker, step):
    """(wrong bits, soft distance) of the marker if its frame starts at off; None past the end."""
    frame = stego[off:off + A.FRAME]
    if len(frame) < A.FRAME:
        return None
    _, X = A._transform(frame)
    v = X[0, A.LO:A.LO + SYNC_BITS] / step
    wrong = int(np.count_nonzero((np.rint(v) % 2).astype(np.uint8) != marker))
    lattice = 2 * np.rint((v - marker) / 2) + marker           # nearest point that carries the marker bit
    return wrong, float(np.sum((v - lattice) ** 2))


def find_sync(stego, stego_key, step=A.DELTA):
    """Offset of the marker frame (original frame 1) in a possibly start-trimmed file.

    The marker sits at low frequencies, so on real audio a shift of one sample can still give the same hard bits.
    Among the offsets with few enough wrong bits, the one closest to the lattice is taken.
    """
    marker = sync_marker(stego_key).astype(float)
    best_off, best_soft, best_wrong = None, None, SYNC_BITS
    for off in range(0, A.FRAME + 1):
        found = _marker_at(stego, off, marker, step)
        if found is None:
            break
        wrong, soft = found
        best_wrong = min(best_wrong, wrong)
        if wrong <= SYNC_MAX_ERRORS and (best_soft is None or soft < best_soft):
            best_off, best_soft = off, soft
    if best_off is None:
        raise SyncError("hidden data not found (best marker distance %d)" % best_wrong)
    return best_off


def check_policy(clip, used, fraction=MAX_EMBED_FRACTION):
    cap = A.capacity(clip)
    if used > cap * fraction:
        raise LowPayloadPolicyError(
            "low-payload policy: %d B (header + body after ECC) is above %d%% of this clip's capacity of %d B (limit %d B)"
            % (used, round(fraction * 100), cap, int(cap * fraction)))


def embed_all_v3(clip, header, body, k_perm, stego_key, step=A.DELTA, dither=True, guard=True,
                 fraction=MAX_EMBED_FRACTION, ecc=True):
    clip = V2.validate_clip(clip)
    _check_key(stego_key)
    if len(header) == 0 or len(body) == 0:
        raise ValueError("header and body must not be empty")
    if len(clip) // A.FRAME < 4:
        raise A.PayloadTooLargeError("clip too short")
    h = rs_encode(header) if ecc else bytes(header)
    b = rs_encode(body) if ecc else bytes(body)
    check_policy(clip, len(h) + len(b), fraction)
    data = clip[2 * A.FRAME:]
    A.check_fits(data, len(h), len(b))
    F, X = A._transform(data)
    hpos = V2.header_positions(F, header_seed_from_key(stego_key), len(h))
    bpos = V2._body_positions(F, k_perm, hpos)
    bits_b = A._bits(b)
    if len(bits_b) > len(bpos):
        raise A.PayloadTooLargeError("body %d B exceeds free capacity %d B" % (len(bits_b) // 8, len(bpos) // 8))
    A._qim_set(X, F, hpos, A._bits(h), step)
    A._qim_set(X, F, bpos[:len(bits_b)], bits_b, step)
    data_out = A._write(data, X, F, 1, dither, guard)
    marker_frame = _embed_marker(clip, stego_key, step)
    out = clip.copy()
    out[A.FRAME:2 * A.FRAME] = marker_frame
    out[2 * A.FRAME:] = data_out
    return out


def _prepare(stego, stego_key, header_len, ecc, step):
    stego = V2.validate_clip(stego)
    _check_key(stego_key)
    data = stego[find_sync(stego, stego_key, step) + A.FRAME:]
    F = len(data) // A.FRAME
    if F < 1:
        raise SyncError("no data frames after the sync marker")
    hl = coded_len(header_len) if ecc else header_len
    hpos = V2.header_positions(F, header_seed_from_key(stego_key), hl)
    if len(hpos) != 8 * hl:
        raise SyncError("file too short for the header")
    return data, F, hpos, hl


def extract_header_v3(stego, stego_key, header_len, step=A.DELTA, ecc=True):
    data, F, hpos, hl = _prepare(stego, stego_key, header_len, ecc, step)
    raw = np.packbits(A._read(data, hpos, step)).tobytes()
    return rs_decode(raw) if ecc else raw


def extract_body_v3(stego, k_perm, stego_key, header_len, body_len, step=A.DELTA, ecc=True):
    data, F, hpos, hl = _prepare(stego, stego_key, header_len, ecc, step)
    bl = coded_len(body_len) if ecc else body_len
    bpos = V2._body_positions(F, k_perm, hpos)[:8 * bl]
    if len(bpos) != 8 * bl:
        raise SyncError("file too short for the body")
    raw = np.packbits(A._read(data, bpos, step)).tobytes()
    return rs_decode(raw) if ecc else raw
