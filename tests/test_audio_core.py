import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code" / "audio_layer"))
import audio_core as a

K1 = bytes(range(16))
K2 = bytes(range(1, 17))


def synth(seconds=20, fs=44100, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * fs)) / fs
    x = 0.3 * np.sin(2 * np.pi * 220 * t) + 0.2 * np.sin(2 * np.pi * 880 * t)
    x = x + 0.05 * rng.standard_normal(t.size)
    return np.clip(x * 0.6 * 32767, -32768, 32767).astype(np.int16)


@pytest.fixture(scope="module")
def clip():
    return synth()


# ---------------- T7: permutation ----------------
def test_t7_permutation_valid():
    p = a.perm_from_key(K1, 5000)
    assert np.array_equal(np.sort(p), np.arange(5000))


def test_t7_permutation_deterministic():
    assert np.array_equal(a.perm_from_key(K1, 5000), a.perm_from_key(K1, 5000))


def test_t7_permutation_key_dependent():
    assert not np.array_equal(a.perm_from_key(K1, 5000), a.perm_from_key(K2, 5000))


def test_t7_bad_key_length():
    with pytest.raises(ValueError):
        a.perm_from_key(b"short", 10)


def test_t7_matches_benchmark_if_importable():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
    try:
        import pqc_stego_benchmark as b
    except Exception as e:
        pytest.skip(f"benchmark not importable: {e}")
    assert np.array_equal(a.perm_from_key(K1, 5000), b.perm_from_key(K1, 5000))


# ---------------- T8: QIM round trip ----------------
def test_capacity_20s(clip):
    assert a.capacity(clip) == 51660


@pytest.mark.parametrize("n", [0, 1, 1024, 4096, 16384])
def test_t8_body_round_trip(clip, n):
    body = np.random.default_rng(n).bytes(n)
    stego = a.embed_body(clip, body, K1, a.DELTA, 0)
    assert stego.dtype == np.int16
    assert a.extract_body(stego, K1, a.DELTA, 0, n) == body


def test_t8_header_then_body(clip):
    header = np.random.default_rng(7).bytes(1120)
    body = np.random.default_rng(8).bytes(4096)
    s = a.embed_header(clip, header, a.DELTA)
    s = a.embed_body(s, body, K1, a.DELTA, len(header))
    assert a.extract_header(s, len(header)) == header
    assert a.extract_header(s, 8) == header[:8]          # fixed-prefix read
    assert a.extract_body(s, K1, a.DELTA, len(header), len(body)) == body


def test_t8_wrong_key_fails(clip):
    body = np.random.default_rng(3).bytes(2048)
    s = a.embed_body(clip, body, K1, a.DELTA, 0)
    assert a.extract_body(s, K2, a.DELTA, 0, len(body)) != body


def test_t8_too_large_no_partial_output(clip):
    header = bytes(1120)
    too_big = bytes(a.capacity(clip))                    # leaves no room for the header
    before = clip.copy()
    with pytest.raises(a.PayloadTooLargeError):
        a.embed_body(clip, too_big, K1, a.DELTA, len(header))
    assert np.array_equal(clip, before)                  # input untouched


def test_t8_embedding_is_small(clip):
    body = np.random.default_rng(5).bytes(8192)
    s = a.embed_body(clip, body, K1, a.DELTA, 0)
    mse = np.mean((clip.astype(float) - s.astype(float)) ** 2)
    psnr = 10 * np.log10(32767.0 ** 2 / mse)
    print("PSNR dB:", round(psnr, 2))
    assert psnr > 60
