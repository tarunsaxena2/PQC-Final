"""Week 5 (V8-3): key schedule v2, AES-256 option, labelled keys, hybrid-x25519 default."""
import pytest
from key_layer import (DEFAULT_MODE, KeyLayerError, KeysV2, default_mode, derive_for_mode_v2, derive_keys,
                       derive_keys_v2, generate_receiver_keys, write_qkd_keyfile, ek_file_info)
from key_layer.keys_v2 import LABELS

SS = bytes(range(32))


def test_default_is_aes256_with_named_lengths():
    k = derive_keys_v2(SS)
    assert k.aes_bits == 256
    assert k.lengths() == {"k_aes": 32, "k_perm": 16, "k_mac": 32, "k_hdr": 16, "k_sync": 16}


def test_aes128_option_lengths_and_block64():
    k = derive_keys_v2(SS, aes_bits=128)
    assert len(k.k_aes) == 16 and len(k.block64()) == 64
    assert k.block64() == bytes(k.k_aes) + bytes(k.k_perm) + bytes(k.k_mac)
    with pytest.raises(KeyLayerError):
        derive_keys_v2(SS).block64()                       # no 64-byte block for AES-256


def test_determinism():
    a, b = derive_keys_v2(SS), derive_keys_v2(SS)
    assert all(bytes(getattr(a, n)) == bytes(getattr(b, n)) for n in ("k_aes", "k_perm", "k_mac", "k_hdr", "k_sync"))


def test_every_key_differs_and_none_is_a_slice_of_another():
    k = derive_keys_v2(SS)
    keys = [bytes(k.k_aes), bytes(k.k_perm), bytes(k.k_mac), bytes(k.k_hdr), bytes(k.k_sync)]
    assert len(set(keys)) == 5
    for i, x in enumerate(keys):
        for j, y in enumerate(keys):
            if i != j:
                assert x not in y


def test_not_a_prefix_of_the_v1_block():
    v1 = derive_keys(SS)
    k = derive_keys_v2(SS, aes_bits=128)
    assert bytes(k.k_aes) != v1[:16] and bytes(k.k_perm) != v1[16:32] and bytes(k.k_mac) != v1[32:]


def test_context_is_bound_into_every_key():
    base = derive_keys_v2(SS, level=768, mode="pqc", aes_bits=256)
    others = [derive_keys_v2(SS, level=1024, mode="pqc", aes_bits=256),
              derive_keys_v2(SS, level=768, mode="hybrid-x25519", aes_bits=256),
              derive_keys_v2(SS, level=768, mode="pqc", aes_bits=128)]
    for o in others:
        for n in ("k_perm", "k_mac", "k_hdr", "k_sync"):
            assert bytes(getattr(base, n)) != bytes(getattr(o, n))
    assert bytes(base.k_aes)[:16] != bytes(others[2].k_aes)       # 256-bit key is not 128-bit key + 16 more bytes


def test_every_input_changes_every_key():
    base = derive_keys_v2(SS)
    other = derive_keys_v2(b"\xff" * 32)
    for n in ("k_aes", "k_perm", "k_mac", "k_hdr", "k_sync"):
        assert bytes(getattr(base, n)) != bytes(getattr(other, n))


def test_hybrid_qkdsim_input_and_clean_failures(tmp_path):
    f = tmp_path / "sim.key"
    write_qkd_keyfile(f)
    with_q = derive_for_mode_v2("hybrid-qkdsim", SS, f)
    assert bytes(with_q.k_aes) != bytes(derive_keys_v2(SS, mode="pqc").k_aes)
    with pytest.raises(KeyLayerError):
        derive_for_mode_v2("hybrid-qkdsim", SS, None)
    with pytest.raises(KeyLayerError):
        derive_for_mode_v2("hybrid-qkdsim", SS, tmp_path / "missing.key")
    with pytest.raises(KeyLayerError):
        derive_keys_v2(SS, b"\x01" * 16, mode="pqc")                 # K_QKD only in hybrid-qkdsim
    with pytest.raises(KeyLayerError):
        derive_keys_v2(SS, mode="hybrid-qkdsim")


@pytest.mark.parametrize("bad", [b"", b"\x00" * 31, b"\x00" * 33, "x" * 32, None])
def test_bad_shared_secret_is_rejected(bad):
    with pytest.raises(KeyLayerError):
        derive_keys_v2(bad)


def test_bad_parameters_are_rejected():
    for kw in ({"aes_bits": 192}, {"level": 640}, {"mode": "rsa"}):
        with pytest.raises(KeyLayerError):
            derive_keys_v2(SS, **kw)


def test_zeroise_and_repr_never_show_keys():
    k = derive_keys_v2(SS)
    text = repr(k)
    assert "secret" in text and bytes(k.k_aes).hex() not in text
    assert k.zeroise() == 5
    assert all(b == 0 for n in ("k_aes", "k_perm", "k_mac", "k_hdr", "k_sync") for b in getattr(k, n))


def test_labels_are_the_five_expected():
    assert LABELS == ("aes", "perm", "mac", "hdr", "sync")


# ---- hybrid-x25519 is the default ------------------------------------------------------------
def test_default_mode_constants():
    assert DEFAULT_MODE == "hybrid-x25519"
    assert default_mode(768) == "hybrid-x25519" and default_mode(512) == "pqc" and default_mode(1024) == "pqc"


def test_keygen_default_follows_default_mode(tmp_path):
    h = generate_receiver_keys(768, tmp_path / "a", "a long passphrase", backend="pure-python", log2n=10)
    assert h["hybrid"] is True and ek_file_info(h["ek_path"]) == (768, True)
    p = generate_receiver_keys(1024, tmp_path / "b", "a long passphrase", backend="pure-python", log2n=10)
    assert p["hybrid"] is False
    c = generate_receiver_keys(768, tmp_path / "c", "a long passphrase", backend="pure-python", log2n=10, hybrid=False)
    assert c["hybrid"] is False and ek_file_info(c["ek_path"]) == (768, False)
