"""Receiver key files (Week 2 Day 1 + Day 4). Binary, pathlib, no reliance on file mode bits.

receiver.ek      : b"PQEK" | version(1) | level(2, big endian) | raw ek
receiver.dk.enc  : b"PQDK" | version(1) | level(2) | dk_format(1) | salt(16) | log2(n)(1) | r(1) | p(1)
                   | nonce(12) | AES-256-GCM(dk) with the whole header as associated data
The key for the dk file is scrypt(passphrase, salt). A wrong passphrase and a damaged file give
the same plain error on purpose.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .interface import FIPS203_SIZES, KeyLayerError, check_level

EK_MAGIC, DK_MAGIC, VERSION = b"PQEK", b"PQDK", 1
MIN_PASSPHRASE = 12      # for NEW keys (F-05); old key files still open
DEFAULT_LOG2_N = 17      # 128 MiB of scrypt memory; tests use a smaller value
_HDR = 4 + 1 + 2 + 1 + 16 + 3 + 12   # 39 bytes before the ciphertext


class DkStorageError(KeyLayerError):
    pass


def write_ek(path, level: int, ek: bytes, overwrite: bool = False) -> Path:
    check_level(level)
    p = Path(path)
    if p.exists() and not overwrite:
        raise DkStorageError(f"{p.name} already exists; use overwrite to replace it")
    p.write_bytes(EK_MAGIC + bytes([VERSION]) + level.to_bytes(2, "big") + bytes(ek))
    return p


def read_ek(path):
    """-> (level, ek bytes). A hybrid-x25519 key file has 32 extra bytes (the X25519 public key)."""
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise DkStorageError("encapsulation key file cannot be read") from None
    if len(raw) < 7 or raw[:4] != EK_MAGIC or raw[4] != VERSION:
        raise DkStorageError("not a valid encapsulation key file")
    level = int.from_bytes(raw[5:7], "big")
    if level not in FIPS203_SIZES:
        raise DkStorageError("not a valid encapsulation key file")
    ek = raw[7:]
    if len(ek) not in (FIPS203_SIZES[level][0], FIPS203_SIZES[level][0] + 32):
        raise DkStorageError("encapsulation key file has a wrong length")
    return level, ek


def _scrypt_key(passphrase: str, salt: bytes, log2n: int, r: int, p: int) -> bytes:
    return Scrypt(salt=salt, length=32, n=1 << log2n, r=r, p=p).derive(passphrase.encode("utf-8"))


def write_dk_encrypted(path, level: int, dk: bytes, passphrase: str, dk_format: int = 0,
                       log2n: int = DEFAULT_LOG2_N, overwrite: bool = False) -> Path:
    check_level(level)
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        raise DkStorageError(f"passphrase must be at least {MIN_PASSPHRASE} characters")
    p = Path(path)
    if p.exists() and not overwrite:
        raise DkStorageError(f"{p.name} already exists; use overwrite to replace it")
    salt, nonce = os.urandom(16), os.urandom(12)
    hdr = (DK_MAGIC + bytes([VERSION]) + level.to_bytes(2, "big") + bytes([dk_format])
           + salt + bytes([log2n, 8, 1]) + nonce)
    key = _scrypt_key(passphrase, salt, log2n, 8, 1)
    blob = hdr + AESGCM(key).encrypt(nonce, bytes(dk), hdr)
    try:
        if p.exists():
            p.unlink()          # a file restricted to read-only by restrict_acl cannot be written in place
        p.write_bytes(blob)
    except OSError:
        raise DkStorageError(f"cannot write {p.name}; check the folder permissions") from None
    return p


def read_dk_encrypted(path, passphrase: str):
    """-> (level, dk as bytearray, dk_format). Caller should zeroise the bytearray after use."""
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise DkStorageError("decapsulation key file cannot be read") from None
    if len(raw) < _HDR + 16 or raw[:4] != DK_MAGIC or raw[4] != VERSION:
        raise DkStorageError("not a valid decapsulation key file")
    level = int.from_bytes(raw[5:7], "big")
    fmt, salt = raw[7], raw[8:24]
    log2n, r, pp = raw[24], raw[25], raw[26]
    nonce, hdr = raw[27:39], raw[:39]
    if level not in FIPS203_SIZES or not (10 <= log2n <= 20) or r != 8 or pp != 1:
        raise DkStorageError("not a valid decapsulation key file")
    try:
        key = _scrypt_key(passphrase, salt, log2n, r, pp)
        dk = AESGCM(key).decrypt(nonce, raw[39:], hdr)
    except (InvalidTag, ValueError):
        raise DkStorageError("wrong passphrase or damaged key file") from None
    return level, bytearray(dk), fmt


def restrict_acl(path) -> bool:
    """Windows only: remove inherited rights and give the current user read-only access.

    Optional hardening on top of the passphrase. Returns True if icacls succeeded, False
    otherwise (not Windows, or icacls failed). Never raises.
    """
    if sys.platform != "win32":
        return False
    user = os.environ.get("USERNAME")
    if not user:
        return False
    try:
        r1 = subprocess.run(["icacls", str(path), "/inheritance:r"], capture_output=True, timeout=30)
        r2 = subprocess.run(["icacls", str(path), "/grant:r", f"{user}:(R)"], capture_output=True, timeout=30)
        return r1.returncode == 0 and r2.returncode == 0
    except Exception:
        return False
