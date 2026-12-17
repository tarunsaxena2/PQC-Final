"""Receiver key generation and file-based encapsulation / decapsulation (Week 2 Day 1 + Day 4).

Never prints or logs secrets. dk is always written passphrase-encrypted (scrypt + AES-GCM).
hybrid=True (ML-KEM-768 only; the Week 5 default at 768) makes a hybrid-x25519 key pair: ek file = ML-KEM ek + X25519 public
key (1,216 B); dk file holds the ML-KEM dk + X25519 private key. The ciphertext is then 1,120 B.
"""
from __future__ import annotations

from pathlib import Path

from . import hybrid_x25519 as H
from .dk_storage import (DEFAULT_LOG2_N, read_dk_encrypted, read_ek, restrict_acl, write_dk_encrypted,
                         write_ek)
from .interface import FIPS203_SIZES, KeyLayerError, zeroise
from .modes import default_mode
from .selector import (DK_HYBRID_FIPS, DK_HYBRID_SEED, DK_SEED, active_backend_info, select_backend)

X_LEN = 32


def ek_file_info(ek_path):
    """-> (level, hybrid). hybrid is True for a hybrid-x25519 receiver key file."""
    level, ek = read_ek(ek_path)
    return level, len(ek) == FIPS203_SIZES[level][0] + X_LEN


def generate_receiver_keys(level: int, out_dir, passphrase: str, backend: str = "auto",
                           basename: str = "receiver", restrict: bool = False,
                           log2n: int = DEFAULT_LOG2_N, overwrite: bool = False,
                           hybrid: bool | None = None) -> dict:
    """Create <basename>.ek and <basename>.dk.enc in out_dir. Returns paths and back-end info.

    hybrid=None (Week 5 default) follows modes.default_mode(level): a hybrid-x25519 key pair at
    ML-KEM-768, a plain ML-KEM key pair at 512 and 1024. Pass hybrid=False for a plain ML-KEM-768 pair.
    """
    if hybrid is None:
        hybrid = default_mode(level) == "hybrid-x25519"
    if hybrid and level != 768:
        raise KeyLayerError("hybrid-x25519 exists for ML-KEM-768 only")
    b = select_backend(backend, level)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ek_path, dk_path = out / f"{basename}.ek", out / f"{basename}.dk.enc"
    if not overwrite and (ek_path.exists() or dk_path.exists()):
        raise KeyLayerError("key files already exist; choose another folder or allow overwrite")
    if hybrid:
        ek, dk = H.keygen(b)
        fmt = DK_HYBRID_SEED if b.dk_format == DK_SEED else DK_HYBRID_FIPS
    else:
        ek, dk = b.keygen(level)
        fmt = b.dk_format
    dk_buf = bytearray(dk)
    try:
        write_ek(ek_path, level, ek, overwrite=overwrite)
        write_dk_encrypted(dk_path, level, bytes(dk_buf), passphrase, dk_format=fmt,
                           log2n=log2n, overwrite=overwrite)
    finally:
        zeroise(dk_buf)
    acl_ok = restrict_acl(dk_path) if restrict else None
    return {"level": level, "ek_path": ek_path, "dk_path": dk_path, "acl_restricted": acl_ok,
            "hybrid": hybrid, **active_backend_info(b)}


def decapsulate_from_file(dk_path, ct: bytes, passphrase: str, backend: str = "auto"):
    """-> (ss as bytearray, Backend). Caller must zeroise ss. Never returns the dk.

    Works for classical and hybrid-x25519 key files; the ciphertext length must match the key file
    (1,088 B for ML-KEM-768 classical, 1,120 B hybrid).
    """
    level, dk, fmt = read_dk_encrypted(dk_path, passphrase)
    try:
        hybrid = fmt in (DK_HYBRID_FIPS, DK_HYBRID_SEED)
        if len(ct) != FIPS203_SIZES[level][2] + (X_LEN if hybrid else 0):
            raise KeyLayerError("ciphertext has a wrong length for this key")
        b = select_backend("openssl" if fmt in (DK_SEED, DK_HYBRID_SEED) else backend, level)
        ss = H.decaps(bytes(dk), bytes(ct), b) if hybrid else b.decaps(bytes(dk), bytes(ct))
        return bytearray(ss), b
    finally:
        zeroise(dk)


def encapsulate_to_file_key(ek_path, backend: str = "auto"):
    """Sender side: read receiver.ek, return (ct, ss as bytearray, Backend, level).

    A hybrid-x25519 key file gives a 1,120 B ct. The caller should zeroise ss after deriving keys
    (best effort in Python).
    """
    level, ek = read_ek(ek_path)
    b = select_backend(backend, level)
    if len(ek) == FIPS203_SIZES[level][0] + X_LEN:
        if level != 768:
            raise KeyLayerError("hybrid-x25519 exists for ML-KEM-768 only")
        ct, ss = H.encaps(ek, b)
    else:
        ct, ss = b.encaps(ek)
    return bytes(ct), bytearray(ss), b, level
