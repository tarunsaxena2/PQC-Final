import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import os
import numpy as np
import pytest

from audio_ecc import EccError, SyncError
from audio_v2_ref import (AudioFormatError, CapacityError, HeaderError,
                          capacity_bytes, embed, extract)

SS = b"S" * 32
RNG = np.random.default_rng(3)


def carrier(seconds=5, sr=44100):
    n = sr * seconds
    t = np.arange(n) / sr
    sig = 4000 * np.sin(2 * np.pi * 220 * t) + 2500 * np.sin(2 * np.pi * 1320 * t)
    sig += RNG.normal(0, 300, n)
    return np.clip(sig, -20000, 20000).astype(np.int16)


COVER = carrier()
PAYLOAD = os.urandom(1000)


def test_roundtrip_all_modes():
    for mode in ("pqc", "hybrid-x25519", "hybrid-qkdsim"):
        stego = embed(COVER, PAYLOAD, SS, mode)
        got_mode, got = extract(stego, SS)
        assert got == PAYLOAD and got_mode == mode


def test_max_capacity_roundtrip():
    cap = capacity_bytes(len(COVER))
    data = os.urandom(cap)
    assert extract(embed(COVER, data, SS), SS)[1] == data


def test_oversize_rejected_no_output():
    cap = capacity_bytes(len(COVER))
    with pytest.raises(CapacityError):
        embed(COVER, os.urandom(cap + 1), SS)


def test_survives_noise_via_ecc():
    stego = embed(COVER, PAYLOAD[:300], SS)
    noisy = np.clip(np.rint(stego + RNG.normal(0, 3, len(stego))), -32768, 32767).astype(np.int16)
    assert extract(noisy, SS)[1] == PAYLOAD[:300]


def test_survives_start_trim():
    stego = embed(COVER, PAYLOAD, SS)
    for t in (1, 100, 511):
        assert extract(stego[t:], SS)[1] == PAYLOAD


def test_wrong_key_fails_cleanly():
    stego = embed(COVER, PAYLOAD, SS)
    with pytest.raises((SyncError, HeaderError, EccError)):
        extract(stego, b"X" * 32)


def test_end_trim_fails_cleanly():
    stego = embed(COVER, PAYLOAD, SS)
    with pytest.raises((SyncError, HeaderError, EccError)):
        extract(stego[:-3 * 512], SS)


def test_no_hidden_data_fails_cleanly():
    with pytest.raises((SyncError, HeaderError, EccError)):
        extract(COVER, SS)


def test_float_and_stereo_rejected():
    with pytest.raises(AudioFormatError):
        embed(COVER.astype(np.float32), PAYLOAD, SS)
    with pytest.raises(AudioFormatError):
        embed(np.stack([COVER, COVER], axis=1), PAYLOAD, SS)


def test_loud_clip_rejected():
    loud = COVER.copy()
    loud[1000] = 32700
    with pytest.raises(AudioFormatError):
        embed(loud, PAYLOAD, SS)
