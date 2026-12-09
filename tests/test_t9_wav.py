import sys
from pathlib import Path
import numpy as np
import pytest
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

K = bytes(range(16))


def synth(seconds=20, fs=44100, seed=1, gain=0.6):
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * fs)) / fs
    x = 0.3 * np.sin(2 * np.pi * 220 * t) + 0.2 * np.sin(2 * np.pi * 880 * t)
    x = x + 0.05 * rng.standard_normal(t.size)
    return np.clip(x * gain * 32767, -32768, 32767).astype(np.int16)


def roundtrip(clip, tmp_path, dither):
    header = np.random.default_rng(1).bytes(1120)
    body = np.random.default_rng(2).bytes(4096)
    s = a.embed_header(clip, header, a.DELTA, dither=dither)
    s = a.embed_body(s, body, K, a.DELTA, len(header), dither=dither)
    p = tmp_path / "t.wav"
    wavfile.write(p, 44100, s)
    fs, back = wavfile.read(p)
    assert back.dtype == np.int16 and fs == 44100
    return (a.extract_header(back, len(header)) == header and
            a.extract_body(back, K, a.DELTA, len(header), len(body)) == body)


@pytest.mark.parametrize("dither", [True, False])
def test_t9_synthetic_wav_round_trip(tmp_path, dither):
    assert roundtrip(synth(), tmp_path, dither)


def test_t9_real_clips_wav_round_trip(tmp_path):
    wavs = sorted((ROOT / "audio" / "carriers").glob("*.wav"))
    if not wavs:
        pytest.skip("no carrier WAVs")
    for w in wavs:
        fs, clip = wavfile.read(w)
        assert roundtrip(clip, tmp_path, True), f"BER > 0 on {w.name} (dither on)"


def test_t9_clipping_guard_raises_and_leaves_input_untouched():
    loud = synth(gain=3.0)                      # hard-clipped, many samples at full scale
    before = loud.copy()
    with pytest.raises(a.ClippingError):
        a.embed_body(loud, np.random.default_rng(3).bytes(8192), K, a.DELTA, 0)
    assert np.array_equal(loud, before)


def test_t9_guard_off_does_not_raise():
    loud = synth(gain=3.0)
    out = a.embed_body(loud, np.random.default_rng(3).bytes(8192), K, a.DELTA, 0, guard=False)
    assert out.dtype == np.int16


def test_t9_quiet_clip_passes_guard():
    assert a.embed_body(synth(), b"x" * 100, K, a.DELTA, 0).dtype == np.int16
