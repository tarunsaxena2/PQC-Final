import os
import pytest
import container as c
from helpers import make_header

MODES = [c.MODE_PQC, c.MODE_HYBRID_X25519, c.MODE_HYBRID_QKDSIM]


@pytest.mark.parametrize("gcm", [False, True])
@pytest.mark.parametrize("mode", MODES)
def test_wrong_key_fails_cleanly(mode, gcm):
    # A wrong dk gives a different shared secret (implicit rejection), hence different keys.
    data = os.urandom(500)
    right, wrong = os.urandom(64), os.urandom(64)
    h = make_header(500, gcm, mode=mode)
    bits = c.pack(data, right, h)
    with pytest.raises(c.ContainerError):
        c.unpack(bits, wrong, h)


def test_wrong_key_and_tamper_give_the_same_message():
    data, keys = os.urandom(100), os.urandom(64)
    h = make_header(100)
    bits = c.pack(data, keys, h)
    with pytest.raises(c.ContainerError) as wrong:
        c.unpack(bits, os.urandom(64), h)
    bad = bits.copy()
    bad[40] ^= 1
    with pytest.raises(c.ContainerError) as tampered:
        c.unpack(bad, keys, h)
    assert str(wrong.value) == str(tampered.value)


def test_bad_key_length_rejected():
    with pytest.raises(c.ContainerError):
        c.pack(b"x", os.urandom(63), make_header(1))


def test_hybrid_qkdsim_extract_without_key_file_fails_cleanly(tmp_path):
    """Wired to the real facade (key layer + container + audio): extract without the simulated-QKD key file."""
    F = pytest.importorskip("facade_real")
    np = pytest.importorskip("numpy")
    from scipy.io import wavfile
    from key_layer import write_qkd_keyfile
    pw = "t11-test-passphrase"
    wavfile.write(str(tmp_path / "c.wav"), 44100, np.random.default_rng(5).normal(0, 1500, 6 * 44100).astype(np.int16))
    (tmp_path / "m.bin").write_bytes(os.urandom(300))
    qkd = write_qkd_keyfile(tmp_path / "q.key")
    ek, dk = F.keygen(768, tmp_path / "k", pw, backend="pure-python")
    stego = F.hide(tmp_path / "c.wav", tmp_path / "m.bin", ek, 768, "hybrid-qkdsim", qkd_key_file=qkd,
                   out=tmp_path / "s.wav", backend="pure-python")
    with pytest.raises(F.MissingQkdKeyFileError):
        F.extract(stego, dk, pw, out=tmp_path / "o.bin", backend="pure-python")
    assert not (tmp_path / "o.bin").exists()                                  # no partial output
    ok = F.extract(stego, dk, pw, qkd_key_file=qkd, out=tmp_path / "o2.bin", backend="pure-python")
    assert ok.read_bytes() == (tmp_path / "m.bin").read_bytes()               # the right file still works
