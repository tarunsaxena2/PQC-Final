import pytest
from key_layer import hybrid_x25519 as H
from key_layer import KeyLayerError, derive_keys
from backends_util import AVAILABLE


@pytest.mark.parametrize("name", list(AVAILABLE))
def test_hybrid_roundtrip_sizes(name):
    from key_layer.selector import select_backend
    b = select_backend(name, 768)
    ek, dk = H.keygen(b)
    assert len(ek) == 1184 + 32
    ct, ss = H.encaps(ek, b)
    assert len(ct) == 1088 + 32 and len(ss) == 32
    assert H.decaps(dk, ct, b) == ss
    assert len(derive_keys(ss)) == 64


def test_hybrid_changes_if_either_half_is_altered():
    ek, dk = H.keygen()
    ct, ss = H.encaps(ek)
    bad_x = bytearray(ct); bad_x[-1] ^= 1                  # change the X25519 part
    assert H.decaps(dk, bytes(bad_x)) != ss
    bad_m = bytearray(ct); bad_m[10] ^= 1                  # change the ML-KEM part
    assert H.decaps(dk, bytes(bad_m)) != ss


def test_hybrid_wrong_lengths():
    with pytest.raises(KeyLayerError):
        H.encaps(b"short")
    ek, dk = H.keygen()
    with pytest.raises(KeyLayerError):
        H.decaps(dk, b"short")


def test_header_must_allow_1120_byte_ciphertext():
    """Interface gap to settle with Uday: his header_encode accepts only 1088 B at level 2."""
    np = pytest.importorskip("numpy")
    C = pytest.importorskip("container")
    ek, dk = H.keygen()
    ct, _ = H.encaps(ek)
    hdr = C.Header(level=2, mode=C.MODE_HYBRID_X25519, kem_ct=ct, body_len=100)
    try:
        C.header_encode(hdr)
    except C.ContainerError:
        pytest.xfail("container header rejects the 1120-byte hybrid-x25519 ciphertext (needs Uday's change)")
