"""E7: robustness. Each attack is applied to the stego file, then extraction is attempted."""
import argparse
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly
from e_common import *

ap = argparse.ArgumentParser()
ap.add_argument("--trials", type=int, default=2)
ap.add_argument("--payload", type=int, default=2000)
args = ap.parse_args()

clips, source, skipped = load_clips()
FFMPEG = shutil.which("ffmpeg")
print(f"E7 | {source} | ffmpeg: {FFMPEG or 'NOT FOUND (MP3 rows skipped)'}")


def to16(x):
    return np.clip(np.rint(x), -32768, 32767).astype(np.int16)


def noise(sigma):
    return lambda x, r: to16(x + r.normal(0, sigma, len(x)))


def start_trim(t):
    return lambda x, r: x[t:]


def end_trim(t):
    return lambda x, r: x[:-t]


def resample(up, down):
    return lambda x, r: to16(resample_poly(resample_poly(x.astype(np.float64), up, down), down, up))


def scale(g):
    return lambda x, r: to16(x * g)


def mp3(x, r):
    if not FFMPEG:
        return None
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        write_wav_atomic(d / "a.wav", x)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(d / "a.wav"),
                        "-b:a", "128k", str(d / "a.mp3")], check=True)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(d / "a.mp3"), "-ar", "44100",
                        "-ac", "1", "-sample_fmt", "s16", str(d / "b.wav")], check=True)
        s, _ = read_wav_strict(d / "b.wav")
        return s


ATTACKS = [
    ("none (control)", "-", lambda x, r: x),
    ("gaussian noise", "sigma=1", noise(1)),
    ("gaussian noise", "sigma=3", noise(3)),
    ("gaussian noise", "sigma=10", noise(10)),
    ("start trim", "1 sample", start_trim(1)),
    ("start trim", "100 samples", start_trim(100)),
    ("start trim", "511 samples", start_trim(511)),
    ("start trim", "1000 samples", start_trim(1000)),
    ("end trim", "512 samples", end_trim(512)),
    ("end trim", "1 s", end_trim(44100)),
    ("resample", "44.1k-22.05k-44.1k", resample(1, 2)),
    ("resample", "44.1k-48k-44.1k", resample(160, 147)),
    ("amplitude scale", "x0.9", scale(0.9)),
    ("MP3 128 kbps", "ffmpeg", mp3),
]

rows = []
for attack, param, fn in ATTACKS:
    ok = tries = 0
    errors = Counter()
    bers = []
    for name, cover in clips:
        n = min(args.payload, capacity_bytes(len(cover)))
        for trial in range(args.trials):
            rng = np.random.default_rng(5000 + trial)
            payload, ss = rng.bytes(n), rng.bytes(32)
            stego = embed(cover, payload, ss)
            try:
                attacked = fn(stego, rng)
            except Exception as exc:
                errors["attack_error:" + type(exc).__name__] += 1
                tries += 1
                continue
            if attacked is None:
                tries = 0
                break
            tries += 1
            try:
                _, got = extract(attacked, ss)
                if got == payload:
                    ok += 1
                else:
                    errors["wrong_data"] += 1
                bers.append(ber(payload, got))
            except (SyncError, HeaderError, EccError) as exc:
                errors[type(exc).__name__] += 1
            except Exception as exc:
                errors["other:" + type(exc).__name__] += 1
    if tries == 0:
        rows.append({"attack": attack, "parameter": param, "attempts": 0, "successes": 0,
                     "success_rate": "", "errors": "skipped (ffmpeg not found)", "source": source})
        print(f"{attack:<18}{param:<22} skipped")
        continue
    rows.append({"attack": attack, "parameter": param, "attempts": tries, "successes": ok,
                 "success_rate": round(ok / tries, 3), "errors": dict(errors), "mean_ber": round(float(np.mean(bers)), 6) if bers else 0.0, "source": source,
                 "layer": LAYER})
    print(f"{attack:<18}{param:<22} {ok}/{tries} recovered  BER {(float(np.mean(bers)) if bers else 0.0):.2e}  {dict(errors) if errors else ''}")

write_csv("e7_results.csv", rows)
print("\nwrote results/v2/e7_results.csv")
