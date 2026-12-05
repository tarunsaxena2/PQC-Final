"""Week 4 Day 4: demo set. Original and stego WAV per clip, with PSNR, SNR, BER.
Run: py -3.14 scripts/make_demo_set.py --step 6
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

OUT = ROOT / "audio" / "stego_samples"
FIG = ROOT / "report" / "figures"
HEADER_LEN, BODY_LEN = 1099, 16 * 1024


def ber(sent, got):
    s = np.unpackbits(np.frombuffer(sent, np.uint8))
    g = np.unpackbits(np.frombuffer(got, np.uint8))
    n = min(s.size, g.size)
    return (int(np.sum(s[:n] != g[:n])) + abs(s.size - g.size)) / s.size


def psnr(x, y):
    m = np.mean((x.astype(float) - y.astype(float)) ** 2)
    return float("inf") if m == 0 else 10 * np.log10(32767.0 ** 2 / m)


def snr(x, y):
    d = np.sum((x.astype(float) - y.astype(float)) ** 2)
    return float("inf") if d == 0 else 10 * np.log10(np.sum(x.astype(float) ** 2) / d)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=a.DELTA)
    step = ap.parse_args().step
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    rows, example = [], None
    for w in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
        fs, clip = wavfile.read(w)
        if clip.dtype != np.int16 or clip.ndim != 1 or fs != 44100:
            continue
        rng = np.random.default_rng(2026)
        header, body, k = rng.bytes(HEADER_LEN), rng.bytes(BODY_LEN), rng.bytes(16)
        try:
            s = a.embed_header(clip, header, step, dither_seed=1)
            s = a.embed_body(s, body, k, step, HEADER_LEN, dither_seed=2)
        except a.ClippingError as e:
            print(w.stem, "GUARD, skipped:", e)
            continue
        shutil.copy(w, OUT / f"{w.stem}_original.wav")
        wavfile.write(OUT / f"{w.stem}_stego.wav", 44100, s)
        got = a.extract_header(s, HEADER_LEN, step) + a.extract_body(s, k, step, HEADER_LEN, BODY_LEN)
        rows.append({"clip": w.stem, "step": step, "payload_B": HEADER_LEN + BODY_LEN,
                     "PSNR_dB": round(psnr(clip, s), 2), "SNR_dB": round(snr(clip, s), 2),
                     "BER": ber(header + body, got),
                     "max_abs_sample_diff": int(np.max(np.abs(clip.astype(int) - s.astype(int))))})
        print(rows[-1])
        if example is None:
            example = (w.stem, clip, s)
    with (OUT / "demo_metrics.csv").open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)
    print("saved", OUT / "demo_metrics.csv")

    name, clip, s = example
    t = np.arange(4096) / 44100
    seg = slice(44100, 44100 + 4096)
    fig, ax = plt.subplots(3, 1, figsize=(9, 6), sharex=True)
    ax[0].plot(t, clip[seg]); ax[0].set_title(f"{name}: original")
    ax[1].plot(t, s[seg]); ax[1].set_title("stego")
    ax[2].plot(t, s[seg].astype(int) - clip[seg].astype(int)); ax[2].set_title("difference (stego - original)")
    ax[2].set_xlabel("time (s)")
    for x in ax:
        x.set_ylabel("sample value")
    fig.tight_layout()
    fig.savefig(FIG / "demo_waveforms.png", dpi=200)
    print("saved", FIG / "demo_waveforms.png")
