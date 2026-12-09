"""container_header.py - container v1 header (fixed positions, read first by the receiver).

Layout: magic(4) version(1) level(1) mode byte(1) | kem_ct | body_len(4, big endian)
kem_ct: ML-KEM ciphertext (768 / 1088 / 1568 B). In hybrid-x25519 mode (level 2 only) the field is
        1120 B = ML-KEM-768 ciphertext (1088) followed by the sender's X25519 public key (32).
Mode byte: low 4 bits = key mode (0 pqc, 1 hybrid-x25519, 2 hybrid-qkdsim); bit 4 = AES-GCM;
the other bits are reserved and must be 0. The whole header is authenticated (MAC input or GCM AAD).
Decision (Week 1, Day 5): the plaintext magic is kept and recorded as a detectability limitation.
"""
from dataclasses import dataclass

MAGIC = b"PQCS"
VERSION = 1
CT_LEN = {1: 768, 2: 1088, 3: 1568}   # level -> ML-KEM-512 / 768 / 1024 ciphertext bytes
LEVEL_OF = {512: 1, 768: 2, 1024: 3}   # key-layer parameter -> container level (convert once, in the facade)
MODE_PQC, MODE_HYBRID_X25519, MODE_HYBRID_QKDSIM = 0, 1, 2
MODE_NAMES = {MODE_PQC: "pqc", MODE_HYBRID_X25519: "hybrid-x25519", MODE_HYBRID_QKDSIM: "hybrid-qkdsim"}
FLAG_GCM = 0x10
PREFIX_LEN = 7                         # magic + version + level + mode byte
X25519_PK_LEN = 32
_LEN_FIELD = 4


class ContainerError(Exception):
    """Clean, non-leaking error: bad header, failed authentication, wrong key, size mismatch."""


@dataclass(frozen=True)
class Header:
    level: int          # 1 = ML-KEM-512, 2 = ML-KEM-768, 3 = ML-KEM-1024
    mode: int           # MODE_PQC / MODE_HYBRID_X25519 / MODE_HYBRID_QKDSIM
    kem_ct: bytes       # length ct_len(level, mode)
    body_len: int       # bytes in the body (IV + ciphertext + tag)
    gcm: bool = False   # False = CBC + HMAC (default)
    version: int = VERSION


def ct_len(level, mode):
    """Length of the kem_ct field for this level and mode."""
    if level not in CT_LEN:
        raise ContainerError("unsupported security level")
    if mode not in MODE_NAMES:
        raise ContainerError("unknown mode")
    if mode == MODE_HYBRID_X25519:
        if level != 2:
            raise ContainerError("hybrid-x25519 needs security level 2")
        return CT_LEN[level] + X25519_PK_LEN
    return CT_LEN[level]


def header_len(level, mode):
    return PREFIX_LEN + ct_len(level, mode) + _LEN_FIELD


def peek_header_len(prefix):
    """Given the first PREFIX_LEN bytes, return the full header length."""
    if len(prefix) < PREFIX_LEN or bytes(prefix[:4]) != MAGIC:
        raise ContainerError("not a valid container")
    if prefix[4] != VERSION:
        raise ContainerError("unsupported version")
    return header_len(prefix[5], prefix[6] & 0x0F)


def header_encode(h):
    if len(h.kem_ct) != ct_len(h.level, h.mode):
        raise ContainerError("bad level or ciphertext length")
    if not 0 <= h.body_len < 2 ** 32:
        raise ContainerError("bad body length")
    mode_byte = h.mode | (FLAG_GCM if h.gcm else 0)
    return (MAGIC + bytes([h.version, h.level, mode_byte]) + bytes(h.kem_ct)
            + h.body_len.to_bytes(_LEN_FIELD, "big"))


def header_decode(data):
    total = peek_header_len(bytes(data[:PREFIX_LEN]))
    if len(data) < total:
        raise ContainerError("header truncated")
    mode_byte = data[6]
    if mode_byte & ~(0x0F | FLAG_GCM) & 0xFF:       # reserved bits must be zero
        raise ContainerError("bad mode byte")
    mode, level = mode_byte & 0x0F, data[5]
    ct_end = PREFIX_LEN + ct_len(level, mode)
    return Header(level=level, mode=mode, gcm=bool(mode_byte & FLAG_GCM),
                  kem_ct=bytes(data[PREFIX_LEN:ct_end]),
                  body_len=int.from_bytes(data[ct_end:total], "big"), version=data[4])