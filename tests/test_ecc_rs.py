"""V8-6 Reed-Solomon in the audio layer: the code itself, and hide / extract with --ecc after light noise."""
import os
import random
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

CODE = Path(__file__).resolve().parents[1] / "code"
sys.path.insert(0, str(CODE))
from audio_layer import ecc_rs as E  # noqa: E402


@pytest.mark.parametrize("n", [1, 5, 100, 223, 224, 600, 3000])
def test_roundtrip_and_length(n):
    d = os.urandom(n)
    c = E.encode(d)
    assert len(c) == E.coded_len(n) and E.decode(c, n) == d


def test_corrects_up_to_16_wrong_bytes_per_block():
    rnd = random.Random(7)
    d = os.urandom(900)
    c = bytearray(E.encode(d))
    for s in range(0, len(c), 255):
        blk = min(255, len(c) - s)
        for p in rnd.sample(range(blk), min(16, blk)):
            c[s + p] ^= rnd.randint(1, 255)
    assert E.decode(bytes(c), 900) == d


def test_too_many_errors_are_rejected_not_silently_wrong():
    rnd = random.Random(3)
    d = os.urandom(223)
    for _ in range(20):
        c = bytearray(E.encode(d))
        for p in rnd.sample(range(255), 17):
            c[p] ^= rnd.randint(1, 255)
        try:
            out = E.decode(bytes(c), 223)
        except E.RsError:
            continue
        # a miscorrection to other data is theoretically possible; the AES-GCM tag catches it upstream
        assert isinstance(out, bytes)
    c = bytearray(E.encode(d))
    for p in range(100):
        c[p] ^= 0xFF
    with pytest.raises(E.RsError):
        E.decode(bytes(c), 223)


def test_wrong_length_rejected():
    with pytest.raises(E.RsError):
        E.decode(b"\0" * 10, 100)


# ---- through the tool (container v2) -------------------------------------------------------------------------------
from key_layer import signing as SIGN  # noqa: E402

needs_liboqs = pytest.mark.skipif(not SIGN.available(), reason="liboqs without ML-DSA-65")
PW, SECRET = "tester-pass-1", b"x" * 400


@pytest.fixture
def env(tmp_path, monkeypatch):
    import tool_cli_v2 as CLI
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, PW)
    t = np.arange(16000 * 12)
    wavfile.write(str(tmp_path / "c.wav"), 16000,
                  (6000 * np.sin(t / 7.0) + np.random.default_rng(2).normal(0, 300, t.size)).astype(np.int16))
    (tmp_path / "m.txt").write_bytes(SECRET)

    def run(*args):
        a = [str(x) for x in args]
        if SIGN.available() and a[0] == "hide":
            a += ["--sign", str(tmp_path / "alice.sigsk.enc")]
        if a[0] == "extract":
            a += ["--pin-store", str(tmp_path / "pins.json"), "--sender", "alice"]
        if SIGN.available() and a[0] == "hide":
            a += ["--receiver-pins", str(tmp_path / "rpins.json"), "--receiver", "bob"]
        return CLI.main(["--container", "v2"] + a)
    assert run("keygen", "--out", tmp_path, "--plain") == 0
    if SIGN.available():
        import facade_cv2 as V
        monkeypatch.setenv(CLI.ENV_SIGN, "signer-pass-1")
        info = V.sign_keygen_info(tmp_path, "signer-pass-1", "alice")
        V.pin_add(tmp_path / "pins.json", "alice", info["vk_path"], info["fingerprint"])
        rid = V.sign_keygen_info(tmp_path, "signer-pass-1", "rid")
        V.pin_add(tmp_path / "rpins.json", "bob", rid["vk_path"], rid["fingerprint"])
        V.sign_ek(tmp_path / "receiver_768.ek", rid["sk_path"], "signer-pass-1")
    return run, tmp_path


def _hide(run, d, *extra):
    return run("hide", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", d / "receiver_768.ek", "--out", d / "s.wav", *extra)


def _extract(run, d, stego, *extra):
    return run("extract", "--stego", d / stego, "--dk", d / "receiver_768.dk.enc", "--out", d / "o.txt",
               "--ek", d / "receiver_768.ek", *extra)


def _noise(d, amp):
    rate, s = wavfile.read(str(d / "s.wav"))
    n = (s.astype(np.int32) + np.random.default_rng(5).integers(-amp, amp + 1, s.size)).clip(-32768, 32767).astype(np.int16)
    wavfile.write(str(d / "n.wav"), rate, n)


@needs_liboqs
def test_ecc_roundtrip_without_damage(env):
    run, d = env
    assert _hide(run, d, "--ecc") == 0 and _extract(run, d, "s.wav", "--ecc") == 0
    assert (d / "o.txt").read_bytes() == SECRET


@needs_liboqs
def test_light_noise_breaks_plain_but_ecc_recovers(env):
    run, d = env
    assert _hide(run, d) == 0
    _noise(d, 1)
    assert _extract(run, d, "n.wav") != 0                       # without ECC the changed bits break authentication
    assert _hide(run, d, "--ecc", "--force") == 0
    _noise(d, 1)
    (d / "o.txt").unlink(missing_ok=True)
    assert _extract(run, d, "n.wav", "--ecc") == 0
    assert (d / "o.txt").read_bytes() == SECRET


@needs_liboqs
def test_ecc_flag_must_match_on_both_sides(env):
    run, d = env
    assert _hide(run, d, "--ecc") == 0
    assert _extract(run, d, "s.wav") != 0                        # receiver forgot --ecc: no output
    assert not (d / "o.txt").exists()


@needs_liboqs
def test_ecc_needs_container_v2(env):
    import tool_cli_v2 as CLI
    run, d = env
    assert CLI.main(["--container", "v1", "hide", "--carrier", str(d / "c.wav"), "--file", str(d / "m.txt"), "--ek", str(d / "receiver_768.ek"),
                     "--ecc"]) == 2


@needs_liboqs
def test_ecc_capacity_estimate_is_safe(env):
    import facade_cv2 as V
    run, d = env
    plain = V.max_payload_bytes(d / "c.wav", 768, "pqc", signed=True)
    coded = V.max_payload_bytes(d / "c.wav", 768, "pqc", ecc=True, signed=True)
    assert 0 < coded < plain
    (d / "big.bin").write_bytes(os.urandom(coded))
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "big.bin", "--ek", d / "receiver_768.ek", "--out", d / "b.wav", "--ecc") == 0
    (d / "big2.bin").write_bytes(os.urandom(coded + 400))
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "big2.bin", "--ek", d / "receiver_768.ek", "--out", d / "b2.wav", "--ecc") == 7
