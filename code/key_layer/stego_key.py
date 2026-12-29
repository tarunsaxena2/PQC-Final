"""Secret stego key (Week 6, F-11). Owner: Vaibhav Gautam; used by the audio layer (Yatharth).

32 random bytes shared in advance over a trusted channel. It decides where the header sits, so that
knowing the receiver's public key is no longer enough to find it. It is NOT an encryption key.

    file = b"PQSTEGK1" | key(32) | SHA-256(previous bytes)[:4]     (the check detects damage only)
"""
from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path

from .interface import KeyLayerError

MAGIC, KEY_LEN = b"PQSTEGK1", 32
SEED_LABEL = b"PQC-STEGO header-position v3"


def write_stego_key(path, overwrite: bool = False) -> Path:
    p = Path(path)
    body = MAGIC + os.urandom(KEY_LEN)
    try:
        with p.open("wb" if overwrite else "xb") as f:
            f.write(body + hashlib.sha256(body).digest()[:4])
    except FileExistsError:
        raise KeyLayerError(f"{p.name} already exists") from None
    except OSError:
        raise KeyLayerError("cannot write the stego key file") from None
    return p


def read_stego_key(path) -> bytes:
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise KeyLayerError("stego key file cannot be read") from None
    n = len(MAGIC) + KEY_LEN
    if len(raw) != n + 4 or raw[:len(MAGIC)] != MAGIC or hashlib.sha256(raw[:n]).digest()[:4] != raw[n:]:
        raise KeyLayerError("not a valid stego key file")
    return raw[len(MAGIC):n]


def position_seed(stego_key: bytes, ek: bytes) -> bytes:
    """16-byte seed for the header positions; replaces audio_v2.header_seed(ek)."""
    if len(stego_key) != KEY_LEN:
        raise KeyLayerError("stego key must be 32 bytes")
    return hmac.new(stego_key, SEED_LABEL + hashlib.sha256(bytes(ek)).digest(), hashlib.sha256).digest()[:16]
