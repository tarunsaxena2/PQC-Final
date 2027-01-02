import hashlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import numpy as np
import pytest

pytest.importorskip("reedsolo")
from audio_layer import audio_core as A # type: ignore
from audio_layer import audio_v2 as V2 # type: ignore
from audio_layer import audio_v3 as V # type: ignore


def seed_of(sk, ek):
    return hashlib.sha256(b"test-seed" + sk + ek).digest()[:16]


RNG = np.random.default_rng(5)
SK, EK = bytes(range(16)), bytes(range(100, 132)) * 37
SEED = seed_of(SK, EK)
KP = bytes(range(16, 32))
HDR, BODY = os.urandom(1088), os.urandom(2000)
N = 44100 * 30
T = np.arange(N)
COVER = np.clip(4000 * np.sin(T / 17.0) + 2500 * np.sin(T / 3.1) + RNG.normal(0, 300, N), -20000, 20000).astype(np.int16)
STEGO = V.embed_all_v3(COVER, HDR, BODY, KP, SEED)


def read(stego, seed=SEED, ecc=True):
    return (V.extract_header_v3(stego, seed, len(HDR), ecc=ecc),
            V.extract_body_v3(stego, KP, seed, len(HDR), len(BODY), ecc=ecc))


def test_roundtrip_with_ecc():
    assert read(STEGO) == (HDR, BODY)


def test_roundtrip_without_ecc():
    s = V.embed_all_v3(COVER, HDR, BODY, KP, SEED, ecc=False)
    assert read(s, ecc=False) == (HDR, BODY)


def test_T26_wrong_stego_key_does_not_find_header_even_with_the_right_ek():
    with pytest.raises(V.SyncError):
        V.extract_header_v3(STEGO, seed_of(b"\x00" * 32, EK), len(HDR))


def test_T26_wrong_ek_does_not_find_header():
    with pytest.raises(V.SyncError):
        V.extract_header_v3(STEGO, seed_of(SK, b"\x01" * 1184), len(HDR))


def test_T26_no_hidden_data_in_cover():
    with pytest.raises(V.SyncError):
        V.extract_header_v3(COVER, SEED, len(HDR))


def test_positions_depend_on_the_seed_and_are_not_the_fixed_start():
    F = len(COVER) // A.FRAME - 2
    p1 = V2.header_positions(F, SEED, 10)
    p2 = V2.header_positions(F, seed_of(b"\x01" * 16, EK), 10)
    assert not (p1 == p2).all() and not (p1 == np.arange(80)).all()


@pytest.mark.parametrize("t", [1, 100, 511, 1023])
def test_T27_start_trim_recovered(t):
    assert read(STEGO[t:]) == (HDR, BODY)


def test_T27_light_noise_repaired_by_ecc():
    noisy = np.clip(np.rint(STEGO + np.random.default_rng(1).normal(0, 0.8, len(STEGO))), -32768, 32767).astype(np.int16)
    assert read(noisy) == (HDR, BODY)


def test_T27_heavy_noise_fails_cleanly():
    noisy = np.clip(np.rint(STEGO + np.random.default_rng(2).normal(0, 3, len(STEGO))), -32768, 32767).astype(np.int16)
    with pytest.raises((V.SyncError, V.EccError)):
        read(noisy)


def test_T27_end_trim_fails_cleanly():
    with pytest.raises((V.SyncError, V.EccError)):
        read(STEGO[:-3 * A.FRAME])


def test_payload_limit_10_percent():
    with pytest.raises(V.LowPayloadPolicyError, match="10%"):
        V.embed_all_v3(COVER, HDR, os.urandom(int(A.capacity(COVER) * V.MAX_EMBED_FRACTION)), KP, SEED)


def test_float_and_stereo_rejected():
    with pytest.raises(V.InputValidationError):
        V.embed_all_v3(COVER.astype(np.float32), HDR, BODY, KP, SEED)
    with pytest.raises(V.InputValidationError):
        V.embed_all_v3(np.stack([COVER, COVER], axis=1), HDR, BODY, KP, SEED)


def test_short_seed_rejected():
    with pytest.raises(V.SeedError):
        V.embed_all_v3(COVER, HDR, BODY, KP, b"short")


def test_input_clip_not_modified():
    before = COVER.copy()
    V.embed_all_v3(COVER, HDR, BODY, KP, SEED)
    assert (COVER == before).all()


def test_with_real_position_seed_from_key_layer():
    sk = pytest.importorskip("key_layer.stego_key")
    s = sk.position_seed(bytes(range(32)), EK)
    assert len(bytes(s)) >= 16
    stego = V.embed_all_v3(COVER, HDR, BODY, KP, bytes(s)[:16])
    assert V.extract_header_v3(stego, bytes(s)[:16], len(HDR)) == HDR
