"""Key schedule v2 (Week 5, V8-3). Owner: Vaibhav Gautam (Key Layer Lead).

What changes against derive_keys (v1, kept unchanged for the v7 container and test T4):
  * Every key has its own HKDF label, so no key is a slice of another key's output.
  * The encryption key can be AES-128 (16 B) or AES-256 (32 B). v2 default is AES-256.
  * The mode, the ML-KEM level and the key size are bound into every label, so the same shared
    secret can never give the same key under another mode, level or key size.
  * Two new keys exist for the Week 5 audio work: K_hdr (keyed header position seed, V8-1) and
    K_sync (keyed sync marker, V8-6). Both are 16 B.

Keys derived here (all from the same shared secret ss, plus K_QKD in hybrid-qkdsim mode):

    K_AES   16 or 32 B  encryption key (AES-256-GCM by default)
    K_perm  16 B        keyed permutation of the body positions (audio layer)
    K_MAC   32 B        only for the optional CBC + HMAC cipher; unused with GCM
    K_hdr   16 B        seed for the keyed header positions (V8-1)
    K_sync  16 B        seed for the keyed sync marker (V8-6)

The signing key is NOT derived from ss. The sender's ML-DSA key is a separate long-term key
(see sender_auth.py), so a leaked session secret never exposes it and vice versa.

Never log or write these keys. Call KeysV2.zeroise() when done (best effort in Python).
"""
from __future__ import annotations

import struct

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .interface import KeyLayerError, check_level, read_qkd_keyfile, zeroise
from .modes import MODE_CODE, MODE_NAMES

SCHEDULE_VERSION = 2
INFO_PREFIX = b"pqc-stego-v2/"
AES_BITS_ALLOWED = (128, 256)
DEFAULT_AES_BITS = 256
K_PERM_LEN, K_MAC_LEN, K_HDR_LEN, K_SYNC_LEN = 16, 32, 16, 16
LABELS = ("aes", "perm", "mac", "hdr", "sync")


def _context(level: int, mode: str, aes_bits: int) -> bytes:
    """schedule version | ML-KEM level | mode code | AES key bytes: bound into every HKDF info."""
    return struct.pack(">BHBB", SCHEDULE_VERSION, level, MODE_CODE[mode], aes_bits // 8)


def _expand(ikm: bytes, label: str, length: int, ctx: bytes) -> bytearray:
    info = INFO_PREFIX + label.encode("ascii") + b"/" + ctx
    return bytearray(HKDF(algorithm=hashes.SHA256(), length=length, salt=None, info=info).derive(ikm))


class KeysV2:
    """The derived keys as wipeable bytearrays. repr() never shows key bytes."""

    __slots__ = ("k_aes", "k_perm", "k_mac", "k_hdr", "k_sync", "aes_bits", "level", "mode")

    def __init__(self, k_aes, k_perm, k_mac, k_hdr, k_sync, aes_bits, level, mode):
        self.k_aes, self.k_perm, self.k_mac = k_aes, k_perm, k_mac
        self.k_hdr, self.k_sync = k_hdr, k_sync
        self.aes_bits, self.level, self.mode = aes_bits, level, mode

    def __repr__(self):
        return f"KeysV2(aes_bits={self.aes_bits}, level={self.level}, mode={self.mode!r}, <secret>)"

    def lengths(self) -> dict:
        return {"k_aes": len(self.k_aes), "k_perm": len(self.k_perm), "k_mac": len(self.k_mac),
                "k_hdr": len(self.k_hdr), "k_sync": len(self.k_sync)}

    def pair(self):
        """(K_AES, K_perm) as immutable bytes: the two keys the container and the audio layer need."""
        return bytes(self.k_aes), bytes(self.k_perm)

    def block64(self) -> bytes:
        """K_AES(16) | K_perm(16) | K_MAC(32): the layout of the v1 container code. AES-128 only."""
        if self.aes_bits != 128:
            raise KeyLayerError("block64 exists only for the 128-bit AES key; read the named fields instead")
        return bytes(self.k_aes) + bytes(self.k_perm) + bytes(self.k_mac)

    def zeroise(self) -> int:
        """Best-effort wipe of every key. Returns how many buffers were wiped."""
        return sum(1 for b in (self.k_aes, self.k_perm, self.k_mac, self.k_hdr, self.k_sync) if zeroise(b))


def derive_keys_v2(ss: bytes, k_qkd: bytes | None = None, *, level: int = 768, mode: str = "pqc",
                   aes_bits: int = DEFAULT_AES_BITS) -> KeysV2:
    """HKDF-SHA256 with one label per key. ss is the 32-byte shared secret.

    hybrid-x25519: pass the combined secret (hybrid_x25519.decaps / encaps already return it).
    hybrid-qkdsim: pass k_qkd (read from the simulated-QKD key file); the input is ss || k_qkd, as in v1.
    """
    if not isinstance(ss, (bytes, bytearray)) or len(ss) != 32:
        raise KeyLayerError("shared secret must be exactly 32 bytes")
    check_level(level)
    if mode not in MODE_NAMES:
        raise KeyLayerError(f"unknown mode {mode!r}; use one of {MODE_NAMES}")
    if aes_bits not in AES_BITS_ALLOWED:
        raise KeyLayerError(f"AES key size must be one of {AES_BITS_ALLOWED} bits")
    if mode == "hybrid-qkdsim" and k_qkd is None:
        raise KeyLayerError("hybrid-qkdsim needs K_QKD")
    if mode != "hybrid-qkdsim" and k_qkd is not None:
        raise KeyLayerError("K_QKD is only used in hybrid-qkdsim mode")
    ikm = bytes(ss) + (bytes(k_qkd) if k_qkd is not None else b"")
    ctx = _context(level, mode, aes_bits)
    try:
        return KeysV2(_expand(ikm, "aes", aes_bits // 8, ctx), _expand(ikm, "perm", K_PERM_LEN, ctx),
                      _expand(ikm, "mac", K_MAC_LEN, ctx), _expand(ikm, "hdr", K_HDR_LEN, ctx),
                      _expand(ikm, "sync", K_SYNC_LEN, ctx), aes_bits, level, mode)
    finally:
        del ikm


def derive_for_mode_v2(mode: str, ss: bytes, qkd_keyfile=None, *, level: int = 768,
                       aes_bits: int = DEFAULT_AES_BITS) -> KeysV2:
    """v2 counterpart of modes.derive_for_mode. hybrid-qkdsim without a readable key file fails cleanly."""
    if mode not in MODE_NAMES:
        raise KeyLayerError(f"unknown mode {mode!r}; use one of {MODE_NAMES}")
    if mode == "hybrid-qkdsim":
        if qkd_keyfile is None:
            raise KeyLayerError("hybrid-qkdsim needs the simulated-QKD key file")
        return derive_keys_v2(ss, read_qkd_keyfile(qkd_keyfile), level=level, mode=mode, aes_bits=aes_bits)
    return derive_keys_v2(ss, level=level, mode=mode, aes_bits=aes_bits)
