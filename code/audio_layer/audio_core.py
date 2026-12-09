"""Audio layer: QIM on mid-band DCT, dither, keyed permutation, clipping guard.

Frozen two-phase interface:
  embed_header / extract_header : fixed sequential positions, no key
  embed_body   / extract_body   : keyed-permuted positions, header positions skipped
  capacity(clip)                : total capacity in bytes
Values FRAME, LO, HI, DELTA match code/pqc_stego_benchmark.py (provisional until E6).
Week 2 Day 3: dither on/off switch and clipping guard added (defaults keep old behaviour).
"""
import numpy as np
from scipy.fft import dct, idct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

FRAME, LO, HI, DELTA = 1024, 32, 512, 6.0
BAND = HI - LO
INT16_MAX, INT16_MIN = 32767, -32768


class PayloadTooLargeError(ValueError):
    pass


class ClippingError(ValueError):
    """Embedding would push samples outside the int16 range (bits would be corrupted)."""


def capacity(clip, step=DELTA):
    """Total capacity in bytes (header + body): frames * band coefficients / 8."""
    return (len(clip) // FRAME) * BAND // 8


def perm_from_key(k_perm, m):
    """pi = argsort( AES-128-CTR_{K_perm}(0) read as m uint64 values )."""
    if len(k_perm) != 16:
        raise ValueError("k_perm must be 16 bytes")
    enc = Cipher(algorithms.AES(bytes(k_perm)), modes.CTR(b"\x00" * 16)).encryptor()
    ks = enc.update(bytes(8 * m))
    return np.argsort(np.frombuffer(ks, dtype=np.uint64), kind="stable")


def _bits(data):
    return np.unpackbits(np.frombuffer(bytes(data), dtype=np.uint8))


def _transform(clip):
    F = len(clip) // FRAME
    X = dct(clip[:F * FRAME].reshape(F, FRAME).astype(np.float64),
            type=2, norm="ortho", axis=1)
    return F, X


def _qim_set(X, F, pos, bits, step):
    flat = X[:, LO:HI].reshape(-1).copy()
    v = flat[pos] / step
    q = np.rint(v)
    wrong = (q % 2).astype(np.int8) != bits
    q = np.where(wrong, q + np.where(v >= q, 1.0, -1.0), q)
    flat[pos] = q * step
    X[:, LO:HI] = flat.reshape(F, BAND)


def clipping_count(y):
    """Number of samples that would fall outside int16 after rounding."""
    r = np.rint(y)
    return int(np.sum((r > INT16_MAX) | (r < INT16_MIN)))


def _write(clip, X, F, dither_seed, dither=True, guard=True):
    y = idct(X, type=2, norm="ortho", axis=1)
    if dither:
        # sub-LSB dither: uniform +/-0.5 before rounding to int16
        y = y + np.random.default_rng(dither_seed).uniform(-0.5, 0.5, y.shape)
    n_clip = clipping_count(y)
    if guard and n_clip:
        raise ClippingError(f"{n_clip} samples would clip; no output produced")
    out = clip.copy()
    out[:F * FRAME] = np.clip(np.rint(y), INT16_MIN, INT16_MAX).astype(np.int16).reshape(-1)
    return out


def _read(stego, pos, step):
    F, X = _transform(stego)
    flat = X[:, LO:HI].reshape(-1)
    return (np.rint(flat[pos] / step) % 2).astype(np.uint8)


def _body_positions(n_frames, k_perm, header_len):
    perm = perm_from_key(k_perm, n_frames * BAND)
    return perm[perm >= 8 * header_len]


def embed_header(clip, header, step=DELTA, dither_seed=1, dither=True, guard=True):
    bits = _bits(header)
    F, X = _transform(clip)
    if len(bits) > F * BAND:
        raise PayloadTooLargeError("header larger than clip capacity")
    _qim_set(X, F, np.arange(len(bits)), bits, step)
    return _write(clip, X, F, dither_seed, dither, guard)


def extract_header(stego, n_bytes, step=DELTA):
    bits = _read(stego, np.arange(8 * n_bytes), step)
    return np.packbits(bits).tobytes()


def embed_body(clip, body, k_perm, step=DELTA, header_len=0, dither_seed=2,
               dither=True, guard=True):
    bits = _bits(body)
    F, X = _transform(clip)
    pos = _body_positions(F, k_perm, header_len)
    if len(bits) > len(pos):
        raise PayloadTooLargeError(
            f"body {len(bits) // 8} B exceeds free capacity {len(pos) // 8} B")
    _qim_set(X, F, pos[:len(bits)], bits, step)
    return _write(clip, X, F, dither_seed, dither, guard)


def extract_body(stego, k_perm, step=DELTA, header_len=0, body_len=0):
    F = len(stego) // FRAME
    pos = _body_positions(F, k_perm, header_len)[:8 * body_len]
    return np.packbits(_read(stego, pos, step)).tobytes()


# ---------------- Week 2 Day 4: capacity before embedding, T10 ----------------
def free_body_bytes(clip, header_len):
    """Bytes left for the body after the header (never negative)."""
    return max(0, capacity(clip) - header_len)


def max_file_bytes(body_capacity, mode="cbc"):
    """Largest plaintext file that fits in a body of body_capacity bytes.

    cbc: body = IV 16 + ciphertext (padded to 16, always 1..16 pad bytes) + HMAC 32
    gcm: body = nonce 12 + ciphertext (no padding) + tag 16
    Returns -1 if even an empty file does not fit.
    """
    if mode == "cbc":
        blocks = (body_capacity - 16 - 32) // 16        # ciphertext blocks that fit
        return -1 if blocks < 1 else (blocks - 1) * 16 + 15
    if mode == "gcm":
        n = body_capacity - 12 - 16
        return -1 if n < 0 else n
    raise ValueError("mode must be 'cbc' or 'gcm'")


def check_fits(clip, header_len, body_len):
    """Raise PayloadTooLargeError BEFORE anything is embedded or written."""
    cap = capacity(clip)
    free = cap - header_len
    if header_len > cap or body_len > free:
        raise PayloadTooLargeError(
            f"payload too large: header {header_len} B + body {body_len} B = "
            f"{header_len + body_len} B, but this clip holds {cap} B "
            f"(free for body: {max(0, free)} B)")
    return free - body_len                               # spare bytes


def embed_all(clip, header, body, k_perm, step=DELTA, out_path=None,
              dither=True, guard=True):
    """Header then body. Checks capacity first. Writes the WAV only on success."""
    import os
    from pathlib import Path
    check_fits(clip, len(header), len(body))
    s = embed_header(clip, header, step, dither=dither, guard=guard)
    s = embed_body(s, body, k_perm, step, len(header), dither=dither, guard=guard)
    if out_path is not None:
        from scipy.io import wavfile
        out_path = Path(out_path)
        tmp = out_path.with_name(out_path.name + ".tmp")
        try:
            wavfile.write(str(tmp), 44100, s)
            os.replace(tmp, out_path)                   # file appears only when complete
        finally:
            if tmp.exists():
                tmp.unlink()
    return s
