import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import hashlib
import os

import numpy as np
import pytest

pytest.importorskip("reedsolo")
from audio_layer import audio_core as A # type: ignore
from audio_layer import audio_v3 as V # type: ignore


def seed_of(sk, ek):
    return hashlib.sha256(b"test-seed" + sk + ek).digest()[:16]


SK, EK = bytes(range(32)), bytes(range(1, 33)) * 37
SEED, KP = seed_of(SK, EK), bytes(range(16))
HDR, BODY = os.urandom(1088), os.urandom(2500)
r = np.random.default_rng(9)
N = 44100 * 40
t = np.arange(N)
COVER = np.clip(4000 * np.sin(t / 17.0) + 2500 * np.sin(t / 3.1) + r.normal(0, 300, N), -20000, 20000).astype(np.int16)
STEGO = V.embed_all_v3(COVER, HDR, BODY, KP, SEED)


def ok(stego, seed=SEED):
    try:
        return (V.extract_header_v3(stego, seed, len(HDR)) == HDR
                and V.extract_body_v3(stego, KP, seed, len(HDR), len(BODY)) == BODY)
    except (V.SyncError, V.EccError):
        return False


def test_T26_each_wrong_input_alone_fails():
    assert ok(STEGO)
    assert not ok(STEGO, seed_of(b"\x07" * 32, EK))      # right ek, wrong stego key
    assert not ok(STEGO, seed_of(SK, b"\x07" * 1184))    # right stego key, wrong ek


def test_T26_header_not_at_fixed_start_positions():
    from audio_layer import audio_v2 as V2 # type: ignore
    F = len(COVER) // A.FRAME - 2
    pos = V2.header_positions(F, SEED, 1088)
    assert not (pos[:64] == np.arange(64)).all()


def test_T26_wrong_body_key_gives_wrong_or_failed_body():
    try:
        got = V.extract_body_v3(STEGO, bytes(16), SEED, len(HDR), len(BODY))
    except (V.SyncError, V.EccError):
        return
    assert got != BODY


def test_T27_record_what_recovers(tmp_path):
    rows = []
    for t0 in (0, 1, 100, 511, 1023, 1024, 2048):
        rows.append(("start trim %d samples" % t0, ok(STEGO[t0:])))
    for sigma in (0.3, 0.5, 0.8, 1.0, 1.5, 3.0):
        n = np.clip(np.rint(STEGO + np.random.default_rng(3).normal(0, sigma, len(STEGO))), -32768, 32767).astype(np.int16)
        rows.append(("gaussian noise sigma=%.1f" % sigma, ok(n)))
    for k in (1, 3):
        rows.append(("end trim %d frames" % k, ok(STEGO[:-k * A.FRAME])))
    rows.append(("amplitude x0.9", ok(np.rint(STEGO * 0.9).astype(np.int16))))
    rows.append(("one inserted sample at start", ok(np.concatenate([[0], STEGO]).astype(np.int16))))
    out = Path(__file__).resolve().parent.parent / "docs" / "v9" / "t27_recovery_table.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# T27 recovery table (audio_v3, ECC on, 40 s synthetic clip)\n\n| Attack | Recovered |\n|---|---|\n"
                   + "\n".join("| %s | %s |" % (a, "yes" if b else "no") for a, b in rows) + "\n", encoding="utf-8")
    assert dict(rows)["start trim 0 samples"] and dict(rows)["start trim 511 samples"]
    assert not dict(rows)["end trim 3 frames"]
