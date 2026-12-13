"""T4: HKDF determinism and key separation (K_AES, K_perm, K_MAC); 64 B output; hybrid input."""
import pytest
from key_layer import QkdKeyFileError, KeyLayerError, derive_keys, split_keys, write_qkd_keyfile
from key_layer.modes import MODE_NAMES, derive_for_mode

SS = bytes(range(32))


def test_t4_64_bytes_and_layout():
    okm = derive_keys(SS)
    a, p, m = split_keys(okm)
    assert len(okm) == 64 and (len(a), len(p), len(m)) == (16, 16, 32) and a + p + m == okm


def test_t4_determinism():
    assert derive_keys(SS) == derive_keys(SS)
    assert derive_keys(SS, b"\x01" * 16) == derive_keys(SS, b"\x01" * 16)


def test_t4_key_separation():
    a, p, m = split_keys(derive_keys(SS))
    assert len({a, p, m[:16], m[16:]}) == 4          # no repeated block inside the output


def test_t4_each_input_changes_every_key():
    base = split_keys(derive_keys(SS))
    for other in (split_keys(derive_keys(b"\xff" * 32)), split_keys(derive_keys(SS, b"\x02" * 16))):
        assert all(x != y for x, y in zip(base, other))


def test_t4_hybrid_input_is_ss_then_kqkd():
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    k = b"\x05" * 16
    expect = HKDF(algorithm=hashes.SHA256(), length=64, salt=None, info=b"pqc-stego-v1").derive(SS + k)
    assert derive_keys(SS, k) == expect


def test_t4_modes(tmp_path):
    f = tmp_path / "sim.key"
    write_qkd_keyfile(f)
    assert derive_for_mode("pqc", SS) == derive_keys(SS)
    assert derive_for_mode("hybrid-x25519", SS) == derive_keys(SS)
    assert derive_for_mode("hybrid-qkdsim", SS, f) != derive_keys(SS)
    with pytest.raises(KeyLayerError):
        derive_for_mode("hybrid-qkdsim", SS)                        # no key file given
    with pytest.raises(QkdKeyFileError):
        derive_for_mode("hybrid-qkdsim", SS, tmp_path / "missing")  # key file missing
    with pytest.raises(KeyLayerError):
        derive_for_mode("quantum", SS)
    assert MODE_NAMES == ("pqc", "hybrid-x25519", "hybrid-qkdsim")
