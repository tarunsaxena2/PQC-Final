"""Receiver key generation and file-based decapsulation (Week 2 Day 1 + Day 4).

Never prints or logs secrets. dk is always written passphrase-encrypted (scrypt + AES-GCM).
"""
from __future__ import annotations

from pathlib import Path

from .dk_storage import (read_dk_encrypted, read_ek, restrict_acl, write_dk_encrypted, write_ek,
                         DEFAULT_LOG2_N)
from .interface import FIPS203_SIZES, KeyLayerError, zeroise
from .selector import DK_SEED, active_backend_info, select_backend


def generate_receiver_keys(level: int, out_dir, passphrase: str, backend: str = "auto",
                           basename: str = "receiver", restrict: bool = False,
                           log2n: int = DEFAULT_LOG2_N, overwrite: bool = False) -> dict:
    """Create <basename>.ek and <basename>.dk.enc in out_dir. Returns paths and back-end info."""
    b = select_backend(backend, level)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ek_path, dk_path = out / f"{basename}.ek", out / f"{basename}.dk.enc"
    if not overwrite and (ek_path.exists() or dk_path.exists()):
        raise KeyLayerError("key files already exist; choose another folder or allow overwrite")
    ek, dk = b.keygen(level)
    dk_buf = bytearray(dk)
    try:
        write_ek(ek_path, level, ek, overwrite=overwrite)
        write_dk_encrypted(dk_path, level, bytes(dk_buf), passphrase, dk_format=b.dk_format,
                           log2n=log2n, overwrite=overwrite)
    finally:
        zeroise(dk_buf)
    acl_ok = restrict_acl(dk_path) if restrict else None
    return {"level": level, "ek_path": ek_path, "dk_path": dk_path, "acl_restricted": acl_ok,
            **active_backend_info(b)}


def decapsulate_from_file(dk_path, ct: bytes, passphrase: str, backend: str = "auto"):
    """-> (ss as bytearray, Backend). Caller must zeroise ss. Never returns the dk."""
    level, dk, fmt = read_dk_encrypted(dk_path, passphrase)
    try:
        if len(ct) != FIPS203_SIZES[level][2]:
            raise KeyLayerError("ciphertext has a wrong length for this key")
        b = select_backend("openssl" if fmt == DK_SEED else backend, level)
        return bytearray(b.decaps(bytes(dk), ct)), b
    finally:
        zeroise(dk)


def encapsulate_to_file_key(ek_path, backend: str = "auto"):
    """Sender side: read receiver.ek, return (ct, ss, Backend, level)."""
    level, ek = read_ek(ek_path)
    b = select_backend(backend, level)
    ct, ss = b.encaps(ek)
    return ct, ss, b, level
