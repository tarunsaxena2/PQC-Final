"""The real command-line tool, run as a subprocess exactly as a user would."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("container_header")
from scipy.io import wavfile  # noqa: E402

CLI = Path(__file__).resolve().parents[1] / "code" / "tool_cli_real.py"
PW = "cli-test-passphrase"


def run(*args, pw=PW, **kw):
    env = dict(os.environ)
    env.pop("PQC_STEGO_PASSPHRASE", None)
    if pw:
        env["PQC_STEGO_PASSPHRASE"] = pw
    return subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True, env=env,
                          input=kw.get("input", ""), timeout=300)


@pytest.fixture(scope="module")
def carrier(tmp_path_factory):
    p = tmp_path_factory.mktemp("c") / "carrier.wav"
    wavfile.write(str(p), 44100, np.random.default_rng(3).normal(0, 1500, 8 * 44100).astype(np.int16))
    return p


def test_backends_and_capacity(carrier):
    r = run("backends")
    assert r.returncode == 0 and "pure-python" in r.stdout
    r = run("capacity", "--carrier", carrier)
    assert r.returncode == 0 and "Total capacity: 20640 bytes" in r.stdout


@pytest.mark.parametrize("extra", [[], ["--gcm"]])
def test_keygen_hide_extract_roundtrip(tmp_path, carrier, extra):
    (tmp_path / "msg.txt").write_bytes(os.urandom(900))
    assert run("keygen", "--level", 768, "--out", tmp_path / "k", "--backend", "pure-python").returncode == 0
    ek, dk = tmp_path / "k" / "receiver_768.ek", tmp_path / "k" / "receiver_768.dk.enc"
    r = run("hide", "--carrier", carrier, "--file", tmp_path / "msg.txt", "--ek", ek, "--mode", "pqc", "--out",
            tmp_path / "s.wav", "--backend", "pure-python", *extra)
    assert r.returncode == 0, r.stderr
    r = run("extract", "--stego", tmp_path / "s.wav", "--dk", dk, "--out", tmp_path / "o.txt", "--backend", "pure-python")
    assert r.returncode == 0 and (tmp_path / "o.txt").read_bytes() == (tmp_path / "msg.txt").read_bytes()


def test_hybrid_and_qkd_modes(tmp_path, carrier):
    (tmp_path / "msg.txt").write_bytes(b"hello " * 100)
    assert run("qkd-keyfile", "--out", tmp_path / "q.key").returncode == 0
    for mode, hy in (("hybrid-qkdsim", False), ("hybrid-x25519", True)):
        kdir = tmp_path / mode
        assert run("keygen", "--level", 768, "--out", kdir, "--backend", "pure-python", *(["--hybrid"] if hy else [])).returncode == 0
        ek = next(kdir.glob("*.ek"))
        dk = next(kdir.glob("*.dk.enc"))
        q = ["--qkd-key-file", tmp_path / "q.key"] if mode == "hybrid-qkdsim" else []
        r = run("hide", "--carrier", carrier, "--file", tmp_path / "msg.txt", "--ek", ek, "--mode", mode, "--out",
                tmp_path / f"{mode}.wav", "--backend", "pure-python", *q)
        assert r.returncode == 0, r.stderr
        r = run("extract", "--stego", tmp_path / f"{mode}.wav", "--dk", dk, "--out", tmp_path / f"{mode}.txt", "--backend", "pure-python", *q)
        assert r.returncode == 0 and (tmp_path / f"{mode}.txt").read_bytes() == (tmp_path / "msg.txt").read_bytes()
        if mode == "hybrid-qkdsim":                                          # T11: missing key file fails cleanly
            r = run("extract", "--stego", tmp_path / f"{mode}.wav", "--dk", dk, "--out", tmp_path / "no.txt", "--backend", "pure-python")
            assert r.returncode == 2 and "QKD key file" in r.stderr and not (tmp_path / "no.txt").exists()


def test_errors_exit_2_without_output_or_traceback(tmp_path, carrier):
    (tmp_path / "msg.txt").write_bytes(b"x" * 100)
    run("keygen", "--out", tmp_path / "k", "--backend", "pure-python")
    ek, dk = tmp_path / "k" / "receiver_768.ek", tmp_path / "k" / "receiver_768.dk.enc"
    run("hide", "--carrier", carrier, "--file", tmp_path / "msg.txt", "--ek", ek, "--out", tmp_path / "s.wav", "--backend", "pure-python")
    r = run("extract", "--stego", tmp_path / "s.wav", "--dk", dk, "--out", tmp_path / "o.txt", pw="wrong-passphrase-1")
    assert r.returncode == 2 and "Wrong passphrase" in r.stderr and "Traceback" not in r.stderr and not (tmp_path / "o.txt").exists()
    r = run("keygen", "--out", tmp_path / "k2", pw="short")
    assert r.returncode == 2 and "at least 12" in r.stderr
    r = run("hide", "--carrier", tmp_path / "missing.wav", "--file", tmp_path / "msg.txt", "--ek", ek)
    assert r.returncode == 2 and "carrier not found" in r.stderr


def test_selftest_exits_zero():
    r = run("selftest")
    assert r.returncode == 0 and "0 failed" in r.stdout
