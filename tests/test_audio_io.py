import os
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import numpy as np
import pytest

from audio_layer.audio_io import WavFormatError, load_wav, write_wav_atomic

SIG = (3000 * np.sin(np.arange(5000) / 9)).astype("<i2")


def make_wav(data, ch=1, bits=16, rate=44100, tag=1, extra=b""):
    fmt = struct.pack("<HHIIHH", tag, ch, rate, rate * ch * bits // 8, ch * bits // 8, bits)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt + extra + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


GOOD = make_wav(SIG.tobytes())


def put(tmp_path, raw, name="a.wav"):
    p = tmp_path / name
    p.write_bytes(raw)
    return p


def test_T25_good_file_loads(tmp_path):
    s, rate = load_wav(put(tmp_path, GOOD))
    assert rate == 44100 and s.dtype == np.int16 and (s == SIG).all()


def test_T25_extra_chunk_with_padding_is_skipped(tmp_path):
    extra = b"LIST" + struct.pack("<I", 3) + b"abc" + b"\x00"
    s, _ = load_wav(put(tmp_path, make_wav(SIG.tobytes(), extra=extra)))
    assert (s == SIG).all()


def test_T25_huge_data_chunk_size_rejected(tmp_path):
    bad = bytearray(GOOD)
    bad[40:44] = b"\xff\xff\xff\xff"
    with pytest.raises(WavFormatError, match="chunk size"):
        load_wav(put(tmp_path, bytes(bad)))


def test_T25_huge_riff_size_rejected(tmp_path):
    bad = bytearray(GOOD)
    bad[4:8] = b"\xff\xff\xff\xff"
    with pytest.raises(WavFormatError):
        load_wav(put(tmp_path, bytes(bad)))


def test_T25_cut_file_rejected(tmp_path):
    with pytest.raises(WavFormatError):
        load_wav(put(tmp_path, GOOD[: len(GOOD) // 2]))


def test_T25_random_bytes_rejected(tmp_path):
    for i in range(20):
        with pytest.raises(WavFormatError):
            load_wav(put(tmp_path, os.urandom(3000), "r%d.wav" % i))


def test_T25_tiny_empty_and_missing_rejected(tmp_path):
    with pytest.raises(WavFormatError):
        load_wav(put(tmp_path, b"RIFF"))
    with pytest.raises(WavFormatError):
        load_wav(put(tmp_path, b""))
    with pytest.raises(WavFormatError):
        load_wav(tmp_path / "missing.wav")
    with pytest.raises(WavFormatError):
        load_wav(tmp_path)


def test_T25_file_size_cap(tmp_path):
    with pytest.raises(WavFormatError, match="too large"):
        load_wav(put(tmp_path, GOOD), max_bytes=100)


def test_T25_wrong_formats_rejected_with_hint(tmp_path):
    with pytest.raises(WavFormatError, match="mono"):
        load_wav(put(tmp_path, make_wav(SIG.tobytes() * 2, ch=2)))
    with pytest.raises(WavFormatError, match="16-bit"):
        load_wav(put(tmp_path, make_wav(bytes(5000), bits=8)))
    with pytest.raises(WavFormatError, match="44100"):
        load_wav(put(tmp_path, make_wav(SIG.tobytes(), rate=48000)))
    with pytest.raises(WavFormatError, match="float"):
        load_wav(put(tmp_path, make_wav(np.zeros(2000, "<f4").tobytes(), bits=32, tag=3)))


def test_T25_too_short_and_no_data_rejected(tmp_path):
    with pytest.raises(WavFormatError, match="short"):
        load_wav(put(tmp_path, make_wav(SIG[:100].tobytes())))
    with pytest.raises(WavFormatError):
        load_wav(put(tmp_path, make_wav(b"")))


def test_T25_atomic_write_roundtrip_and_no_tmp(tmp_path):
    out = tmp_path / "o.wav"
    write_wav_atomic(out, SIG)
    assert (load_wav(out)[0] == SIG).all()
    assert not list(tmp_path.glob("*.tmp"))
