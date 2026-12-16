import pytest
from key_layer import FIPS203_SIZES, KeyLayerError
from key_layer.dk_storage import DkStorageError
from key_layer.keygen_tool import decapsulate_from_file, encapsulate_to_file_key, generate_receiver_keys
from backends_util import backend_levels

PW = "a long passphrase"


@pytest.mark.parametrize("name,level", backend_levels())
def test_keygen_files_roundtrip(tmp_path, name, level):
    info = generate_receiver_keys(level, tmp_path, PW, backend=name, log2n=10, hybrid=False)   # plain ML-KEM key pair
    assert info["ek_path"].exists() and info["dk_path"].exists()
    assert info["backend"] == name and "label" in info
    ct, ss1, b, lv = encapsulate_to_file_key(info["ek_path"], backend=name)
    assert lv == level and len(ct) == FIPS203_SIZES[level][2]
    ss2, _ = decapsulate_from_file(info["dk_path"], ct, PW, backend=name)
    assert bytes(ss2) == ss1


def test_wrong_passphrase_and_overwrite(tmp_path):
    info = generate_receiver_keys(768, tmp_path, PW, backend="pure-python", log2n=10)
    ct, _, _, _ = encapsulate_to_file_key(info["ek_path"], backend="pure-python")
    with pytest.raises(DkStorageError):
        decapsulate_from_file(info["dk_path"], ct, "not the passphrase")
    with pytest.raises(KeyLayerError):
        generate_receiver_keys(768, tmp_path, PW, backend="pure-python", log2n=10)
    generate_receiver_keys(768, tmp_path, PW, backend="pure-python", log2n=10, overwrite=True)


def test_wrong_length_ciphertext_refused(tmp_path):
    info = generate_receiver_keys(768, tmp_path, PW, backend="pure-python", log2n=10)
    with pytest.raises(KeyLayerError):
        decapsulate_from_file(info["dk_path"], b"short", PW)


def test_no_secret_in_info(tmp_path):
    info = generate_receiver_keys(768, tmp_path, PW, backend="pure-python", log2n=10)
    assert PW not in repr(info)
