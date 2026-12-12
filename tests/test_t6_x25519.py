import os
import pytest
import container as c
from helpers import make_header


@pytest.mark.parametrize("gcm", [False, True])
def test_every_header_bit_flip_rejected_in_x25519_mode(gcm):
    data, keys = os.urandom(120), os.urandom(64)
    h = make_header(120, gcm, level=2, mode=c.MODE_HYBRID_X25519)
    bits = c.pack(data, keys, h)
    raw = c.header_encode(h)
    assert len(raw) == 1131
    for i in range(len(raw)):
        for b in range(8):
            bad = bytearray(raw)
            bad[i] ^= 1 << b
            with pytest.raises(c.ContainerError):
                c.unpack(bits, keys, c.header_decode(bytes(bad)))