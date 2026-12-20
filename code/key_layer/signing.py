"""ML-DSA signing of the receiver's public key ek (V7 demo; FIPS 204 through liboqs).

Fixes the 'key exchange is not authentication' gap: the receiver signs ek with a long-term
signing key; the sender checks the signature with the receiver's verification key, which it
must obtain over a trusted channel (compare its fingerprint). A substituted ek is rejected.
The signed message is domain-separated and bound to the ML-KEM level.
"""
from __future__ import annotations

import hashlib

from .interface import KeyLayerError
from .oqs_probe import load_oqs

DEFAULT_ALG = "ML-DSA-65"
DOMAIN = b"PQC-STEGO ek-signature v1"


def _oqs():
    try:
        oqs = load_oqs()
    except Exception as exc:
        raise KeyLayerError(f"liboqs-python is not available: {exc.__class__.__name__}") from None
    return oqs


def message_for(ek: bytes, level: int) -> bytes:
    return DOMAIN + level.to_bytes(2, "big") + hashlib.sha256(bytes(ek)).digest()


def available() -> bool:
    try:
        return DEFAULT_ALG in _oqs().get_enabled_sig_mechanisms()
    except Exception:
        return False


def generate_signing_keys(alg: str = DEFAULT_ALG):
    """-> (verification_key, signing_key) as bytes. The signing key is secret."""
    oqs = _oqs()
    with oqs.Signature(alg) as s:
        vk = s.generate_keypair()
        sk = s.export_secret_key()
    return bytes(vk), bytes(sk)


def sign_ek(signing_key: bytes, ek: bytes, level: int, alg: str = DEFAULT_ALG) -> bytes:
    with _oqs().Signature(alg, signing_key) as s:
        return bytes(s.sign(message_for(ek, level)))


def verify_ek(verification_key: bytes, ek: bytes, level: int, signature: bytes, alg: str = DEFAULT_ALG) -> bool:
    """True only if the signature is valid for exactly this ek and level. Never raises on bad input."""
    try:
        with _oqs().Signature(alg) as s:
            return bool(s.verify(message_for(ek, level), bytes(signature), bytes(verification_key)))
    except KeyLayerError:
        raise
    except Exception:
        return False


def fingerprint(verification_key: bytes) -> str:
    """Short hex fingerprint to compare over a trusted channel (first 16 bytes of SHA-256)."""
    h = hashlib.sha256(bytes(verification_key)).hexdigest()[:32]
    return "-".join(h[i:i + 4] for i in range(0, 32, 4))
