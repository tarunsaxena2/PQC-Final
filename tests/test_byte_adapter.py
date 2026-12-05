import os
import pytest
import container as c
from helpers import make_header


@pytest.mark.parametrize("gcm", [False, True])
def test_byte_round_trip(gcm):
    data, keys = os.urandom(300), os.urandom(64)
    h = make_header(300, gcm)
    body = c.pack_bytes(data, keys, h)
    assert isinstance(body, bytes) and len(body) == h.body_len
    assert c.unpack_bytes(body, keys, h) == data


def test_bits_and_bytes_agree():
    data, keys = os.urandom(50), os.urandom(64)
    h = make_header(50)
    bits = c.pack(data, keys, h)
    assert c.bytes_to_bits(c.bits_to_bytes(bits)).tolist() == bits.tolist()


@pytest.mark.parametrize("gcm", [False, True])
def test_flipped_byte_is_rejected(gcm):
    data, keys = os.urandom(100), os.urandom(64)
    h = make_header(100, gcm)
    body = bytearray(c.pack_bytes(data, keys, h))
    body[len(body) // 2] ^= 1
    with pytest.raises(c.ContainerError):
        c.unpack_bytes(bytes(body), keys, h)
