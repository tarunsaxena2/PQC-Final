"""Key layer + container (Uday) fit together: key sizes, level codes, header, pack/unpack.

The container's Header uses level codes 1, 2, 3; the key layer uses 512, 768, 1024.
LEVEL_CODE is the agreed mapping. Runs against Uday's stub today and his real code later.
"""
import pytest

pytest.importorskip("numpy")
import container as C  # noqa: E402
from key_layer import FIPS203_SIZES, derive_keys, split_keys, stub  # noqa: E402

LEVEL_CODE = {512: 1, 768: 2, 1024: 3}


@pytest.mark.parametrize("level", [512, 768, 1024])
def test_ciphertext_length_matches_container_table(level):
    assert C.CT_LEN[LEVEL_CODE[level]] == FIPS203_SIZES[level][2]


@pytest.mark.parametrize("level", [512, 768, 1024])
@pytest.mark.parametrize("mode", [C.MODE_PQC, C.MODE_HYBRID_X25519, C.MODE_HYBRID_QKDSIM])
def test_keys_header_pack_unpack_roundtrip(level, mode):
    if mode == C.MODE_HYBRID_X25519 and level != 768:
        pytest.skip("hybrid-x25519 exists for ML-KEM-768 only")
    ek, dk = stub.keygen(level)
    ct, ss = stub.encaps(ek)
    if mode == C.MODE_HYBRID_X25519:
        ct = ct + b"\x07" * 32                      # ML-KEM ciphertext + sender's X25519 public key (1120 B)
    k_qkd = b"\x09" * 16 if mode == C.MODE_HYBRID_QKDSIM else None
    keys = derive_keys(ss, k_qkd)
    assert len(keys) == 64
    split_keys(keys)
    data = b"hello container " * 20
    hdr = C.Header(level=LEVEL_CODE[level], mode=mode, kem_ct=ct, body_len=C.body_length(len(data)))
    dec = C.header_decode(C.header_encode(hdr))
    assert (dec.level, dec.mode, dec.kem_ct) == (hdr.level, mode, ct)
    bits = C.pack(data, keys, hdr)
    assert len(bits) // 8 == C.body_length(len(data))      # body_length agrees with pack output
    assert C.unpack(bits, keys, hdr) == data


def test_wrong_keys_do_not_return_the_file():
    ek, dk = stub.keygen(768)
    ct, ss = stub.encaps(ek)
    keys, other = derive_keys(ss), derive_keys(b"\x01" * 32)
    data = b"secret file " * 10
    hdr = C.Header(level=2, mode=C.MODE_PQC, kem_ct=ct, body_len=C.body_length(len(data)))
    bits = C.pack(data, keys, hdr)
    try:
        out = C.unpack(bits, other, hdr)
    except C.ContainerError:
        return
    assert out != data
