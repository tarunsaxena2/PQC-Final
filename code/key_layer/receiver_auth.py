"""Receiver public-key check (Week 6, F-04). Owner: Vaibhav Gautam.

The receiver signs the .ek file with a long-term ML-DSA identity key. The sender pins the matching
.sigvk after comparing its fingerprint by phone or in person, then verifies before encapsulating.

    <name>.ek.sig   b"PQRS" | version(1) | alg_id(1) | ML-DSA signature
"""
from __future__ import annotations

from pathlib import Path

from .dk_storage import read_ek
from .sender_auth import MSG_NO_PIN, SIG_ALGS, PinnedVerifier, PinStore, SenderAuthError

MAGIC, VERSION = b"PQRS", 1
DOMAIN = b"PQC-STEGO receiver-key v1"


class ReceiverAuthError(SenderAuthError):
    pass


def default_sig_path(ek_path) -> Path:
    return Path(str(ek_path) + ".sig")


def _message(level: int, ek: bytes) -> bytes:
    return DOMAIN + level.to_bytes(2, "big") + len(ek).to_bytes(4, "big") + bytes(ek)


def sign_receiver_key(ek_path, signer, sig_path=None, overwrite: bool = False) -> Path:
    """signer is a sender_auth.Signer holding the receiver's identity key."""
    level, ek = read_ek(ek_path)
    out = Path(sig_path) if sig_path else default_sig_path(ek_path)
    if out.exists() and not overwrite:
        raise ReceiverAuthError(f"{out.name} already exists")
    sig = signer.sign(_message(level, ek))
    out.write_bytes(MAGIC + bytes([VERSION, SIG_ALGS[signer.alg][0]]) + sig)
    return out


def verify_receiver_key(ek_path, pin_store, name: str, sig_path=None):
    """-> (level, ek bytes) that were verified. Raises ReceiverAuthError otherwise."""
    path = Path(sig_path) if sig_path else default_sig_path(ek_path)
    try:
        data = path.read_bytes()
    except OSError:
        raise ReceiverAuthError("receiver key signature file cannot be read") from None
    try:
        verifier = PinnedVerifier(PinStore(pin_store), name)
    except SenderAuthError as exc:
        msg = str(exc)
        if msg == MSG_NO_PIN:
            msg = "no pinned key for this receiver name"
        raise ReceiverAuthError(msg) from None
    level, ek = read_ek(ek_path)
    if (data[:6] != MAGIC + bytes([VERSION, SIG_ALGS[verifier.alg][0]])
            or not verifier.verify(_message(level, ek), data[6:])):
        raise ReceiverAuthError("receiver key is NOT verified: wrong key, wrong signature or wrong name")
    return level, ek
