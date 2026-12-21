import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import os
import numpy as np
import pytest
from audio_ecc import (NSYM, EccError, SyncError, bits_to_bytes, bytes_to_bits,
                       coded_len, derive_sync, find_sync, rs_decode, rs_encode,
                       SYNC_BITS)

RNG = np.random.default_rng(1)


def test_roundtrip_sizes():
    for n in (0, 1, 100, 239, 240, 1000, 5000):
        data = os.urandom(n)
        coded = rs_encode(data)
        assert len(coded) == coded_len(n)
        assert rs_decode(coded) == data


def test_corrects_bit_flips():
    data = os.urandom(200)
    bits = bytes_to_bits(rs_encode(data)).copy()
    for pos in RNG.choice(len(bits), 6, replace=False):   # 6 flips -> <= 6 bad bytes
        bits[pos] ^= 1
    assert rs_decode(bits_to_bytes(bits)) == data


def test_corrects_max_bad_bytes():
    data = os.urandom(200)
    coded = bytearray(rs_encode(data))
    for pos in RNG.choice(len(coded), NSYM // 2, replace=False):
        coded[pos] ^= 0xFF
    assert rs_decode(bytes(coded)) == data


def test_too_much_damage_is_not_silent():
    data = os.urandom(200)
    coded = bytearray(rs_encode(data))
    for pos in RNG.choice(len(coded), 40, replace=False):
        coded[pos] ^= 0xFF
    try:
        out = rs_decode(bytes(coded))
        assert out != data or False, "damaged data must not decode to the original"
    except EccError:
        pass


def test_sync_deterministic_and_key_dependent():
    a1, a2, b = derive_sync(b"A" * 16), derive_sync(b"A" * 16), derive_sync(b"B" * 16)
    assert len(a1) == SYNC_BITS
    assert (a1 == a2).all()
    assert not (a1 == b).all()


def _signal(marker, pos, total=400, flips=0):
    sig = RNG.integers(0, 2, total).astype(np.uint8)
    sig[pos:pos + len(marker)] = marker
    for p in RNG.choice(len(marker), flips, replace=False):
        sig[pos + p] ^= 1
    return sig


def test_find_sync_with_offset_and_errors():
    m = derive_sync(b"A" * 16)
    sig = _signal(m, 37, flips=5)
    assert find_sync(lambda off: sig[off:off + len(m)], m, range(0, 120)) == 37


def test_find_sync_wrong_key_fails():
    m = derive_sync(b"A" * 16)
    sig = _signal(m, 37)
    with pytest.raises(SyncError):
        find_sync(lambda off: sig[off:off + len(m)], derive_sync(b"B" * 16), range(0, 120))
