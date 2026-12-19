"""Audio layer v2 (Week 5, V8-1 and V8-4). New file: audio_core.py stays frozen (tag audio-layer-final).

V8-1  The header (key blob) no longer sits at the first, fixed positions where a scanner can look for a pattern.
      Its positions come from  header_seed(ek)  = SHA-256("PQCS-v2-header-seed" || ek)[:16], fed to the same
      keyed permutation as the body.  The body skips the header positions, so nothing overlaps.
      Honest limit: the seed comes from the receiver PUBLIC key, so it hides the header from anyone who does not
      know which receiver key was used (a blind scan finds nothing), not from someone who knows the receiver key.
      A stronger option (seed from the KEM shared secret, k_hdr) needs the ciphertext first, i.e. --ct-file.
V8-4  Low-payload policy: at most MAX_EMBED_FRACTION of the capacity may be used (header + body together),
      and inputs must be 16-bit mono integer audio.

Functions (all take int16 mono numpy arrays):
  header_seed(ek_bytes) -> 16 bytes
  validate_clip(clip)                         raises InputValidationError for float, stereo, empty, wrong dtype
  check_policy(clip, header_len, body_len)    raises LowPayloadPolicyError above the allowed fraction
  header_positions(n_frames, seed, header_len)
  embed_all_v2(clip, header, body, k_perm, seed, ...)  -> stego clip
  extract_header_v2(stego, n_bytes, seed)
  extract_body_v2(stego, k_perm, seed, header_len, body_len)
"""
import hashlib

import numpy as np

from audio_layer import audio_core as A

# Provisional value: embed at most half of the capacity. It is a policy constant, not a measured optimum;
# the E5/E9 reruns at several fractions should confirm or lower it. Only a smaller fraction changes the audio less.
MAX_EMBED_FRACTION = 0.5
SEED_LABEL = b"PQCS-v2-header-seed"


class InputValidationError(ValueError):
    """Audio input is not 16-bit mono integer PCM."""


class LowPayloadPolicyError(A.PayloadTooLargeError):
    """The payload fits the clip but is above the allowed embed fraction (V8-4)."""


def header_seed(ek_bytes):
    if not ek_bytes:
        raise ValueError("ek_bytes must not be empty")
    return hashlib.sha256(SEED_LABEL + bytes(ek_bytes)).digest()[:16]


def validate_clip(clip):
    a = np.asarray(clip)
    if a.ndim != 1:
        raise InputValidationError("audio must be mono (one channel); stereo is not supported")
    if a.dtype != np.int16:
        raise InputValidationError("audio must be 16-bit integer PCM; float or other formats are not supported")
    if a.size < A.FRAME:
        raise InputValidationError("audio is too short to hold anything")
    return a


def check_policy(clip, header_len, body_len, fraction=MAX_EMBED_FRACTION):
    cap = A.capacity(clip)
    used = header_len + body_len
    if used > cap * fraction:
        raise LowPayloadPolicyError(
            "low-payload policy: %d B (header %d + body %d) is above %d%% of this clip's capacity of %d B (limit %d B)"
            % (used, header_len, body_len, round(fraction * 100), cap, int(cap * fraction)))
    return int(cap * fraction) - used


def header_positions(n_frames, seed, header_len):
    perm = A.perm_from_key(seed, n_frames * A.BAND)
    return perm[:8 * header_len]


def _body_positions(n_frames, k_perm, hpos):
    perm = A.perm_from_key(k_perm, n_frames * A.BAND)
    mask = np.ones(n_frames * A.BAND, dtype=bool)
    mask[hpos] = False
    return perm[mask[perm]]


def embed_all_v2(clip, header, body, k_perm, seed, step=A.DELTA, dither=True, guard=True, fraction=MAX_EMBED_FRACTION):
    clip = validate_clip(clip)
    A.check_fits(clip, len(header), len(body))
    check_policy(clip, len(header), len(body), fraction)
    F, X = A._transform(clip)
    hpos = header_positions(F, seed, len(header))
    bpos = _body_positions(F, k_perm, hpos)
    bits_b = A._bits(body)
    if len(bits_b) > len(bpos):
        raise A.PayloadTooLargeError("body %d B exceeds free capacity %d B" % (len(bits_b) // 8, len(bpos) // 8))
    A._qim_set(X, F, hpos, A._bits(header), step)
    A._qim_set(X, F, bpos[:len(bits_b)], bits_b, step)
    return A._write(clip, X, F, 1, dither, guard)


def extract_header_v2(stego, n_bytes, seed, step=A.DELTA):
    F = len(stego) // A.FRAME
    return np.packbits(A._read(stego, header_positions(F, seed, n_bytes), step)).tobytes()


def extract_body_v2(stego, k_perm, seed, header_len, body_len, step=A.DELTA):
    F = len(stego) // A.FRAME
    bpos = _body_positions(F, k_perm, header_positions(F, seed, header_len))[:8 * body_len]
    return np.packbits(A._read(stego, bpos, step)).tobytes()
