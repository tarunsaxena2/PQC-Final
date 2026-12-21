"""Adapter: exposes the tool's audio layer (code/audio_layer/audio_v2.py) through the interface used by tools/e_common.py.
Assumption: header = HEADER_LEN pseudo-random bytes (stand-in for the key blob); ECC off; keys derived from a per-trial secret."""
import hashlib
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
from audio_layer import audio_core as A
from audio_layer import audio_v2 as V2

HEADER_LEN = 1088            # CHECK against code/facade_cv2.py (ML-KEM-768 ciphertext size is 1088)
N, BAND_LO, BPF, STEP = A.FRAME, A.LO, A.BAND, A.DELTA
AudioFormatError = V2.InputValidationError
CapacityError = A.PayloadTooLargeError


class HeaderError(ValueError):
    pass


_LEN = {}


def _keys(ss):
    k_perm = hashlib.sha256(b"perm" + ss).digest()[:16]
    ek = hashlib.sha256(b"ek" + ss).digest() * 37          # 1184 bytes, stand-in for the receiver public key
    header = b"".join(hashlib.sha256(b"hdr%d" % i + ss).digest() for i in range(HEADER_LEN // 32 + 1))[:HEADER_LEN]
    return k_perm, V2.header_seed(ek), header


def capacity_bytes(n_samples):
    cap = A.capacity(np.zeros(n_samples, dtype=np.int16))
    return max(0, int(cap * V2.MAX_EMBED_FRACTION) - HEADER_LEN)


def embed(samples, container, ss, mode="pqc"):
    k_perm, seed, header = _keys(ss)
    _LEN[ss] = len(container)
    return V2.embed_all_v2(samples, header, container, k_perm, seed)


def extract(samples, ss):
    k_perm, seed, _ = _keys(ss)
    return "pqc", V2.extract_body_v2(samples, k_perm, seed, HEADER_LEN, _LEN[ss])
