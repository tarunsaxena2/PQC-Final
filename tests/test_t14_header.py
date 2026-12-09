import os
import pytest
import container as c

COMBOS = ([(level, mode) for level in (1, 2, 3) for mode in (c.MODE_PQC, c.MODE_HYBRID_QKDSIM)]
          + [(2, c.MODE_HYBRID_X25519)])


@pytest.mark.parametrize("gcm", [False, True])
@pytest.mark.parametrize("level,mode", COMBOS)
def test_round_trip(level, mode, gcm):
    h = c.Header(level=level, mode=mode, kem_ct=os.urandom(c.ct_len(level, mode)), body_len=12345, gcm=gcm)
    raw = c.header_encode(h)
    assert len(raw) == c.header_len(level, mode) == 7 + c.ct_len(level, mode) + 4
    assert c.peek_header_len(raw[:c.PREFIX_LEN]) == len(raw)
    assert c.header_decode(raw) == h


def test_header_sizes():
    assert c.header_len(2, c.MODE_PQC) == 1099
    assert c.header_len(2, c.MODE_HYBRID_QKDSIM) == 1099
    assert c.header_len(2, c.MODE_HYBRID_X25519) == 1131


@pytest.mark.parametrize("level", [1, 3])
def test_x25519_requires_level_2(level):
    with pytest.raises(c.ContainerError):
        c.header_len(level, c.MODE_HYBRID_X25519)


def test_ct_field_length_is_enforced_per_mode():
    with pytest.raises(c.ContainerError):
        c.header_encode(c.Header(level=2, mode=c.MODE_HYBRID_X25519, kem_ct=bytes(1088), body_len=1))
    with pytest.raises(c.ContainerError):
        c.header_encode(c.Header(level=2, mode=c.MODE_PQC, kem_ct=bytes(1120), body_len=1))


def test_decode_rejects_bad_input():
    h = c.Header(level=2, mode=0, kem_ct=bytes(1088), body_len=1)
    raw = bytearray(c.header_encode(h))
    for bad in (b"", raw[:10], raw[:-1], b"XXXX" + raw[4:]):
        with pytest.raises(c.ContainerError):
            c.header_decode(bytes(bad))
    reserved = bytearray(raw)
    reserved[6] |= 0x40
    with pytest.raises(c.ContainerError):
        c.header_decode(bytes(reserved))
    unknown = bytearray(raw)
    unknown[6] = 7
    with pytest.raises(c.ContainerError):
        c.header_decode(bytes(unknown))