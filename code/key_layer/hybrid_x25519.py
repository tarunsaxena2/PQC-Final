"""Hybrid X25519 + ML-KEM-768 (V6). Both public keys travel in the receiver's key file.

ek_blob = ML-KEM ek (1184 B)  || X25519 public key (32 B)           = 1216 B
dk_blob = ML-KEM dk           || X25519 private key (32 B)           (dk is 2400 B on liboqs / pure)
ct_blob = ML-KEM ct (1088 B)  || sender's ephemeral X25519 pub (32)  = 1120 B
ss      = HKDF-SHA256(ss_mlkem || ss_x25519, info=...) -> 32 B, so derive_keys(ss) works unchanged.

NOTE FOR THE HEADER: in this mode the ciphertext is 1120 B, not 1088 B. The container header
must allow this (Uday). See notes/vaibhav/week2/day2_hybrid_and_bb84.md.
"""
from __future__ import annotations

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .interface import KeyLayerError
from .selector import Backend, select_backend

LEVEL = 768
MLKEM_EK, MLKEM_CT, X_LEN = 1184, 1088, 32
COMBINER_INFO = b"pqc-stego-v1 x25519+mlkem768 combiner"


def _raw_pub(pub) -> bytes:
    return pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def _raw_priv(priv) -> bytes:
    return priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                              serialization.NoEncryption())


def _combine(ss_m: bytes, ss_x: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=COMBINER_INFO).derive(ss_m + ss_x)


def keygen(backend: Backend | None = None):
    b = backend or select_backend("auto", LEVEL)
    ek, dk = b.keygen(LEVEL)
    xs = X25519PrivateKey.generate()
    return bytes(ek) + _raw_pub(xs.public_key()), bytes(dk) + _raw_priv(xs)


def encaps(ek_blob: bytes, backend: Backend | None = None):
    if len(ek_blob) != MLKEM_EK + X_LEN:
        raise KeyLayerError("hybrid encapsulation key must be 1216 bytes")
    b = backend or select_backend("auto", LEVEL)
    ct_m, ss_m = b.encaps(ek_blob[:MLKEM_EK])
    eph = X25519PrivateKey.generate()
    ss_x = eph.exchange(X25519PublicKey.from_public_bytes(ek_blob[MLKEM_EK:]))
    return bytes(ct_m) + _raw_pub(eph.public_key()), _combine(bytes(ss_m), ss_x)


def decaps(dk_blob: bytes, ct_blob: bytes, backend: Backend | None = None):
    if len(ct_blob) != MLKEM_CT + X_LEN or len(dk_blob) <= X_LEN:
        raise KeyLayerError("hybrid key or ciphertext has a wrong length")
    b = backend or select_backend("auto", LEVEL)
    ss_m = b.decaps(dk_blob[:-X_LEN], ct_blob[:MLKEM_CT])
    xs = X25519PrivateKey.from_private_bytes(dk_blob[-X_LEN:])
    ss_x = xs.exchange(X25519PublicKey.from_public_bytes(ct_blob[MLKEM_CT:]))
    return _combine(bytes(ss_m), ss_x)
