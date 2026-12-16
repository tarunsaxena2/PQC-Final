"""File-based key flow for the facade: classical and hybrid-x25519, package-level imports."""
import pytest
from key_layer import (DkStorageError, KeyLayerError, decapsulate_from_file, ek_file_info,
                       encapsulate_to_file_key, generate_receiver_keys, zeroise_all)
from backends_util import AVAILABLE

PW = "a long passphrase"
NAMES = [n for n, b in AVAILABLE.items() if 768 in b.levels]


def test_template_style_imports():
    from key_layer import (active_backend_info, backend_banner, derive_for_mode, select_backend,  # noqa: F401
                           zeroise_all, generate_receiver_keys, encapsulate_to_file_key, decapsulate_from_file)


@pytest.mark.parametrize("name", NAMES)
def test_hybrid_key_files_roundtrip(tmp_path, name):
    info = generate_receiver_keys(768, tmp_path, PW, backend=name, log2n=10, hybrid=True)
    assert info["hybrid"] is True and ek_file_info(info["ek_path"]) == (768, True)
    assert info["ek_path"].stat().st_size == 7 + 1184 + 32
    ct, ss1, b, lv = encapsulate_to_file_key(info["ek_path"], backend=name)
    assert len(ct) == 1120 and lv == 768 and isinstance(ss1, bytearray)
    ss2, _ = decapsulate_from_file(info["dk_path"], ct, PW, backend=name)
    assert bytes(ss2) == bytes(ss1)
    assert zeroise_all(ss1, ss2) == 2


@pytest.mark.parametrize("name", NAMES)
def test_classical_still_works_and_is_marked_not_hybrid(tmp_path, name):
    info = generate_receiver_keys(768, tmp_path, PW, backend=name, log2n=10, hybrid=False)
    assert ek_file_info(info["ek_path"]) == (768, False) and info["hybrid"] is False
    ct, ss1, _, _ = encapsulate_to_file_key(info["ek_path"], backend=name)
    assert len(ct) == 1088
    ss2, _ = decapsulate_from_file(info["dk_path"], ct, PW, backend=name)
    assert bytes(ss2) == bytes(ss1)


def test_hybrid_only_for_768(tmp_path):
    with pytest.raises(KeyLayerError):
        generate_receiver_keys(1024, tmp_path, PW, backend="pure-python", log2n=10, hybrid=True)


def test_ciphertext_length_must_match_key_kind(tmp_path):
    h = generate_receiver_keys(768, tmp_path / "h", PW, backend="pure-python", log2n=10, hybrid=True)
    c = generate_receiver_keys(768, tmp_path / "c", PW, backend="pure-python", log2n=10, hybrid=False)
    ct_h, _, _, _ = encapsulate_to_file_key(h["ek_path"], backend="pure-python")
    ct_c, _, _, _ = encapsulate_to_file_key(c["ek_path"], backend="pure-python")
    with pytest.raises(KeyLayerError):
        decapsulate_from_file(c["dk_path"], ct_h, PW)          # hybrid ct, classical key
    with pytest.raises(KeyLayerError):
        decapsulate_from_file(h["dk_path"], ct_c, PW)          # classical ct, hybrid key


def test_wrong_passphrase_hybrid(tmp_path):
    h = generate_receiver_keys(768, tmp_path, PW, backend="pure-python", log2n=10, hybrid=True)
    ct, _, _, _ = encapsulate_to_file_key(h["ek_path"], backend="pure-python")
    with pytest.raises(DkStorageError):
        decapsulate_from_file(h["dk_path"], ct, "not the passphrase")
