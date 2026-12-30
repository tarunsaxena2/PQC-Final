"""F-11 / F-07: v3 round trip on the project's real clips. Synthetic noise alone missed a one-sample sync error."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from audio_layer import audio_v3 as V3  # noqa: E402
from audio_layer.audio_io import load_wav  # noqa: E402

CLIPS = sorted((ROOT / "audio" / "carriers").glob("*.wav"))
KEY, K_PERM = bytes(range(32)), bytes(16)


@pytest.mark.parametrize("path", CLIPS, ids=lambda p: p.stem)
def test_round_trip_on_real_audio_with_trim_and_light_noise(path):
    clip, _ = load_wav(path)
    clip = np.concatenate([clip] * 3)                    # 60 s from a 20 s clip, so the 10% limit is met
    header, body = os.urandom(1100), os.urandom(1000)
    stego = V3.embed_all_v3(clip, header, body, K_PERM, KEY)
    noise = np.random.default_rng(1).integers(-1, 2, stego.size)
    noisy = np.clip(stego.astype(np.int32) + noise, -32768, 32767).astype(np.int16)
    for name, data in (("clean", stego), ("noisy", noisy)):
        for trim in (0, 37, 500):
            got = data[trim:]
            assert V3.extract_header_v3(got, KEY, len(header)) == header, (name, trim)
            assert V3.extract_body_v3(got, K_PERM, KEY, len(header), len(body)) == body, (name, trim)
