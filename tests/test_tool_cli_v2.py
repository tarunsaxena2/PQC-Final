"""Facade v2 + CLI v2: every flow on the MOCK and on the REAL modules (D2). Error cases map to exit codes 3-7."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

CODE = Path(__file__).resolve().parents[1] / "code"
sys.path.insert(0, str(CODE))

import facade_v2 as R  # noqa: E402
import tool_cli_v2 as CLI  # noqa: E402
from key_layer import signing as SIGN  # noqa: E402

PW, SPW = "tester-pass-1", "signer-pass-1"
SECRET = b"week5 secret message"

needs_dsa = pytest.mark.skipif(not SIGN.available(), reason="liboqs without ML-DSA-65")


@pytest.fixture(params=["mock", pytest.param("real", marks=needs_dsa)])
def env(request, tmp_path, monkeypatch):
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, PW)
    monkeypatch.setenv(CLI.ENV_SIGN, SPW)
    t = np.arange(44100 * 8)
    audio = (6000 * np.sin(t / 7.0) + np.random.default_rng(2).normal(0, 300, t.size)).astype(np.int16)
    wavfile.write(str(tmp_path / "c.wav"), 44100, audio)
    (tmp_path / "m.txt").write_bytes(SECRET)
    pre = ["--mock"] if request.param == "mock" else []

    def run(*args):
        return CLI.main(["--container", "v1"] + pre + [str(a) for a in args])
    assert run("keygen", "--out", tmp_path) == 0
    assert run("sign-keygen", "--out", tmp_path) == 0
    return run, tmp_path


def hide(run, d, *extra, out="s.wav"):
    return run("hide", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", d / "receiver_768.ek",
               "--out", d / out, *extra)


def extract(run, d, *extra, stego="s.wav", out="o.txt"):
    return run("extract", "--stego", d / stego, "--dk", d / "receiver_768.dk.enc", "--out", d / out, *extra)


def test_plain_roundtrip(env):
    run, d = env
    assert hide(run, d) == 0 and extract(run, d) == 0
    assert (d / "o.txt").read_bytes() == SECRET


def test_ct_file_roundtrip_and_missing_ct_file(env, capsys):
    run, d = env
    assert hide(run, d, "--ct-file", d / "ct.bin") == 0 and (d / "ct.bin").is_file()
    assert extract(run, d, "--ct-file", d / "ct.bin") == 0
    assert (d / "o.txt").read_bytes() == SECRET
    (d / "o.txt").unlink()
    assert extract(run, d) == 4                         # no ct file: cannot decrypt, hint in the message
    assert "--ct-file" in capsys.readouterr().err
    assert not (d / "o.txt").exists()
    assert extract(run, d, "--ct-file", d / "nope.bin") == 5


def test_sign_verify_roundtrip(env, capsys):
    run, d = env
    assert hide(run, d, "--sign", d / "sender_sign.sk") == 0 and (d / "s.wav.sig").is_file()
    assert extract(run, d, "--verify", d / "sender_sign.vk") == 0
    assert "VALID" in capsys.readouterr().out
    assert (d / "o.txt").read_bytes() == SECRET


def test_all_three_flags(env):
    run, d = env
    assert hide(run, d, "--ct-file", d / "ct.bin", "--sign", d / "sender_sign.sk", "--sig-out", d / "x.sig") == 0
    assert extract(run, d, "--ct-file", d / "ct.bin", "--verify", d / "sender_sign.vk", "--sig-file", d / "x.sig") == 0


def test_wrong_sender_key_exit3_and_no_output(env, tmp_path_factory):
    run, d = env
    other = tmp_path_factory.mktemp("other")
    os.environ[CLI.ENV_SIGN] = "other-signer-9"
    assert run("sign-keygen", "--out", other) == 0
    os.environ[CLI.ENV_SIGN] = SPW
    hide(run, d, "--sign", d / "sender_sign.sk")
    assert extract(run, d, "--verify", other / "sender_sign.vk") == 3
    assert not (d / "o.txt").exists()


def test_missing_signature_file_exit5(env):
    run, d = env
    hide(run, d)
    assert extract(run, d, "--verify", d / "sender_sign.vk") == 5


def test_wrong_signing_passphrase_exit4(env, monkeypatch):
    run, d = env
    monkeypatch.setenv(CLI.ENV_SIGN, "not-the-pass-1")
    assert hide(run, d, "--sign", d / "sender_sign.sk") == 4
    assert not (d / "s.wav").exists()


def test_wrong_passphrase_exit4(env, monkeypatch):
    run, d = env
    hide(run, d)
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, "a-wrong-pass-9")
    assert extract(run, d) == 4


def test_unsupported_audio_exit6(env):
    run, d = env
    wavfile.write(str(d / "st.wav"), 44100, np.zeros((44100, 2), dtype=np.int16))
    assert run("hide", "--carrier", d / "st.wav", "--file", d / "m.txt", "--ek", d / "receiver_768.ek",
               "--out", d / "z.wav") == 6


def test_not_a_stego_exit6(env):
    run, d = env
    assert extract(run, d, stego="c.wav") == 6


def test_payload_too_large_exit7(env):
    run, d = env
    (d / "big.bin").write_bytes(os.urandom(200000))
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "big.bin", "--ek", d / "receiver_768.ek",
               "--out", d / "z.wav") == 7


def test_missing_input_files_exit2(env):
    run, d = env
    assert run("hide", "--carrier", d / "none.wav", "--file", d / "m.txt", "--ek", d / "receiver_768.ek") == 2


def test_failed_hide_leaves_no_files(env):
    run, d = env
    assert hide(run, d, "--ct-file", d / "ct.bin", "--sign", d / "sender_sign.sk", out="s2.wav") == 0
    (d / "s2.wav").unlink()
    assert hide(run, d, "--ct-file", d / "ct2.bin", "--sign", d / "missing.sk", out="s3.wav") != 0
    assert not (d / "s3.wav").exists() and not (d / "ct2.bin").exists()


def test_exit_code_table_covers_every_error_class():
    for cls in (R.BadSignatureError, R.MissingSignatureError, R.MissingCtFileError, R.BadCtFileError,
                R.SigningKeyError, R.PayloadTooLargeError, R.BadStegoFileError, R.BadCarrierError):
        assert R.exit_code_for(cls("x")) in (3, 4, 5, 6, 7)
    assert R.exit_code_for(R.FacadeError("x")) == 2


@needs_dsa
def test_real_signature_bound_to_this_stego(tmp_path, monkeypatch):
    """Real modules: a damaged signature file, or the signature of ANOTHER hide, must be refused with no output.
    (Small audio noise is NOT detected: QIM tolerates it, and the signature covers the embedded bytes - see limitations.)"""
    t = np.arange(44100 * 8)
    wavfile.write(str(tmp_path / "c.wav"), 44100, (6000 * np.sin(t / 7.0)).astype(np.int16))
    (tmp_path / "m.txt").write_bytes(SECRET)
    ek, dk = R.keygen(768, tmp_path, PW)
    vk, sk = R.sign_keygen(tmp_path, SPW)
    kw = dict(sign_key=sk, sign_passphrase=SPW)
    r1 = R.hide(tmp_path / "c.wav", tmp_path / "m.txt", ek, 768, "pqc", out=tmp_path / "s1.wav", **kw)
    r2 = R.hide(tmp_path / "c.wav", tmp_path / "m.txt", ek, 768, "pqc", out=tmp_path / "s2.wav", **kw)
    bad = tmp_path / "bad.sig"
    raw = r1.sig_file.read_bytes()
    bad.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    for sig in (bad, r2.sig_file):
        with pytest.raises(R.BadSignatureError):
            R.extract(r1.stego, dk, PW, verify_key=vk, sig_file=sig, out=tmp_path / "o.txt")
        assert not (tmp_path / "o.txt").exists()
    assert R.extract(r1.stego, dk, PW, verify_key=vk, sig_file=r1.sig_file, out=tmp_path / "o.txt").signature == "valid"


@needs_dsa
def test_sign_key_file_hygiene(tmp_path):
    import sign_keys_v2 as SK
    vk, sk = SK.generate(tmp_path, SPW)
    raw = sk.read_bytes()
    assert SK.read_sk(sk, SPW)[0] not in raw            # secret key not stored in the clear
    with pytest.raises(SK.SignKeyError):
        SK.read_sk(sk, "wrong-pass-12")
    sk.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    with pytest.raises(SK.SignKeyError):
        SK.read_sk(sk, SPW)
    with pytest.raises(SK.SignKeyError):
        SK.read_vk(sk)
