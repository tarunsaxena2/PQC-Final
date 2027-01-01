import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import numpy as np
import pytest

from audio_layer import audio_v3 as V # type: ignore
from audio_layer.audio_io import WavFormatError, load_wav, write_wav_atomic # type: ignore

rng = np.random.default_rng(33)
SK = bytes(range(32))
KP = bytes(range(16, 32))
HDR = rng.bytes(1088)
BODY = rng.bytes(2000)
COVER = np.clip(rng.normal(0, 3000, 44100 * 30), -20000, 20000).astype(np.int16)


@pytest.fixture(scope="module")
def stego(tmp_path_factory):
    path = tmp_path_factory.mktemp("d3") / "stego.wav"
    write_wav_atomic(path, V.embed_all_v3(COVER, HDR, BODY, KP, SK))
    return load_wav(path)[0]


def test_T25_mutated_files_never_crash(tmp_path):
    good = tmp_path / "good.wav"
    write_wav_atomic(good, COVER[:5000])
    raw = good.read_bytes()
    bad = tmp_path / "bad.wav"
    for i in range(2000):
        b = bytearray(raw)
        for _ in range(int(rng.integers(1, 6))):
            b[int(rng.integers(0, 44))] = int(rng.integers(0, 256))
        if i % 4 == 0:
            b = b[: int(rng.integers(0, len(b)))]
        bad.write_bytes(bytes(b))
        try:
            load_wav(bad)          # loading is fine if the header is still valid
        except WavFormatError:
            pass                   # any other exception fails the test


def test_T26_round_trip_through_a_real_file(stego):
    assert V.extract_header_v3(stego, SK, len(HDR)) == HDR
    assert V.extract_body_v3(stego, KP, SK, len(HDR), len(BODY)) == BODY


@pytest.mark.parametrize("bit", [0, 7, 128, 255])
def test_T26_one_bit_wrong_in_stego_key(stego, bit):
    k = bytearray(SK)
    k[bit // 8] ^= 1 << (bit % 8)
    with pytest.raises(V.SyncError):
        V.extract_header_v3(stego, bytes(k), len(HDR))


def test_T26_wrong_permutation_key_gives_no_body(stego):
    with pytest.raises(V.EccError):
        V.extract_body_v3(stego, bytes(16), SK, len(HDR), len(BODY))
