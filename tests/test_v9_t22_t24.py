"""Week 6 (v9) D3 key tests T22-T24, plus the F-14a combiner and the F-11 stego key."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

from key_layer import KeyLayerError, generate_receiver_keys  # noqa: E402
from key_layer import hybrid_x25519 as H, selector, sender_auth as SA  # noqa: E402
from key_layer.dk_storage import DEFAULT_LOG2_N, DkStorageError, write_dk_encrypted  # noqa: E402
from key_layer.receiver_auth import ReceiverAuthError, sign_receiver_key, verify_receiver_key  # noqa: E402
from key_layer.stego_key import position_seed, read_stego_key, write_stego_key  # noqa: E402

PW = "a long passphrase"
needs_sig = pytest.mark.skipif(not SA.available(), reason="liboqs without ML-DSA-65")


def _identity(d, name):
    info = SA.generate_sender_keys(d, PW, basename=name, log2n=10)
    return info, SA.Signer.from_file(info["sk_path"], PW)


@needs_sig
def test_t22_swapped_receiver_key_or_signature_is_refused(tmp_path):
    real, signer = _identity(tmp_path, "bob")
    _, mallory = _identity(tmp_path, "mallory")
    pins = tmp_path / "pins.json"
    SA.PinStore(pins).add("bob", real["vk_path"], real["fingerprint"])
    ek = generate_receiver_keys(768, tmp_path / "r", PW, log2n=10)["ek_path"]
    evil = generate_receiver_keys(768, tmp_path / "m", PW, log2n=10)["ek_path"]
    good = sign_receiver_key(ek, signer)
    assert verify_receiver_key(ek, pins, "bob")[0] == 768
    with pytest.raises(ReceiverAuthError):                       # swapped key, real signature
        verify_receiver_key(evil, pins, "bob", good)
    with pytest.raises(ReceiverAuthError):                       # attacker's key and attacker's signature
        verify_receiver_key(evil, pins, "bob", sign_receiver_key(evil, mallory))
    with pytest.raises(ReceiverAuthError):                       # no signature
        verify_receiver_key(ek, pins, "bob", tmp_path / "none.sig")
    with pytest.raises(ReceiverAuthError, match="receiver name"):  # nothing pinned under this name
        verify_receiver_key(ek, pins, "carol")
    raw = bytearray(good.read_bytes())
    raw[-1] ^= 1
    good.write_bytes(bytes(raw))
    with pytest.raises(ReceiverAuthError):                       # damaged signature
        verify_receiver_key(ek, pins, "bob")


def test_t23_short_passphrase_is_refused(tmp_path):
    assert DEFAULT_LOG2_N == 17
    with pytest.raises(DkStorageError, match="12"):
        write_dk_encrypted(tmp_path / "d", 768, b"x" * 2400, "eleven-char", log2n=10)
    assert not (tmp_path / "d").exists()
    write_dk_encrypted(tmp_path / "d", 768, b"x" * 2400, "twelve-chars", log2n=10)
    with pytest.raises(SA.SenderAuthError, match="12"):
        SA.generate_sender_keys(tmp_path, "eleven-char")


def test_t24_no_silent_fallback_without_liboqs(monkeypatch):
    real = selector._probe

    def no_oqs(name):
        if name == "liboqs":
            raise KeyLayerError("liboqs missing")
        return real(name)
    monkeypatch.setattr(selector, "_probe", no_oqs)
    with pytest.raises(KeyLayerError, match="liboqs is not available"):
        selector.select_backend("auto", 768)
    assert selector.select_backend("pure-python", 768).name == "pure-python"   # only when asked


def test_f14a_combiner_binds_ciphertexts_and_public_keys():
    base = [b"m" * 32, b"x" * 32, b"c" * 1088, b"e" * 32, b"k" * 1184, b"p" * 32]
    ref = H._combine(*base)
    for i in range(len(base)):
        changed = list(base)
        changed[i] = bytes([changed[i][0] ^ 1]) + changed[i][1:]
        assert H._combine(*changed) != ref


def test_f14a_hybrid_roundtrip_matches_on_both_sides():
    b = selector.select_backend("pure-python", 768)
    ek, dk = H.keygen(b)
    ct, ss = H.encaps(ek, b)
    assert H.decaps(dk, ct, b) == ss


def test_stego_key_file_and_seed(tmp_path):
    a, b = write_stego_key(tmp_path / "a.key"), write_stego_key(tmp_path / "b.key")
    ka, kb = read_stego_key(a), read_stego_key(b)
    assert position_seed(ka, b"ek") != position_seed(kb, b"ek")
    assert position_seed(ka, b"ek") != position_seed(ka, b"ek2")
    with pytest.raises(KeyLayerError):
        write_stego_key(a)
    a.write_bytes(a.read_bytes()[:-1])
    with pytest.raises(KeyLayerError):
        read_stego_key(a)


@pytest.mark.parametrize("container", ["v1", "v2"])
def test_short_passphrase_exit_code_is_2_for_both_keygens(tmp_path, monkeypatch, container):
    import tool_cli_v2 as CLI
    if not SA.available():
        pytest.skip("liboqs without ML-DSA-65")
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, "eleven-char")
    monkeypatch.setenv(CLI.ENV_SIGN, "eleven-char")
    for command in ("keygen", "sign-keygen"):
        assert CLI.main(["--container", container, command, "--out", str(tmp_path / command)]) == 2
