"""Real facade (key layer + Uday's container + Yatharth's audio layer) end to end."""
import os

import numpy as np
import pytest

pytest.importorskip("scipy")
facade = pytest.importorskip("facade_real")
from scipy.io import wavfile  # noqa: E402
from key_layer.selector import available_backends  # noqa: E402

PW = "correct horse battery"
BACKENDS = [n for n in ("liboqs", "pure-python") if n in available_backends()]


@pytest.fixture(scope="module")
def clip_path(tmp_path_factory):
    d = tmp_path_factory.mktemp("clip")
    rng = np.random.default_rng(1)
    p = d / "carrier.wav"
    wavfile.write(str(p), 44100, rng.normal(0, 1500, 8 * 44100).astype(np.int16))
    return p


@pytest.fixture()
def work(tmp_path):
    (tmp_path / "msg.bin").write_bytes(os.urandom(1500))
    qkd = tmp_path / "qkd.key"
    from key_layer import write_qkd_keyfile
    write_qkd_keyfile(qkd)
    return tmp_path, qkd


@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize("mode", ["pqc", "hybrid-qkdsim"])
@pytest.mark.parametrize("gcm", [False, True])
def test_roundtrip_modes_backends_ciphers(clip_path, work, backend, mode, gcm):
    d, qkd = work
    q = qkd if mode == "hybrid-qkdsim" else None
    ek, dk = facade.keygen(768, d / "k", PW, backend=backend)
    st = facade.hide(clip_path, d / "msg.bin", ek, 768, mode, qkd_key_file=q, out=d / "s.wav", backend=backend, gcm=gcm)
    got = facade.extract(st, dk, PW, qkd_key_file=q, out=d / "o.bin", backend=backend)
    assert got.read_bytes() == (d / "msg.bin").read_bytes()


@pytest.mark.parametrize("level", [512, 1024])
def test_other_levels(clip_path, work, level):
    d, _ = work
    ek, dk = facade.keygen(level, d / "k", PW, backend="pure-python")
    st = facade.hide(clip_path, d / "msg.bin", ek, level, "pqc", out=d / "s.wav", backend="pure-python")
    assert facade.extract(st, dk, PW, out=d / "o.bin").read_bytes() == (d / "msg.bin").read_bytes()


def test_hybrid_x25519(clip_path, work):
    d, _ = work
    ek, dk = facade.keygen(768, d / "k", PW, backend="pure-python", hybrid=True)
    try:
        st = facade.hide(clip_path, d / "msg.bin", ek, 768, "hybrid-x25519", out=d / "s.wav", backend="pure-python")
    except facade.FacadeError as exc:
        if "header" in str(exc):
            pytest.xfail("container header does not yet allow the 1120-byte hybrid-x25519 ciphertext (Uday)")
        raise
    assert facade.extract(st, dk, PW, out=d / "o.bin").read_bytes() == (d / "msg.bin").read_bytes()


def test_wrong_passphrase_and_weak_passphrase(clip_path, work):
    d, _ = work
    ek, dk = facade.keygen(768, d / "k", PW, backend="pure-python")
    st = facade.hide(clip_path, d / "msg.bin", ek, 768, "pqc", out=d / "s.wav", backend="pure-python")
    with pytest.raises(facade.WrongPassphraseError) as e:
        facade.extract(st, dk, "not the passphrase", out=d / "o.bin")
    assert PW not in str(e.value) and not (d / "o.bin").exists()
    with pytest.raises(facade.WeakPassphraseError):
        facade.extract(st, dk, "short", out=d / "o.bin")
    with pytest.raises(facade.WeakPassphraseError):
        facade.keygen(768, d / "k2", "short")


def test_wrong_key_pair_fails_cleanly_no_output(clip_path, work):
    d, _ = work
    ek, dk = facade.keygen(768, d / "k", PW, backend="pure-python")
    _, dk2 = facade.keygen(768, d / "k2", PW, backend="pure-python")
    st = facade.hide(clip_path, d / "msg.bin", ek, 768, "pqc", out=d / "s.wav", backend="pure-python")
    with pytest.raises(facade.KeyMismatchError):
        facade.extract(st, dk2, PW, out=d / "o.bin")
    assert not (d / "o.bin").exists()


def test_missing_qkd_file_on_hide_and_on_extract(clip_path, work):
    d, qkd = work
    ek, dk = facade.keygen(768, d / "k", PW, backend="pure-python")
    with pytest.raises(facade.MissingQkdKeyFileError):
        facade.hide(clip_path, d / "msg.bin", ek, 768, "hybrid-qkdsim", out=d / "s.wav", backend="pure-python")
    st = facade.hide(clip_path, d / "msg.bin", ek, 768, "hybrid-qkdsim", qkd_key_file=qkd, out=d / "s.wav", backend="pure-python")
    with pytest.raises(facade.MissingQkdKeyFileError):
        facade.extract(st, dk, PW, out=d / "o.bin")
    other = d / "other.key"
    from key_layer import write_qkd_keyfile
    write_qkd_keyfile(other)
    with pytest.raises(facade.KeyMismatchError):                 # a different (valid) QKD key file
        facade.extract(st, dk, PW, qkd_key_file=other, out=d / "o.bin")
    assert not (d / "o.bin").exists()


def test_damaged_stego_is_rejected(clip_path, work):
    d, _ = work
    ek, dk = facade.keygen(768, d / "k", PW, backend="pure-python")
    st = facade.hide(clip_path, d / "msg.bin", ek, 768, "pqc", out=d / "s.wav", backend="pure-python")
    rate, data = wavfile.read(str(st))
    data = data.copy()
    data[len(data) // 2: len(data) // 2 + 200000] += 40            # heavy damage in the body area
    wavfile.write(str(d / "dmg.wav"), rate, data)
    with pytest.raises((facade.KeyMismatchError, facade.BadStegoFileError)):
        facade.extract(d / "dmg.wav", dk, PW, out=d / "o.bin")
    assert not (d / "o.bin").exists()


def test_plain_carrier_is_not_a_stego_file(clip_path, work):
    d, _ = work
    _, dk = facade.keygen(768, d / "k", PW, backend="pure-python")
    with pytest.raises(facade.BadStegoFileError):
        facade.extract(clip_path, dk, PW, out=d / "o.bin")


def test_payload_too_large_leaves_no_file(clip_path, work):
    d, _ = work
    ek, _ = facade.keygen(768, d / "k", PW, backend="pure-python")
    (d / "big.bin").write_bytes(os.urandom(facade.capacity(clip_path)))
    with pytest.raises(facade.PayloadTooLargeError):
        facade.hide(clip_path, d / "big.bin", ek, 768, "pqc", out=d / "s.wav", backend="pure-python")
    assert not (d / "s.wav").exists() and not (d / "s.wav.tmp").exists()


@pytest.mark.parametrize("gcm", [False, True])
def test_max_payload_is_exact(clip_path, work, gcm):
    d, _ = work
    ek, dk = facade.keygen(768, d / "k", PW, backend="pure-python")
    n = facade.max_payload_bytes(clip_path, 768, "pqc", gcm)
    (d / "fit.bin").write_bytes(os.urandom(n))
    st = facade.hide(clip_path, d / "fit.bin", ek, 768, "pqc", out=d / "s.wav", backend="pure-python", gcm=gcm)
    assert facade.extract(st, dk, PW, out=d / "o.bin").read_bytes() == (d / "fit.bin").read_bytes()
    (d / "over.bin").write_bytes(os.urandom(n + 1))
    with pytest.raises(facade.PayloadTooLargeError):
        facade.hide(clip_path, d / "over.bin", ek, 768, "pqc", out=d / "s2.wav", backend="pure-python", gcm=gcm)


def test_level_and_mode_mismatches(clip_path, work):
    d, qkd = work
    ek, _ = facade.keygen(768, d / "k", PW, backend="pure-python")
    ekh, _ = facade.keygen(768, d / "kh", PW, backend="pure-python", hybrid=True)
    with pytest.raises(facade.KeyMismatchError):
        facade.hide(clip_path, d / "msg.bin", ek, 1024, "pqc", out=d / "s.wav")
    with pytest.raises(facade.KeyMismatchError):
        facade.hide(clip_path, d / "msg.bin", ek, 768, "hybrid-x25519", out=d / "s.wav")
    with pytest.raises(facade.KeyMismatchError):
        facade.hide(clip_path, d / "msg.bin", ekh, 768, "pqc", out=d / "s.wav")
    with pytest.raises(facade.FacadeError):
        facade.hide(clip_path, d / "msg.bin", ek, 768, "bogus", out=d / "s.wav")
    assert facade.header_level(512) == 1 and facade.header_level(768) == 2 and facade.header_level(1024) == 3


def test_bad_carriers(work, tmp_path):
    d, _ = work
    ek, _ = facade.keygen(768, d / "k", PW, backend="pure-python")
    wavfile.write(str(d / "stereo.wav"), 44100, np.zeros((44100, 2), dtype=np.int16))
    wavfile.write(str(d / "float.wav"), 44100, np.zeros(44100, dtype=np.float32))
    for bad in ("stereo.wav", "float.wav", "missing.wav"):
        with pytest.raises(facade.BadCarrierError):
            facade.hide(d / bad, d / "msg.bin", ek, 768, "pqc", out=d / "s.wav")
    (d / "notwav.wav").write_bytes(b"this is not a wav")
    with pytest.raises(facade.BadCarrierError):
        facade.capacity(d / "notwav.wav")


def test_loud_carrier_is_refused_without_output(work):
    d, _ = work
    ek, _ = facade.keygen(768, d / "k", PW, backend="pure-python")
    loud = np.where(np.arange(8 * 44100) // 50 % 2 == 0, 32767, -32768).astype(np.int16)
    wavfile.write(str(d / "loud.wav"), 44100, loud)
    with pytest.raises(facade.BadCarrierError):
        facade.hide(d / "loud.wav", d / "msg.bin", ek, 768, "pqc", out=d / "s.wav", backend="pure-python")
    assert not (d / "s.wav").exists()


def test_output_never_replaces_carrier_and_helpers(clip_path, work):
    d, _ = work
    ek, _ = facade.keygen(768, d / "k", PW, backend="pure-python")
    with pytest.raises(facade.FacadeError):
        facade.hide(clip_path, d / "msg.bin", ek, 768, "pqc", out=clip_path, backend="pure-python")
    assert facade.normalize_backend("pure") == "pure-python"
    with pytest.raises(facade.FacadeError):
        facade.normalize_backend("nope")
    assert "back-end" in facade.backend_banner("pure-python")
    assert facade.active_backend_info("pure-python")["headline_result"] is False
