import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import os
import struct
import wave

import numpy as np
import pytest

from audio_policy import (CoverReuseError, PolicyError, cover_fingerprint, hide_wav,
                          policy_max_bytes, read_wav_strict, write_wav_atomic,
                          embed_with_policy)
from audio_v2_ref import AudioFormatError, CapacityError, capacity_bytes, extract

SS = b"S" * 32
RNG = np.random.default_rng(11)


def make_cover(seconds=5, sr=44100, seed=0):
    r = np.random.default_rng(seed)
    n = sr * seconds
    t = np.arange(n) / sr
    sig = 4000 * np.sin(2 * np.pi * 220 * t) + r.normal(0, 300, n)
    return np.clip(sig, -20000, 20000).astype(np.int16)


COVER = make_cover()


def _wav(path, channels=1, width=2, rate=44100, frames=44100):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(b"\x00" * (frames * channels * width))
    return path


def _float_wav(path, frames=1000, rate=44100):
    data = np.zeros(frames, dtype="<f4").tobytes()
    fmt = struct.pack("<HHIIHH", 3, 1, rate, rate * 4, 4, 32)
    body = b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(data)) + data
    Path(path).write_bytes(b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body)
    return path


# ---------------- T20: oversize payload ----------------
def test_T20_policy_limit_is_below_capacity():
    assert 0 < policy_max_bytes(len(COVER)) < capacity_bytes(len(COVER))


def test_T20_payload_at_limit_accepted(tmp_path):
    limit = policy_max_bytes(len(COVER))
    data = os.urandom(limit)
    stego = embed_with_policy(COVER, data, SS, registry=tmp_path / "reg.json")
    assert extract(stego, SS)[1] == data


def test_T20_payload_above_policy_rejected(tmp_path):
    limit = policy_max_bytes(len(COVER))
    with pytest.raises(PolicyError):
        embed_with_policy(COVER, os.urandom(limit + 1), SS, registry=tmp_path / "reg.json")


def test_T20_payload_above_capacity_rejected(tmp_path):
    with pytest.raises(CapacityError):
        embed_with_policy(COVER, os.urandom(capacity_bytes(len(COVER)) + 1), SS,
                          max_fraction=1.0, registry=tmp_path / "reg.json")


def test_T20_no_partial_output_file(tmp_path):
    cover_wav = tmp_path / "cover.wav"
    write_wav_atomic(cover_wav, COVER)
    out = tmp_path / "stego.wav"
    with pytest.raises(PolicyError):
        hide_wav(cover_wav, out, os.urandom(policy_max_bytes(len(COVER)) + 1), SS,
                 registry=tmp_path / "reg.json")
    assert not out.exists()
    assert not list(tmp_path.glob("*.tmp"))


# ---------------- T21: float and stereo input ----------------
def test_T21_float_array_rejected(tmp_path):
    with pytest.raises(AudioFormatError):
        embed_with_policy(COVER.astype(np.float32), b"x" * 10, SS, registry=tmp_path / "r.json")


def test_T21_stereo_array_rejected(tmp_path):
    with pytest.raises(AudioFormatError):
        embed_with_policy(np.stack([COVER, COVER], axis=1), b"x" * 10, SS,
                          registry=tmp_path / "r.json")


def test_T21_int32_array_rejected(tmp_path):
    with pytest.raises(AudioFormatError):
        embed_with_policy(COVER.astype(np.int32), b"x" * 10, SS, registry=tmp_path / "r.json")


def test_T21_stereo_wav_rejected(tmp_path):
    with pytest.raises(AudioFormatError, match="stereo"):
        read_wav_strict(_wav(tmp_path / "s.wav", channels=2))


def test_T21_8bit_and_24bit_wav_rejected(tmp_path):
    with pytest.raises(AudioFormatError):
        read_wav_strict(_wav(tmp_path / "a.wav", width=1))
    with pytest.raises(AudioFormatError):
        read_wav_strict(_wav(tmp_path / "b.wav", width=3))


def test_T21_float_wav_rejected(tmp_path):
    with pytest.raises(AudioFormatError):
        read_wav_strict(_float_wav(tmp_path / "f.wav"))


def test_T21_wrong_sample_rate_rejected(tmp_path):
    with pytest.raises(AudioFormatError, match="sample rate"):
        read_wav_strict(_wav(tmp_path / "r.wav", rate=48000))


def test_T21_garbage_file_rejected(tmp_path):
    p = tmp_path / "junk.wav"
    p.write_bytes(b"not a wav file at all")
    with pytest.raises(AudioFormatError):
        read_wav_strict(p)


def test_T21_mono_16bit_wav_accepted(tmp_path):
    p = tmp_path / "ok.wav"
    write_wav_atomic(p, COVER)
    samples, rate = read_wav_strict(p)
    assert rate == 44100 and samples.dtype == np.int16 and (samples == COVER).all()


# ---------------- private cover rules ----------------
def test_cover_reuse_rejected(tmp_path):
    reg = tmp_path / "reg.json"
    embed_with_policy(COVER, b"first message", SS, registry=reg)
    with pytest.raises(CoverReuseError):
        embed_with_policy(COVER, b"second message", SS, registry=reg)


def test_cover_reuse_allowed_only_with_flag(tmp_path):
    reg = tmp_path / "reg.json"
    embed_with_policy(COVER, b"first", SS, registry=reg)
    stego = embed_with_policy(COVER, b"second", SS, registry=reg, allow_reuse=True)
    assert extract(stego, SS)[1] == b"second"


def test_different_cover_is_fine(tmp_path):
    reg = tmp_path / "reg.json"
    embed_with_policy(COVER, b"one", SS, registry=reg)
    embed_with_policy(make_cover(seed=5), b"two", SS, registry=reg)


def test_registry_stores_hash_only(tmp_path):
    reg = tmp_path / "reg.json"
    embed_with_policy(COVER, b"secret message", SS, registry=reg)
    text = reg.read_text(encoding="utf-8")
    assert cover_fingerprint(COVER) in text
    assert "secret message" not in text and SS.decode() not in text


def test_failed_embed_does_not_burn_cover(tmp_path):
    reg = tmp_path / "reg.json"
    with pytest.raises(PolicyError):
        embed_with_policy(COVER, os.urandom(policy_max_bytes(len(COVER)) + 1), SS, registry=reg)
    embed_with_policy(COVER, b"now it fits", SS, registry=reg)


def test_hide_wav_end_to_end(tmp_path):
    cover_wav = tmp_path / "cover.wav"
    write_wav_atomic(cover_wav, COVER)
    out = tmp_path / "stego.wav"
    data = os.urandom(500)
    hide_wav(cover_wav, out, data, SS, "hybrid-x25519", registry=tmp_path / "reg.json")
    samples, _ = read_wav_strict(out)
    assert extract(samples, SS) == ("hybrid-x25519", data)
