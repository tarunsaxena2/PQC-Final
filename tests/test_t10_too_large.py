import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code" / "audio_layer"))
import audio_core as a

K = bytes(range(16))


def synth(seconds=20, fs=44100, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * fs)) / fs
    x = 0.3 * np.sin(2 * np.pi * 220 * t) + 0.2 * np.sin(2 * np.pi * 880 * t)
    x = x + 0.05 * rng.standard_normal(t.size)
    return np.clip(x * 0.6 * 32767, -32768, 32767).astype(np.int16)


@pytest.fixture(scope="module")
def clip():
    return synth()


def test_check_fits_reports_spare(clip):
    assert a.check_fits(clip, 1120, 1000) == a.capacity(clip) - 1120 - 1000


def test_t10_one_byte_over_raises(clip):
    free = a.free_body_bytes(clip, 1120)
    with pytest.raises(a.PayloadTooLargeError) as e:
        a.check_fits(clip, 1120, free + 1)
    assert "payload too large" in str(e.value)
    assert str(a.capacity(clip)) in str(e.value)        # message states the clip capacity


def test_t10_exact_fit_works(clip):
    free = a.free_body_bytes(clip, 1120)
    header = np.random.default_rng(1).bytes(1120)
    body = np.random.default_rng(2).bytes(free)
    s = a.embed_all(clip, header, body, K)
    assert a.extract_header(s, 1120) == header
    assert a.extract_body(s, K, a.DELTA, 1120, free) == body


def test_t10_no_partial_output_array(clip):
    before = clip.copy()
    with pytest.raises(a.PayloadTooLargeError):
        a.embed_all(clip, bytes(1120), bytes(a.capacity(clip)), K)
    assert np.array_equal(clip, before)


def test_t10_no_file_written(clip, tmp_path):
    out = tmp_path / "stego.wav"
    with pytest.raises(a.PayloadTooLargeError):
        a.embed_all(clip, bytes(1120), bytes(a.capacity(clip)), K, out_path=out)
    assert not out.exists()
    assert not list(tmp_path.iterdir())                 # no .tmp left either


def test_t10_file_written_on_success(clip, tmp_path):
    out = tmp_path / "stego.wav"
    a.embed_all(clip, bytes(1120), b"hello", K, out_path=out)
    assert out.exists() and not list(tmp_path.glob("*.tmp"))


def test_t10_header_bigger_than_clip():
    tiny = synth(seconds=0.1)
    with pytest.raises(a.PayloadTooLargeError):
        a.check_fits(tiny, 1120, 0)


def test_max_file_bytes_cbc_matches_definition():
    def need(n):                                         # body bytes for an n-byte file
        return 16 + (n // 16 + 1) * 16 + 32
    for cap in range(0, 400):
        n = a.max_file_bytes(cap, "cbc")
        if n >= 0:
            assert need(n) <= cap and need(n + 1) > cap
        else:
            assert need(0) > cap


def test_max_file_bytes_gcm():
    assert a.max_file_bytes(28, "gcm") == 0
    assert a.max_file_bytes(27, "gcm") == -1
    assert a.max_file_bytes(100, "gcm") == 72
