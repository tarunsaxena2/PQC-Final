"""Shared helpers for the Day 4 experiments (E5, E7, E9, E11)."""
import csv
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np

# ---- the ONLY lines to change when you switch to the real, ported audio layer ----
import os
if os.environ.get("LAYER_SEL") == "tool":
    from layer_tool import (AudioFormatError, CapacityError, HeaderError, N, BAND_LO, BPF,
                            STEP, capacity_bytes, embed, extract)
    LAYER = "TOOL audio layer (code/audio_layer/audio_v2.py) via tools/layer_tool.py; stand-in header bytes, ECC off"
else:
    from audio_v2_ref import (AudioFormatError, CapacityError, HeaderError, N, BAND_LO, BPF,
                              STEP, capacity_bytes, embed, extract)
    LAYER = "reference audio layer (audio_v2_ref.py), NOT the ported real layer"
# ---------------------------------------------------------------------------------
from audio_ecc import EccError, SyncError, bytes_to_bits
from audio_policy import read_wav_strict, write_wav_atomic

RESULTS = ROOT / "results" / ("v2_tool" if os.environ.get("LAYER_SEL") == "tool" else "v2")
RESULTS.mkdir(parents=True, exist_ok=True)
PEAK_LIMIT = 32000


def synthetic_clips(n=6, seconds=10, sr=44100):
    freqs = [180, 220, 330, 440, 262, 523]
    out = []
    for i in range(n):
        r = np.random.default_rng(100 + i)
        t = np.arange(sr * seconds) / sr
        sig = 3500 * np.sin(2 * np.pi * freqs[i] * t) + 1800 * np.sin(2 * np.pi * 3 * freqs[i] * t)
        sig += r.normal(0, 250, len(t))
        out.append((f"synthetic_{i + 1}", np.clip(sig, -20000, 20000).astype(np.int16)))
    return out


def load_clips():
    """Returns (clips, source_label, skipped). clips = [(name, int16 mono array)]."""
    folder = ROOT / "audio" / "carriers"
    clips, skipped = [], []
    for p in (sorted(folder.glob("*.wav")) if folder.exists() else []):
        try:
            s, _ = read_wav_strict(p)
        except AudioFormatError as exc:
            skipped.append((p.name, str(exc)))
            continue
        if int(np.abs(s.astype(np.int32)).max()) > PEAK_LIMIT:
            skipped.append((p.name, "peak above clipping guard"))
            continue
        clips.append((p.stem, s))
    if clips:
        return clips, "real clips", skipped
    return synthetic_clips(), "SYNTHETIC (no usable clips in audio/carriers)", skipped


def versions():
    import importlib.metadata as md
    import scipy
    out = {"python": platform.python_version(), "windows": platform.platform(),
           "numpy": np.__version__, "scipy": scipy.__version__, "layer": LAYER}
    for pkg in ("reedsolo", "cryptography", "psutil", "liboqs-python"):
        try:
            out[pkg] = md.version(pkg)
        except Exception:
            out[pkg] = "not installed"
    return out


def write_csv(name, rows):
    path = RESULTS / name
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    keys = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    return path


def write_json(name, data):
    path = RESULTS / name
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def psnr_snr(cover, stego):
    d = stego.astype(np.float64) - cover.astype(np.float64)
    noise = float(np.mean(d ** 2))
    if noise == 0:
        return float("inf"), float("inf")
    sig = float(np.mean(cover.astype(np.float64) ** 2))
    return 10 * np.log10(sig / noise), 10 * np.log10(32767.0 ** 2 / noise)


def ber(a: bytes, b: bytes) -> float:
    if len(a) != len(b) or len(a) == 0:
        return 1.0
    return float(np.count_nonzero(bytes_to_bits(a) != bytes_to_bits(b))) / (8 * len(a))
