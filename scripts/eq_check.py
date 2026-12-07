"""Week 3 Day 4: check report equations against the code and the real clips.
Run: py -3.14 scripts/eq_check.py --step 6
"""
import argparse
import csv
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

OUT = ROOT / "results" / "week3" / "yatharth"
HEADER_LEN, BODY_LEN = 1099, 16 * 1024


def psnr_from_mse(m):
    return float("inf") if m == 0 else 10 * np.log10(32767.0 ** 2 / m)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=a.DELTA)
    step = ap.parse_args().step
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. capacity formula vs code
    print("Capacity check (formula vs a.capacity):")
    for n in (882000, 441000, 44100 * 5):
        F = n // a.FRAME
        formula = (F * (a.HI - a.LO)) // 8
        print(f"  n={n}: formula {formula} B | code {a.capacity(np.zeros(n, dtype=np.int16))} B")

    # 2. predicted vs measured MSE and PSNR on the real clips
    rows = []
    for w in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
        fs, clip = wavfile.read(w)
        if clip.dtype != np.int16 or clip.ndim != 1 or fs != 44100:
            continue
        rng = np.random.default_rng(5)
        header, body = rng.bytes(HEADER_LEN), rng.bytes(BODY_LEN)
        try:
            s = a.embed_header(clip, header, step, dither_seed=1)
            s = a.embed_body(s, body, bytes(range(16)), step, HEADER_LEN, dither_seed=2)
        except a.ClippingError as e:
            print(w.stem, "GUARD:", e)
            continue
        F = len(clip) // a.FRAME
        usable = F * a.FRAME
        nbits = 8 * (HEADER_LEN + BODY_LEN)
        pred_mse = nbits / usable * step ** 2 / 3 + 1 / 6
        meas_mse = float(np.mean((clip[:usable].astype(float) - s[:usable].astype(float)) ** 2))
        rows.append({"clip": w.stem, "step": step, "embedded_coeffs": nbits,
                     "pred_MSE": round(pred_mse, 4), "meas_MSE": round(meas_mse, 4),
                     "pred_PSNR": round(psnr_from_mse(pred_mse), 2),
                     "meas_PSNR": round(psnr_from_mse(meas_mse), 2),
                     "MSE_ratio_meas_over_pred": round(meas_mse / pred_mse, 3)})
        print(rows[-1])
    with (OUT / "eq_check_mse.csv").open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)

    # 3. bit-error probability under additive Gaussian coefficient noise: P = 2 Q(step / (2 sigma))
    print("P_err = 2*Q(step/(2*sigma)) for step", step)
    with (OUT / "eq_check_perr.csv").open("w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["sigma_LSB", "step", "P_err"])
        for sigma in (0.41, 1, 2, 4, 8):
            p = 2 * norm.sf(step / (2 * sigma))
            wr.writerow([sigma, step, f"{p:.3e}"])
            print(f"  sigma={sigma}: {p:.3e}")
    print("Rounding + dither noise: var 1/12 + 1/12 =", round(1 / 6, 4), "std", round(np.sqrt(1 / 6), 3))
