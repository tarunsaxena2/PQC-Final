"""V8-4: low-payload policy, private-cover enforcement, strict input validation."""
import hashlib
import json
import os
import wave
from pathlib import Path

import numpy as np

from audio_v2_ref import AudioFormatError, CapacityError, capacity_bytes, embed

MAX_FRACTION = 0.30          # default cap: payload <= 30% of capacity (see docs/v8/low_payload_policy.md)
EXPECTED_RATE = 44100
DEFAULT_REGISTRY = Path("cover_registry.json")


class PolicyError(CapacityError):
    """Payload is above the allowed fraction of capacity. Nothing was written."""


class CoverReuseError(Exception):
    """This cover audio was already used. Reusing a cover leaks the hidden data."""


def policy_max_bytes(n_samples: int, max_fraction: float = MAX_FRACTION) -> int:
    return int(capacity_bytes(n_samples) * max_fraction)


def cover_fingerprint(samples: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(samples, dtype="<i2").tobytes()).hexdigest()


def _load(registry: Path) -> dict:
    if not Path(registry).exists():
        return {}
    return json.loads(Path(registry).read_text(encoding="utf-8"))


def check_cover_unused(samples, registry=DEFAULT_REGISTRY):
    if cover_fingerprint(samples) in _load(registry):
        raise CoverReuseError("this cover was already used; use a fresh private cover")


def register_cover(samples, registry=DEFAULT_REGISTRY):
    data = _load(registry)
    data[cover_fingerprint(samples)] = {"samples": int(len(samples))}   # hash only, no audio, no keys
    Path(registry).write_text(json.dumps(data, indent=2), encoding="utf-8")


def read_wav_strict(path, expected_rate: int = EXPECTED_RATE):
    """Read a WAV file. Accepts only mono, 16-bit integer PCM at the expected rate."""
    try:
        with wave.open(str(path), "rb") as w:
            ch, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
            raw = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as exc:
        raise AudioFormatError(f"unsupported or damaged WAV file: {exc}") from exc
    if ch != 1:
        raise AudioFormatError(f"stereo/multichannel WAV rejected ({ch} channels); use mono")
    if width != 2:
        raise AudioFormatError(f"only 16-bit PCM is supported (got {8 * width}-bit)")
    if rate != expected_rate:
        raise AudioFormatError(f"sample rate must be {expected_rate} Hz (got {rate} Hz)")
    return np.frombuffer(raw, dtype="<i2").astype(np.int16), rate


def write_wav_atomic(path, samples: np.ndarray, rate: int = EXPECTED_RATE):
    """Write to a temp file, then rename, so a failure never leaves a partial output."""
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        with wave.open(str(tmp), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(samples.astype("<i2").tobytes())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def embed_with_policy(samples, container: bytes, ss: bytes, mode: str = "pqc",
                      max_fraction: float = MAX_FRACTION,
                      registry=DEFAULT_REGISTRY, allow_reuse: bool = False):
    """Array version. Order: validate (inside embed), policy, cover check, embed, register."""
    limit = policy_max_bytes(len(samples), max_fraction)
    if len(container) > limit:
        raise PolicyError(
            f"payload {len(container)} B is above the policy limit {limit} B "
            f"({int(max_fraction * 100)}% of capacity {capacity_bytes(len(samples))} B)")
    if not allow_reuse:
        check_cover_unused(samples, registry)
    stego = embed(samples, container, ss, mode)      # raises AudioFormatError / CapacityError
    if not allow_reuse:
        register_cover(samples, registry)
    return stego


def hide_wav(cover_wav, out_wav, container: bytes, ss: bytes, mode: str = "pqc",
             max_fraction: float = MAX_FRACTION, registry=DEFAULT_REGISTRY,
             allow_reuse: bool = False):
    """File version: strict read, policy, embed, atomic write. No partial output on any error."""
    samples, rate = read_wav_strict(cover_wav)
    stego = embed_with_policy(samples, container, ss, mode, max_fraction, registry, allow_reuse)
    write_wav_atomic(out_wav, stego, rate)
    return Path(out_wav)
