"""E6: QIM step-size sweep (and optional band/frame sweep) on the 6 real clips.

  py -3.14 scripts/e6_step_sweep.py step
  py -3.14 scripts/e6_step_sweep.py band --step 8
"""
import argparse
import csv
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

OUTDIR = ROOT / "results" / "week3" / "yatharth"
K = bytes(range(16))                              # fixed test K_perm
HEADER = np.random.default_rng(7).bytes(1099)     # ML-KEM-768 header size (1088 + 11)
BODY = np.random.default_rng(8).bytes(16 * 1024)  # 16 KiB body
NOISE_STD = 2.0                                   # LSB, quick robustness probe


def set_cfg(frame, lo, hi):
    a.FRAME, a.LO, a.HI = frame, lo, hi
    a.BAND = hi - lo


def ber(sent, got):
    s = np.unpackbits(np.frombuffer(sent, np.uint8))
    g = np.unpackbits(np.frombuffer(got, np.uint8))
    n = min(s.size, g.size)
    return (int(np.sum(s[:n] != g[:n])) + abs(s.size - g.size)) / s.size


def psnr(x, y):
    mse = np.mean((x.astype(np.float64) - y.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(32767.0 ** 2 / mse)


def load_clips():
    clips = []
    for w in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
        fs, x = wavfile.read(w)
        if x.dtype == np.int16 and x.ndim == 1 and fs == 44100:
            clips.append((w.stem, x))
        else:
            print("SKIP (not 44.1k mono int16):", w.name)
    if not clips:
        sys.exit("No usable carrier WAVs in audio/carriers")
    return clips


def trial(clip, step, dither):
    s = a.embed_header(clip, HEADER, step, dither=dither)
    s = a.embed_body(s, BODY, K, step, len(HEADER), dither=dither)
    sent = HEADER + BODY

    def read(x):
        return ber(sent, a.extract_header(x, len(HEADER), step) +
                   a.extract_body(x, K, step, len(HEADER), len(BODY)))

    rng = np.random.default_rng(99)
    noisy = np.clip(np.rint(s + rng.normal(0, NOISE_STD, s.shape)), -32768, 32767).astype(np.int16)
    return read(s), read(noisy), psnr(clip, s)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print("saved", path)


def sweep_step():
    steps = [2, 3, 4, 5, 6, 8, 10, 12, 16]
    clips = load_clips()
    rows = []
    for step in steps:
        for dither in (True, False):
            for name, clip in clips:
                row = {"clip": name, "step": step, "dither": "on" if dither else "off",
                       "peak": int(np.max(np.abs(clip.astype(np.int32)))),
                       "status": "ok", "BER": "", "BER_noise": "", "PSNR_dB": ""}
                try:
                    b, bn, p = trial(clip, step, dither)
                    row["BER"], row["BER_noise"], row["PSNR_dB"] = b, bn, round(p, 2)
                except a.ClippingError as e:
                    row["status"] = "GUARD: " + str(e)
                rows.append(row)
                print(row)
    write_csv(OUTDIR / "e6_step_sweep.csv", rows)

    # per-step summary and chart
    summ = []
    for step in steps:
        for d in ("on", "off"):
            r = [x for x in rows if x["step"] == step and x["dither"] == d and x["status"] == "ok"]
            g = [x for x in rows if x["step"] == step and x["dither"] == d and x["status"] != "ok"]
            if not r:
                summ.append({"step": step, "dither": d, "clips_ok": 0, "clips_guard": len(g)})
                continue
            summ.append({"step": step, "dither": d, "clips_ok": len(r), "clips_guard": len(g),
                         "max_BER": max(x["BER"] for x in r),
                         "max_BER_noise": max(x["BER_noise"] for x in r),
                         "min_PSNR_dB": min(x["PSNR_dB"] for x in r),
                         "mean_PSNR_dB": round(float(np.mean([x["PSNR_dB"] for x in r])), 2)})
    write_csv(OUTDIR / "e6_step_summary.csv", summ)
    for s_ in summ:
        print(s_)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for d, mk in (("on", "o-"), ("off", "s--")):
        pts = [s_ for s_ in summ if s_["dither"] == d and s_["clips_ok"]]
        ax[0].plot([p["step"] for p in pts], [p["mean_PSNR_dB"] for p in pts], mk, label=f"dither {d}")
        ax[1].plot([p["step"] for p in pts], [p["max_BER"] for p in pts], mk, label=f"clean, dither {d}")
        ax[1].plot([p["step"] for p in pts], [p["max_BER_noise"] for p in pts], mk, alpha=0.5,
                   label=f"noise {NOISE_STD:g} LSB, dither {d}")
    ax[0].set_xlabel("QIM step (DELTA)"); ax[0].set_ylabel("mean PSNR (dB), 6 clips")
    ax[0].set_title("Distortion vs step"); ax[0].legend(); ax[0].grid(alpha=0.3)
    ax[1].set_xlabel("QIM step (DELTA)"); ax[1].set_ylabel("max BER over 6 clips")
    ax[1].set_title("Error rate vs step"); ax[1].legend(fontsize=7); ax[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUTDIR / "e6_step_sweep.png", dpi=150)
    print("saved", OUTDIR / "e6_step_sweep.png")


def sweep_band(step):
    cfgs = [(1024, 32, 512), (1024, 32, 256), (1024, 64, 384), (512, 16, 256), (2048, 64, 1024)]
    clips = load_clips()
    rows = []
    for frame, lo, hi in cfgs:
        set_cfg(frame, lo, hi)
        for name, clip in clips:
            row = {"clip": name, "frame": frame, "lo": lo, "hi": hi, "step": step,
                   "capacity_B": a.capacity(clip), "status": "ok",
                   "BER": "", "BER_noise": "", "PSNR_dB": ""}
            try:
                b, bn, p = trial(clip, step, True)
                row["BER"], row["BER_noise"], row["PSNR_dB"] = b, bn, round(p, 2)
            except (a.ClippingError, a.PayloadTooLargeError) as e:
                row["status"] = type(e).__name__ + ": " + str(e)
            rows.append(row)
            print(row)
    write_csv(OUTDIR / "e6_band_sweep.csv", rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["step", "band"])
    ap.add_argument("--step", type=float, default=a.DELTA)
    args = ap.parse_args()
    OUTDIR.mkdir(parents=True, exist_ok=True)
    sweep_step() if args.mode == "step" else sweep_band(args.step)
