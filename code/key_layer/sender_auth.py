"""Sender authentication (Week 5, V8-2). Owner: Vaibhav Gautam (Key Layer Lead).

The problem: with ML-KEM alone anyone can build a valid stego file for a receiver, because the
receiver's public key is public. The receiver cannot tell who sent it.

The fix: the sender signs the container with a long-term ML-DSA key (FIPS 204, through liboqs).
The receiver keeps the sender's verification key PINNED: stored in advance after its fingerprint
was checked over a trusted channel. A stego file signed with any other key is rejected.

What is signed (see signed_message): a domain string, the signature algorithm, the container
header bytes (this includes the mode byte and the KEM ciphertext), the AEAD nonce, and a hash of
the receiver's public key ek (so a file made for receiver A cannot be passed off as made for B).
The signature does not depend on the encrypted body, so the container can put the signature into the
authenticated data of AES-GCM (the tag then covers header, mode byte and signature).

Files (binary, pathlib, passphrase-protected like the receiver's dk file):
    sender.sigvk      b"PQSV" | version(1) | alg_id(1) | verification key           (public)
    sender.sigsk.enc  b"PQSK" | version(1) | alg_id(1) | salt(16) | log2(n) | r | p | nonce(12)
                      | AES-256-GCM(signing key), the whole prefix as associated data   (secret)
    pins.json         human-readable list of pinned sender keys (public data only)

Error messages are plain, never contain key material and map to the CLI errors of the facade spec.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path

from cryptography.exceptions import InvalidTag

from .oqs_probe import load_oqs
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .dk_storage import DEFAULT_LOG2_N, MIN_PASSPHRASE, _scrypt_key
from .interface import KeyLayerError, zeroise

# alg -> (id, verification key B, signing key B, signature B). Sizes from FIPS 204, checked against liboqs.
SIG_ALGS = {
    "ML-DSA-44": (1, 1312, 2560, 2420),
    "ML-DSA-65": (2, 1952, 4032, 3309),
    "ML-DSA-87": (3, 2592, 4896, 4627),
}
ALG_OF_ID = {v[0]: k for k, v in SIG_ALGS.items()}
DEFAULT_SIG_ALG = "ML-DSA-65"
DOMAIN_V2 = b"PQC-STEGO container-signature v2"
VK_MAGIC, SK_MAGIC, VERSION = b"PQSV", b"PQSK", 1
PIN_FORMAT = "pqc-stego-pins"

RAW_DOMAIN = b"PQC-STEGO message-signature v2"
MSG_BAD_SIGNATURE = "sender signature is not valid"
MSG_PIN_MISMATCH = "sender key does not match the pinned key"
MSG_NO_PIN = "no pinned key for this sender name"
MSG_SIG_LENGTH = "signature field has a wrong length for the pinned algorithm"


class SenderAuthError(KeyLayerError):
    """Clean error for sender authentication (never contains key material)."""


def _oqs():
    try:
        oqs = load_oqs()
    except Exception as exc:
        raise SenderAuthError(f"liboqs-python is not available: {exc.__class__.__name__}") from None
    return oqs


def _check_alg(alg: str) -> int:
    if alg not in SIG_ALGS:
        raise SenderAuthError(f"unsupported signature algorithm {alg!r}; use one of {tuple(SIG_ALGS)}")
    return SIG_ALGS[alg][0]


def available(alg: str = DEFAULT_SIG_ALG) -> bool:
    """True if this liboqs build has the ML-DSA algorithm."""
    try:
        return alg in _oqs().get_enabled_sig_mechanisms()
    except Exception:
        return False


def signature_size(alg: str = DEFAULT_SIG_ALG) -> int:
    _check_alg(alg)
    return SIG_ALGS[alg][3]


# ---------------------------------------------------------------- fingerprint and message
def fingerprint(alg: str, vk: bytes) -> str:
    """Short hex fingerprint (first 16 bytes of SHA-256 over a label, the algorithm id and the key).

    The algorithm id is part of the hash, so the same bytes under another algorithm do not match.
    Compare it over a trusted channel (voice, in person, a signed note) before pinning.
    """
    h = hashlib.sha256(b"PQSV-fingerprint" + bytes([_check_alg(alg)]) + bytes(vk)).hexdigest()[:32]
    return "-".join(h[i:i + 4] for i in range(0, 32, 4))


def signed_message(alg: str, header: bytes, nonce: bytes, recipient_ek: bytes) -> bytes:
    """The exact bytes that are signed. Every variable field is length-prefixed (no ambiguity)."""
    alg_id = _check_alg(alg)
    header, nonce = bytes(header), bytes(nonce)
    if not header or len(header) > 0xFFFFFFFF or len(nonce) > 255:
        raise SenderAuthError("header or nonce has an unusable length")
    return (DOMAIN_V2 + bytes([alg_id]) + len(header).to_bytes(4, "big") + header
            + bytes([len(nonce)]) + nonce + hashlib.sha256(bytes(recipient_ek)).digest())


# ---------------------------------------------------------------- sign / verify
def sign_container(signing_key: bytes, alg: str, header: bytes, nonce: bytes, recipient_ek: bytes) -> bytes:
    """ML-DSA signature over signed_message(...). Length is signature_size(alg)."""
    msg = signed_message(alg, header, nonce, recipient_ek)
    try:
        with _oqs().Signature(alg, bytes(signing_key)) as s:
            return bytes(s.sign(msg))
    except SenderAuthError:
        raise
    except Exception:
        raise SenderAuthError("cannot sign: the signing key is not valid for this algorithm") from None


def verify_container(verification_key: bytes, alg: str, header: bytes, nonce: bytes,
                     recipient_ek: bytes, signature: bytes) -> bool:
    """True only for a valid signature over exactly these inputs. Garbage input gives False, not an exception.

    The only exception is SenderAuthError when liboqs itself is missing (nothing can be verified then).
    """
    try:
        msg = signed_message(alg, header, nonce, recipient_ek)
        if len(signature) != SIG_ALGS[alg][3] or len(verification_key) != SIG_ALGS[alg][1]:
            return False
    except Exception:
        return False
    oqs = _oqs()
    try:
        with oqs.Signature(alg) as s:
            return bool(s.verify(msg, bytes(signature), bytes(verification_key)))
    except Exception:
        return False


# ---------------------------------------------------------------- key files
def generate_sender_keys(out_dir, passphrase: str, alg: str = DEFAULT_SIG_ALG, basename: str = "sender",
                         log2n: int = DEFAULT_LOG2_N, overwrite: bool = False) -> dict:
    """Create <basename>.sigvk and <basename>.sigsk.enc. Returns paths, algorithm and fingerprint."""
    alg_id = _check_alg(alg)
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        raise SenderAuthError(f"passphrase must be at least {MIN_PASSPHRASE} characters")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    vk_path, sk_path = out / f"{basename}.sigvk", out / f"{basename}.sigsk.enc"
    if not overwrite and (vk_path.exists() or sk_path.exists()):
        raise SenderAuthError("signing key files already exist; choose another name or allow overwrite")
    with _oqs().Signature(alg) as s:
        vk = bytes(s.generate_keypair())
        sk = bytearray(s.export_secret_key())
    try:
        salt, nonce = os.urandom(16), os.urandom(12)
        hdr = SK_MAGIC + bytes([VERSION, alg_id]) + salt + bytes([log2n, 8, 1]) + nonce
        key = _scrypt_key(passphrase, salt, log2n, 8, 1)
        blob = hdr + AESGCM(key).encrypt(nonce, bytes(sk), hdr)
        for p in (vk_path, sk_path):
            if p.exists():
                p.unlink()
        sk_path.write_bytes(blob)
        vk_path.write_bytes(VK_MAGIC + bytes([VERSION, alg_id]) + vk)
    except OSError:
        raise SenderAuthError("cannot write the key files; check the folder permissions") from None
    finally:
        zeroise(sk)
    return {"alg": alg, "vk_path": vk_path, "sk_path": sk_path, "fingerprint": fingerprint(alg, vk)}


def load_verification_key(path):
    """-> (alg, vk bytes). Plain error for a missing, damaged or foreign file."""
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise SenderAuthError("verification key file cannot be read") from None
    if len(raw) < 6 or raw[:4] != VK_MAGIC or raw[4] != VERSION or raw[5] not in ALG_OF_ID:
        raise SenderAuthError("not a valid verification key file")
    alg = ALG_OF_ID[raw[5]]
    if len(raw) != 6 + SIG_ALGS[alg][1]:
        raise SenderAuthError("not a valid verification key file")
    return alg, raw[6:]


def load_signing_key(path, passphrase: str):
    """-> (alg, signing key as bytearray). The caller must zeroise it. Wrong passphrase = damaged file."""
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise SenderAuthError("signing key file cannot be read") from None
    hdr_len = 4 + 1 + 1 + 16 + 3 + 12
    if len(raw) < hdr_len + 16 or raw[:4] != SK_MAGIC or raw[4] != VERSION or raw[5] not in ALG_OF_ID:
        raise SenderAuthError("not a valid signing key file")
    alg = ALG_OF_ID[raw[5]]
    salt, (log2n, r, p), nonce, hdr = raw[6:22], raw[22:25], raw[25:37], raw[:hdr_len]
    if not (10 <= log2n <= 20) or r != 8 or p != 1:
        raise SenderAuthError("not a valid signing key file")
    try:
        key = _scrypt_key(passphrase, salt, log2n, r, p)
        sk = AESGCM(key).decrypt(nonce, raw[hdr_len:], hdr)
    except (InvalidTag, ValueError):
        raise SenderAuthError("wrong passphrase or damaged signing key file") from None
    if len(sk) != SIG_ALGS[alg][2]:
        raise SenderAuthError("not a valid signing key file")
    return alg, bytearray(sk)


# ---------------------------------------------------------------- pinning
class PinStore:
    """The receiver's list of trusted sender keys. Public data only, stored as readable JSON.

    A key is pinned only if the fingerprint the user typed (taken from a trusted channel) equals the
    fingerprint of the key file. Verification then uses the PINNED key and never a key that arrives
    with the stego file, so a swapped key is a hard failure.
    """

    def __init__(self, path):
        self.path = Path(path)
        self._pins = {}
        if self.path.exists():
            try:
                d = json.loads(self.path.read_text(encoding="utf-8"))
                if d.get("format") != PIN_FORMAT or d.get("version") != VERSION:
                    raise ValueError
                for name, e in d["pins"].items():
                    _check_alg(e["alg"])
                    vk = base64.b64decode(e["vk_b64"], validate=True)
                    if fingerprint(e["alg"], vk) != e["fingerprint"]:
                        raise ValueError
                    self._pins[name] = (e["alg"], vk)
            except (ValueError, KeyError, TypeError, OSError, SenderAuthError):
                raise SenderAuthError("pin store is damaged or not a pin store") from None

    def names(self):
        return sorted(self._pins)

    def get(self, name: str):
        if name not in self._pins:
            raise SenderAuthError(MSG_NO_PIN)
        return self._pins[name]

    def fingerprint_of(self, name: str) -> str:
        alg, vk = self.get(name)
        return fingerprint(alg, vk)

    def add(self, name: str, vk_path, expected_fingerprint: str, replace: bool = False) -> str:
        """Pin the key in vk_path under name. The expected fingerprint must match, or nothing is stored."""
        if not name or not name.replace("-", "").replace("_", "").isalnum():
            raise SenderAuthError("pin name may contain letters, digits, - and _ only")
        alg, vk = load_verification_key(vk_path)
        fp = fingerprint(alg, vk)
        if fp != expected_fingerprint.strip().lower():
            raise SenderAuthError("fingerprint does not match the key file; nothing was pinned")
        if name in self._pins and self._pins[name][1] != vk and not replace:
            raise SenderAuthError("a different key is already pinned under this name; use replace to change it")
        self._pins[name] = (alg, vk)
        self._save()
        return fp

    def remove(self, name: str):
        self.get(name)
        del self._pins[name]
        self._save()

    def check_key_file(self, name: str, vk_path) -> None:
        """Hard fail unless the key file is exactly the pinned key."""
        alg, vk = load_verification_key(vk_path)
        p_alg, p_vk = self.get(name)
        if (alg, vk) != (p_alg, p_vk):
            raise SenderAuthError(MSG_PIN_MISMATCH)

    def _save(self):
        data = {"format": PIN_FORMAT, "version": VERSION, "pins": {
            n: {"alg": a, "fingerprint": fingerprint(a, vk), "vk_b64": base64.b64encode(vk).decode("ascii")}
            for n, (a, vk) in sorted(self._pins.items())}}
        tmp = self.path.with_name(self.path.name + ".tmp")
        try:
            tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            raise SenderAuthError("cannot write the pin store; check the folder permissions") from None


def verify_pinned(store: PinStore, name: str, header: bytes, nonce: bytes, recipient_ek: bytes,
                  signature: bytes) -> None:
    """Receiver side. Returns None if the signature is valid under the pinned key, else raises SenderAuthError."""
    alg, vk = store.get(name)
    if len(signature) != SIG_ALGS[alg][3]:
        raise SenderAuthError(MSG_SIG_LENGTH)
    if not verify_container(vk, alg, header, nonce, recipient_ek, signature):
        raise SenderAuthError(MSG_BAD_SIGNATURE)


# ---------------------------------------------------------------- opaque-message API (container and facade)
def container_message(header: bytes, nonce: bytes, recipient_ek: bytes) -> bytes:
    """The bytes the container hands to Signer.sign / PinnedVerifier.verify: header, nonce, hash of the receiver ek.

    Sender and receiver must build this the same way, so both call this function. Fields are length-prefixed.
    """
    header, nonce = bytes(header), bytes(nonce)
    if not header or len(nonce) > 255:
        raise SenderAuthError("header or nonce has an unusable length")
    return (len(header).to_bytes(4, "big") + header + bytes([len(nonce)]) + nonce
            + hashlib.sha256(bytes(recipient_ek)).digest())


def _raw_message(alg: str, message: bytes) -> bytes:
    return RAW_DOMAIN + bytes([_check_alg(alg)]) + len(message).to_bytes(4, "big") + bytes(message)


def sign_message(signing_key: bytes, alg: str, message: bytes) -> bytes:
    """ML-DSA signature over an opaque message (domain string, algorithm id and length are added here)."""
    try:
        with _oqs().Signature(alg, bytes(signing_key)) as s:
            return bytes(s.sign(_raw_message(alg, message)))
    except SenderAuthError:
        raise
    except Exception:
        raise SenderAuthError("cannot sign: the signing key is not valid for this algorithm") from None


def verify_message(verification_key: bytes, alg: str, message: bytes, signature: bytes) -> bool:
    """True only for a valid signature over exactly this message. Bad input gives False."""
    try:
        raw = _raw_message(alg, message)
        if len(signature) != SIG_ALGS[alg][3] or len(verification_key) != SIG_ALGS[alg][1]:
            return False
    except Exception:
        return False
    oqs = _oqs()
    try:
        with oqs.Signature(alg) as s:
            return bool(s.verify(raw, bytes(signature), bytes(verification_key)))
    except Exception:
        return False


class Signer:
    """Sender side: holds the unlocked signing key. Use as a context manager so the key is wiped."""

    def __init__(self, signing_key, alg: str = DEFAULT_SIG_ALG):
        _check_alg(alg)
        self.alg = alg
        self._sk = bytearray(signing_key)
        self._wiped = False

    @classmethod
    def from_file(cls, path, passphrase: str) -> "Signer":
        alg, sk = load_signing_key(path, passphrase)
        return cls(sk, alg)

    @property
    def signature_size(self) -> int:
        return SIG_ALGS[self.alg][3]

    def sign(self, message: bytes) -> bytes:
        if self._wiped:
            raise SenderAuthError("signing key was already wiped")
        return sign_message(bytes(self._sk), self.alg, message)

    def zeroise(self) -> None:
        zeroise(self._sk)
        self._wiped = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.zeroise()


class PinnedVerifier:
    """Receiver side: verify(message, signature) -> bool against the PINNED sender key. Never uses a key from the file."""

    def __init__(self, store, name: str):
        self.store = store if isinstance(store, PinStore) else PinStore(store)
        self.name = name
        self.alg, self._vk = self.store.get(name)        # raises SenderAuthError if nothing is pinned under name

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.alg, self._vk)

    @property
    def signature_size(self) -> int:
        return SIG_ALGS[self.alg][3]

    def verify(self, message: bytes, signature: bytes) -> bool:
        return verify_message(self._vk, self.alg, message, signature)

    def verify_or_raise(self, message: bytes, signature: bytes) -> None:
        if len(signature) != self.signature_size:
            raise SenderAuthError(MSG_SIG_LENGTH)
        if not self.verify(message, signature):
            raise SenderAuthError(MSG_BAD_SIGNATURE)
