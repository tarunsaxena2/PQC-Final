"""container_v3.py - container v3 = container v2 + replay protection (F-08). Owner: Uday.

Spec: notes/week6/replay_spec_v3.md. container_v2.py is unchanged.
Two byte strings go to the audio layer:
  key blob     : kem_ct + slot32 + sealed_len(4), XORed with a mask from SHAKE-256(stego key, ek)
  sealed block : nonce(12) + AES-256-GCM(plaintext) + tag(16)
  plaintext    : version(3) mode flags reserved sig_len(2) timestamp(8) message_id(16) signature payload_len(4) payload
AAD = "PQCS3" + level + plain key blob. The signed message contains the timestamp and the message id.
"""
import hashlib
import hmac
import os
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from container_header import ContainerError
from container_v2 import SignatureError            # same class, so the facade's existing handler still works

VERSION = 3
MODE_PQC, MODE_HYBRID_X25519, MODE_HYBRID_QKDSIM = 0, 1, 2
MODES = (MODE_PQC, MODE_HYBRID_X25519, MODE_HYBRID_QKDSIM)
CT_LEN = {1: 768, 2: 1088, 3: 1568}
SLOT_LEN, LEN_FIELD, NONCE_LEN, TAG_LEN = 32, 4, 12, 16
TIME_LEN, ID_LEN = 8, 16
PT_HDR = 4 + 2 + TIME_LEN + ID_LEN + 4              # 34 bytes before the signature and the payload
FLAG_SIGNED = 0x01
MAX_SIG_LEN = 8192
MIN_SEALED = NONCE_LEN + PT_HDR + TAG_LEN           # 62
MAX_AGE_SECONDS = 7 * 24 * 3600
MAX_FUTURE_SECONDS = 300

_FAIL = "cannot open container (wrong key, damaged data or not a container)"
_SIG_FAIL = "sender signature invalid or missing"
_REPLAY = "this message was already received"
_EXPIRED = "this message is too old"
_FUTURE = "message time is ahead of this computer's clock"
_STORE = "replay store cannot be used"


class ReplayError(ContainerError):
    """The message id is already in the store."""


class ExpiredError(ContainerError):
    """The message is older than the allowed age."""


class FutureError(ContainerError):
    """The message time is ahead of the receiver's clock."""


class ReplayStoreError(ContainerError):
    """The seen-id store is missing, damaged, locked or belongs to another receiver key."""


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
    timestamp: int
    msg_id: bytes
    payload: bytes


@dataclass(frozen=True)
class Result:
    payload: bytes
    signed: bool
    verified: bool
    timestamp: int
    msg_id: bytes


def blob_len(level):
    if level not in CT_LEN:
        raise ContainerError("unsupported security level")
    return CT_LEN[level] + SLOT_LEN + LEN_FIELD


def sealed_len_for(sig_len, payload_len):
    return NONCE_LEN + PT_HDR + sig_len + payload_len + TAG_LEN


def overhead(level, sig_len=0):
    """Bytes added to the payload before error-correction parity: CT + 98 + sig_len."""
    return blob_len(level) + sealed_len_for(sig_len, 0)


def derive_mask_seed(stego_key, ek):
    """Mask seed from the shared stego key: HMAC-SHA256(stego_key, label + SHA256(ek)). The label differs from the
    position seed's label, so the raw stego key is never used twice."""
    return hmac.new(bytes(stego_key), b"PQC-STEGO container-mask v3" + hashlib.sha256(bytes(ek)).digest(),
                    hashlib.sha256).digest()


def _mask(ek, n, mask_seed=b""):
    mask_seed = bytes(mask_seed)
    if len(mask_seed) > 255:
        raise ContainerError("bad stego key")
    return hashlib.shake_256(b"PQCS3-blob-mask" + bytes([len(mask_seed)]) + mask_seed + bytes(ek)).digest(n)


def _xor(a, b):
    return (int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).to_bytes(len(a), "big")


def signature_message(level, mode, kem_ct, slot32, timestamp, msg_id, payload, ek):
    return (b"PQCS3-sig" + bytes([level, mode]) + bytes(kem_ct) + bytes(slot32)
            + int(timestamp).to_bytes(TIME_LEN, "big") + bytes(msg_id)
            + len(payload).to_bytes(4, "big") + hashlib.sha3_256(payload).digest()
            + hashlib.sha3_256(bytes(ek)).digest())


def pack_v3(payload, k_aes, level, mode, kem_ct, ek, slot32=None, signer=None, mask_seed=b"",
            now=None, msg_id=None):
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
    timestamp = int(time.time() if now is None else now)
    if not 0 <= timestamp < 2 ** 63:
        raise ContainerError("bad timestamp")
    msg_id = os.urandom(ID_LEN) if msg_id is None else bytes(msg_id)
    if len(msg_id) != ID_LEN:
        raise ContainerError("bad message id length")
    sig = b""
    if signer is not None:
        sig = bytes(signer(signature_message(level, mode, kem_ct, slot32, timestamp, msg_id, payload, ek)))
        if not 0 < len(sig) <= MAX_SIG_LEN:
            raise ContainerError("bad signature length")
    pt = (bytes([VERSION, mode, FLAG_SIGNED if sig else 0, 0]) + len(sig).to_bytes(2, "big")
          + timestamp.to_bytes(TIME_LEN, "big") + msg_id + sig + len(payload).to_bytes(4, "big") + payload)
    slen = NONCE_LEN + len(pt) + TAG_LEN
    plain_blob = bytes(kem_ct) + slot32 + slen.to_bytes(LEN_FIELD, "big")
    nonce = os.urandom(NONCE_LEN)
    sealed = nonce + AESGCM(bytes(k_aes)).encrypt(nonce, pt, b"PQCS3" + bytes([level]) + plain_blob)
    return _xor(plain_blob, _mask(ek, len(plain_blob), mask_seed)), sealed


def read_blob(wire, ek, level, max_sealed, mask_seed=b""):
    """Unmask and check the key blob. max_sealed = audio capacity in bytes (checked before any large read)."""
    n = blob_len(level)
    if len(wire) != n:
        raise ContainerError(_FAIL)
    plain = _xor(bytes(wire), _mask(ek, n, mask_seed))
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
    try:
        pt = AESGCM(bytes(k_aes)).decrypt(bytes(sealed[:NONCE_LEN]), bytes(sealed[NONCE_LEN:]),
                                          b"PQCS3" + bytes([blob.level]) + blob.plain)
    except InvalidTag:
        raise ContainerError(_FAIL) from None
    if len(pt) < PT_HDR or pt[0] != VERSION or pt[1] != mode or pt[3] != 0 or (pt[2] & ~FLAG_SIGNED & 0xFF):
        raise ContainerError(_FAIL)
    sig_len = int.from_bytes(pt[4:6], "big")
    if sig_len > MAX_SIG_LEN or bool(pt[2] & FLAG_SIGNED) != (sig_len > 0) or len(pt) < PT_HDR + sig_len:
        raise ContainerError(_FAIL)
    off = 30 + sig_len
    payload_len = int.from_bytes(pt[off:off + 4], "big")
    if len(pt) != off + 4 + payload_len:
        raise ContainerError(_FAIL)
    return Opened(mode, sig_len > 0, pt[30:off], int.from_bytes(pt[6:14], "big"), pt[14:30], pt[off + 4:])


def open_with_candidates(blob, candidates, read_sealed):
    """candidates: list of (mode, k_aes, k_perm). read_sealed(k_perm, n) reads n bytes from the audio."""
    for mode, k_aes, k_perm in candidates:
        try:
            return open_sealed(read_sealed(k_perm, blob.sealed_len), k_aes, blob, mode)
        except ContainerError:
            continue
    raise ContainerError(_FAIL)


def finalize(opened, blob, ek, verify=None, require_signature=False, guard=None, now=None,
             max_age=MAX_AGE_SECONDS, max_future=MAX_FUTURE_SECONDS):
    """Signature, time window and (read-only) seen check. The id is NOT saved here: call guard.commit()
    after the output file has been written."""
    if require_signature and (not opened.signed or verify is None):
        raise SignatureError(_SIG_FAIL)
    verified = False
    if opened.signed and verify is not None:
        message = signature_message(blob.level, opened.mode, blob.kem_ct, blob.slot32, opened.timestamp,
                                    opened.msg_id, opened.payload, ek)
        try:
            ok = bool(verify(message, opened.signature))
        except Exception:
            ok = False
        if not ok:
            raise SignatureError(_SIG_FAIL)
        verified = True
    t = time.time() if now is None else now
    if max_future is not None and opened.timestamp > t + max_future:
        raise FutureError(_FUTURE)
    if max_age is not None and t - opened.timestamp > max_age:
        raise ExpiredError(_EXPIRED)
    if guard is not None and guard.seen(opened.msg_id):
        raise ReplayError(_REPLAY)
    return Result(opened.payload, opened.signed, verified, opened.timestamp, opened.msg_id)


class ReplayGuard:
    """Seen-message-id store for ONE receiver key (SQLite file; keep it on a local disk, not in OneDrive)."""

    def __init__(self, path, ek, max_age=MAX_AGE_SECONDS, max_future=MAX_FUTURE_SECONDS):
        self.path = Path(path)
        self.retention = int(max_age + max_future)
        self._fp = hashlib.sha3_256(bytes(ek)).digest()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            raise ReplayStoreError(_STORE) from None
        self._run(lambda con: None)                      # creates the store, or refuses a wrong one, right now

    def _init(self, con):
        con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v BLOB NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS seen (id BLOB PRIMARY KEY, ts INTEGER NOT NULL)")
        row = con.execute("SELECT v FROM meta WHERE k = 'receiver'").fetchone()
        if row is None:
            con.execute("INSERT INTO meta (k, v) VALUES ('receiver', ?)", (self._fp,))
        elif bytes(row[0]) != self._fp:
            raise ReplayStoreError("replay store belongs to another receiver key")

    def _run(self, work):
        con = None
        try:
            con = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
            con.execute("BEGIN IMMEDIATE")
            try:
                self._init(con)
                out = work(con)
                con.execute("COMMIT")
                return out
            except BaseException:
                try:
                    con.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise
        except sqlite3.Error:
            raise ReplayStoreError(_STORE) from None
        finally:
            if con is not None:
                con.close()

    def seen(self, msg_id):
        return self._run(lambda con: con.execute("SELECT 1 FROM seen WHERE id = ?", (bytes(msg_id),)).fetchone() is not None)

    def count(self):
        return self._run(lambda con: con.execute("SELECT COUNT(*) FROM seen").fetchone()[0])

    def commit(self, msg_id, timestamp, now=None):
        """Atomic: record the id after the output file is written. Raises ReplayError if it is already there."""
        t = int(time.time() if now is None else now)

        def work(con):
            con.execute("DELETE FROM seen WHERE ts < ?", (t - self.retention,))
            try:
                con.execute("INSERT INTO seen (id, ts) VALUES (?, ?)", (bytes(msg_id), int(timestamp)))
            except sqlite3.IntegrityError:
                raise ReplayError(_REPLAY) from None
        self._run(work)

    def forget(self, msg_id):
        """Undo commit() when the output file could not be put in place, so the message can be tried again.
        Only the tool calls this, after a failed write; it never runs on outside input."""
        self._run(lambda con: con.execute("DELETE FROM seen WHERE id = ?", (bytes(msg_id),)))
