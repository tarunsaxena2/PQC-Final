"""container_v2.py - container v2 (spec: notes/week5/container_v2_spec.md). Owner: Uday.

No magic and no plaintext header. Two byte strings go to the audio layer:
  key blob     : kem_ct + slot32 + sealed_len(4), XORed with a mask derived from the receiver public key ek
  sealed block : nonce(12) + AES-256-GCM(plaintext) + tag(16);
                 plaintext = version, mode, flags, reserved, sig_len(2), signature, payload_len(4), payload
AAD = "PQCS2" + level + plain key blob, so the tag covers every field. Container v1 (container.py) is untouched.
"""
import hashlib
import os
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from container_header import ContainerError

VERSION = 2
MODE_PQC, MODE_HYBRID_X25519, MODE_HYBRID_QKDSIM = 0, 1, 2
MODES = (MODE_PQC, MODE_HYBRID_X25519, MODE_HYBRID_QKDSIM)
CT_LEN = {1: 768, 2: 1088, 3: 1568}
SLOT_LEN, LEN_FIELD, NONCE_LEN, TAG_LEN, PT_HDR = 32, 4, 12, 16, 10
FLAG_SIGNED = 0x01
MAX_SIG_LEN = 8192
MIN_SEALED = NONCE_LEN + PT_HDR + TAG_LEN          # 38
_FAIL = "cannot open container (wrong key, damaged data or not a container)"
_SIG_FAIL = "sender signature invalid or missing"


class SignatureError(ContainerError):
    """Raised only after the GCM tag passed, so it tells an outsider nothing."""


@dataclass(frozen=True)
class KeyBlob:
    level: int
    kem_ct: bytes
    slot32: bytes
    sealed_len: int
    plain: bytes


@dataclass(frozen=True)
class Opened:
    mode: int
    signed: bool
    signature: bytes
    payload: bytes


@dataclass(frozen=True)
class Result:
    payload: bytes
    signed: bool
    verified: bool


def blob_len(level):
    if level not in CT_LEN:
        raise ContainerError("unsupported security level")
    return CT_LEN[level] + SLOT_LEN + LEN_FIELD


def sealed_len_for(sig_len, payload_len):
    return NONCE_LEN + PT_HDR + sig_len + payload_len + TAG_LEN


def _mask(ek, n):
    return hashlib.shake_256(b"PQCS2-blob-mask" + bytes(ek)).digest(n)


def header_seed(ek):
    """Seed for the key blob positions (given to the audio layer). Derived from public data."""
    return hashlib.sha256(b"PQCS-v2-header-seed" + bytes(ek)).digest()[:16]


def _xor(a, b):
    return (int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).to_bytes(len(a), "big")


def signature_message(level, mode, kem_ct, slot32, payload, ek):
    return (b"PQCS2-sig" + bytes([level, mode]) + bytes(kem_ct) + bytes(slot32)
            + len(payload).to_bytes(4, "big") + hashlib.sha3_256(payload).digest()
            + hashlib.sha3_256(bytes(ek)).digest())


def pack_v2(payload, k_aes, level, mode, kem_ct, ek, slot32=None, signer=None):
    """Return (key_blob_wire, sealed_block). signer(message) -> signature bytes, or None for unsigned."""
    payload = bytes(payload)
    if len(k_aes) != 32:
        raise ContainerError("bad key material")
    if mode not in MODES:
        raise ContainerError("unknown mode")
    if level not in CT_LEN or len(kem_ct) != CT_LEN[level]:
        raise ContainerError("bad level or ciphertext length")
    if mode == MODE_HYBRID_X25519:
        if level != 2:
            raise ContainerError("hybrid-x25519 needs security level 2")
        if slot32 is None or len(slot32) != SLOT_LEN:
            raise ContainerError("hybrid-x25519 needs the 32-byte X25519 public key")
        slot32 = bytes(slot32)
    else:
        slot32 = os.urandom(SLOT_LEN) if slot32 is None else bytes(slot32)
        if len(slot32) != SLOT_LEN:
            raise ContainerError("bad slot length")
    if len(payload) >= 2 ** 32 - 1024 - MAX_SIG_LEN:
        raise ContainerError("payload too large")
    sig = b""
    if signer is not None:
        sig = bytes(signer(signature_message(level, mode, kem_ct, slot32, payload, ek)))
        if not 0 < len(sig) <= MAX_SIG_LEN:
            raise ContainerError("bad signature length")
    pt = (bytes([VERSION, mode, FLAG_SIGNED if sig else 0, 0]) + len(sig).to_bytes(2, "big") + sig
          + len(payload).to_bytes(4, "big") + payload)
    slen = NONCE_LEN + len(pt) + TAG_LEN
    plain_blob = bytes(kem_ct) + slot32 + slen.to_bytes(LEN_FIELD, "big")
    aad = b"PQCS2" + bytes([level]) + plain_blob
    nonce = os.urandom(NONCE_LEN)
    sealed = nonce + AESGCM(bytes(k_aes)).encrypt(nonce, pt, aad)
    return _xor(plain_blob, _mask(ek, len(plain_blob))), sealed


def read_blob(wire, ek, level, max_sealed):
    """Unmask and check the key blob. max_sealed = the audio capacity in bytes (checked before any big read)."""
    n = blob_len(level)
    if len(wire) != n:
        raise ContainerError(_FAIL)
    plain = _xor(bytes(wire), _mask(ek, n))
    sealed_len = int.from_bytes(plain[-LEN_FIELD:], "big")
    if not MIN_SEALED <= sealed_len <= max_sealed:
        raise ContainerError(_FAIL)
    ct = CT_LEN[level]
    return KeyBlob(level, plain[:ct], plain[ct:ct + SLOT_LEN], sealed_len, plain)


def open_sealed(sealed, k_aes, blob, mode):
    """Tag first, then bounds-checked parsing. Any problem gives the same generic error."""
    if len(k_aes) != 32:
        raise ContainerError("bad key material")
    if len(sealed) != blob.sealed_len:
        raise ContainerError(_FAIL)
    aad = b"PQCS2" + bytes([blob.level]) + blob.plain
    try:
        pt = AESGCM(bytes(k_aes)).decrypt(bytes(sealed[:NONCE_LEN]), bytes(sealed[NONCE_LEN:]), aad)
    except InvalidTag:
        raise ContainerError(_FAIL) from None
    if len(pt) < PT_HDR or pt[0] != VERSION or pt[1] != mode or pt[3] != 0 or (pt[2] & ~FLAG_SIGNED & 0xFF):
        raise ContainerError(_FAIL)
    sig_len = int.from_bytes(pt[4:6], "big")
    if sig_len > MAX_SIG_LEN or bool(pt[2] & FLAG_SIGNED) != (sig_len > 0) or len(pt) < 10 + sig_len:
        raise ContainerError(_FAIL)
    off = 6 + sig_len
    payload_len = int.from_bytes(pt[off:off + 4], "big")
    if len(pt) != off + 4 + payload_len:
        raise ContainerError(_FAIL)
    return Opened(mode, sig_len > 0, pt[6:off], pt[off + 4:])


def open_with_candidates(blob, candidates, read_sealed):
    """candidates: list of (mode, k_aes, k_perm). read_sealed(k_perm, n) reads n bytes from the audio."""
    for mode, k_aes, k_perm in candidates:
        try:
            return open_sealed(read_sealed(k_perm, blob.sealed_len), k_aes, blob, mode)
        except ContainerError:
            continue
    raise ContainerError(_FAIL)


def finalize(opened, blob, ek, verify=None, require_signature=False):
    """verify(message, signature) -> bool is the key layer's check against the pinned sender key."""
    if require_signature and (not opened.signed or verify is None):
        raise SignatureError(_SIG_FAIL)
    verified = False
    if opened.signed and verify is not None:
        message = signature_message(blob.level, opened.mode, blob.kem_ct, blob.slot32, opened.payload, ek)
        try:
            ok = bool(verify(message, opened.signature))
        except Exception:
            ok = False
        if not ok:
            raise SignatureError(_SIG_FAIL)
        verified = True
    return Result(opened.payload, opened.signed, verified)