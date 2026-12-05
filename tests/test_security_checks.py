import os
import pytest
import container as c
import container_crypto as cc
from helpers import make_header


def test_mac_checked_before_decrypt(monkeypatch):
    data, keys = os.urandom(100), os.urandom(64)
    h = make_header(100)
    bits = c.pack(data, keys, h)
    bad = bits.copy()
    bad[200] ^= 1

    def boom(*a, **k):
        raise AssertionError("decryption reached before the MAC check")
    monkeypatch.setattr(cc, "Cipher", boom)
    with pytest.raises(c.ContainerError):
        c.unpack(bad, keys, h)


def test_error_text_has_no_key_material():
    data, keys = os.urandom(100), os.urandom(64)
    h = make_header(100)
    bits = c.pack(data, keys, h)
    with pytest.raises(c.ContainerError) as e:
        c.unpack(bits, os.urandom(64), h)
    assert keys.hex() not in str(e.value) and h.kem_ct.hex() not in str(e.value)


def test_wrong_bit_length_is_rejected():
    data, keys = os.urandom(100), os.urandom(64)
    h = make_header(100)
    bits = c.pack(data, keys, h)
    with pytest.raises(c.ContainerError):
        c.unpack(bits[:-8], keys, h)
