import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import numpy as np
import pytest

pytest.importorskip("reedsolo")
from audio_layer import audio_core as A
from audio_layer import audio_v3 as V

RNG = np.random.default_rng(5)
SK = bytes(range(32))
KP = bytes(range(16, 32))
HDR = os.urandom(1088)
BODY = os.urandom(2000)
N = 44100 * 30
T = np.arange(N)
COVER = np.clip(4000 * np.sin(T / 17.0) + 2500 * np.sin(T / 3.1) + RNG.normal(0, 300, N), -20000, 20000).astype(np.int16)
STEGO = V.embed_all_v3(COVER, HDR, BODY, KP, SK)


def read(stego, sk=SK, ecc=True):
    return (V.extract_header_v3(stego, sk, len(HDR), ecc=ecc),
            V.extract_body_v3(stego, KP, sk, len(HDR), len(BODY), ecc=ecc))


def test_roundtrip_with_ecc():
    assert read(STEGO) == (HDR, BODY)


def test_roundtrip_without_ecc():
    s = V.embed_all_v3(COVER, HDR, BODY, KP, SK, ecc=False)
    assert read(s, ecc=False) == (HDR, BODY)


def test_T26_wrong_stego_key_does_not_find_header():
    with pytest.raises(V.SyncError):
        V.extract_header_v3(STEGO, bytes(32), len(HDR))
    with pytest.raises(V.SyncError):
        V.extract_header_v3(STEGO, b"\xff" * 32, len(HDR))


def test_T26_no_hidden_data_in_cover():
    with pytest.raises(V.SyncError):
        V.extract_header_v3(COVER, SK, len(HDR))


def test_header_positions_depend_on_the_stego_key_not_on_a_public_key():
    F = len(COVER) // A.FRAME - 2
    from audio_layer import audio_v2 as V2
    p1 = V2.header_positions(F, V.header_seed_from_key(SK), 10)
    p2 = V2.header_positions(F, V.header_seed_from_key(b"\x01" * 32), 10)
    assert not (p1 == p2).all()
    assert not (p1 == np.arange(80)).all()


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
    cap = A.capacity(COVER)
    limit = int(cap * V.MAX_EMBED_FRACTION)
    over = os.urandom(limit)             # limit + RS parity + header is above the limit
    with pytest.raises(V.LowPayloadPolicyError):
        V.embed_all_v3(COVER, HDR, over, KP, SK)


def test_policy_message_names_numbers():
    with pytest.raises(V.LowPayloadPolicyError, match="10%"):
        V.embed_all_v3(COVER, HDR, os.urandom(20000), KP, SK)


def test_float_and_stereo_rejected():
    with pytest.raises(V.InputValidationError):
        V.embed_all_v3(COVER.astype(np.float32), HDR, BODY, KP, SK)
    with pytest.raises(V.InputValidationError):
        V.embed_all_v3(np.stack([COVER, COVER], axis=1), HDR, BODY, KP, SK)


def test_bad_stego_key_length_rejected():
    with pytest.raises(V.StegoKeyError):
        V.embed_all_v3(COVER, HDR, BODY, KP, b"short")


def test_input_clip_is_not_modified():
    before = COVER.copy()
    V.embed_all_v3(COVER, HDR, BODY, KP, SK)
    assert (COVER == before).all()
