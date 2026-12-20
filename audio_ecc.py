"""V8-6: keyed sync marker + Reed-Solomon ECC for the audio layer."""
import hashlib
import hmac

import numpy as np
from reedsolo import RSCodec, ReedSolomonError

NSYM = 16            # parity bytes per 255-byte block (corrects NSYM//2 bad bytes)
BLOCK = 255
SYNC_BITS = 64
SYNC_MAX_ERRORS = 8  # max mismatching marker bits still accepted


class EccError(Exception):
    """Too much damage for Reed-Solomon to repair."""


class SyncError(Exception):
    """Sync marker not found (wrong key, heavy damage, or too much trimming)."""


def derive_sync(k_hdr: bytes) -> np.ndarray:
    digest = hmac.new(k_hdr, b"sync-marker", hashlib.sha256).digest()
    raw = np.frombuffer(digest[: SYNC_BITS // 8], dtype=np.uint8)
    return np.unpackbits(raw)


def bytes_to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def bits_to_bytes(bits: np.ndarray) -> bytes:
    return np.packbits(np.asarray(bits, dtype=np.uint8)).tobytes()


def coded_len(n: int, nsym: int = NSYM) -> int:
    """Length in bytes after RS encoding n bytes (receiver computes this from payload_len)."""
    k = BLOCK - nsym
    blocks = -(-n // k)
    return n + blocks * nsym


def rs_encode(data: bytes, nsym: int = NSYM) -> bytes:
    return bytes(RSCodec(nsym).encode(data))


def rs_decode(coded: bytes, nsym: int = NSYM) -> bytes:
    try:
        return bytes(RSCodec(nsym).decode(coded)[0])
    except ReedSolomonError as exc:
        raise EccError("too many errors to correct") from exc


def find_sync(read_bits, marker: np.ndarray, offsets) -> int:
    """read_bits(offset) -> first len(marker) bits read with the frame grid starting at that sample offset.
    Returns the offset with the smallest Hamming distance, or raises SyncError."""
    best_off, best_d = None, len(marker) + 1
    for off in offsets:
        bits = np.asarray(read_bits(off))[: len(marker)]
        if len(bits) < len(marker):
            continue
        d = int(np.count_nonzero(bits != marker))
        if d < best_d:
            best_off, best_d = off, d
    if best_off is None or best_d > SYNC_MAX_ERRORS:
        raise SyncError(f"sync marker not found (best distance {best_d})")
    return best_off
