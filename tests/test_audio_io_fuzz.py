import os
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import numpy as np

from audio_layer.audio_io import WavFormatError, load_wav # type: ignore

SIG = (3000 * np.sin(np.arange(6000) / 9)).astype("<i2")


def make_wav(data):
    fmt = struct.pack("<HHIIHH", 1, 1, 44100, 88200, 2, 16)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


GOOD = make_wav(SIG.tobytes())


def attempt(tmp_path, raw):
    p = tmp_path / "f.wav"
    p.write_bytes(raw)
    t = time.perf_counter()
    try:
        s, rate = load_wav(p)
        assert s.ndim == 1 and s.dtype == np.int16 and rate == 44100 and len(s) <= 120 * 44100
    except WavFormatError:
        pass
    assert time.perf_counter() - t < 2.0, "loader too slow (possible hang)"


def test_T25_mutated_files_never_crash_or_hang(tmp_path):
    rng = np.random.default_rng(25)
    for _ in range(1500):
        b = bytearray(GOOD)
        for _ in range(int(rng.integers(1, 8))):
            b[int(rng.integers(0, len(b)))] = int(rng.integers(0, 256))
        attempt(tmp_path, bytes(b))


def test_T25_truncations_at_every_header_byte(tmp_path):
    for n in range(0, 80):
        attempt(tmp_path, GOOD[:n])


def test_T25_header_fields_set_to_extremes(tmp_path):
    for off in (4, 16, 20, 22, 24, 34, 40):
        for v in (b"\x00\x00\x00\x00", b"\xff\xff\xff\xff", b"\x00\x00\x00\x80"):
            b = bytearray(GOOD)
            b[off:off + 4] = v
            attempt(tmp_path, bytes(b))


def test_T25_many_small_chunks_stop_at_limit(tmp_path):
    chunks = b"".join(b"JUNK" + struct.pack("<I", 0) for _ in range(500))
    fmt = struct.pack("<HHIIHH", 1, 1, 44100, 88200, 2, 16)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt + chunks + b"data" + struct.pack("<I", 2000) + bytes(2000)
    attempt(tmp_path, b"RIFF" + struct.pack("<I", len(body)) + body)


def test_T25_random_garbage_of_many_sizes(tmp_path):
    for n in (1, 11, 12, 43, 44, 45, 1000, 100000):
        attempt(tmp_path, os.urandom(n))
