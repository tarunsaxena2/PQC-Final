"""E5: imperceptibility on the 6 real clips. SNR, PSNR, BER over N trials.

Run: py -3.14 scripts/e5_imperceptibility.py --step 6 --trials 30
Each trial: random 1099 B header + 16 KiB body, random K_perm, random dither seed.
"""
import argparse
import csv
import sys
import time
from pathlib import Path
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

OUT = ROOT / "results" / "week3" / "yatharth"
HEADER_LEN, BODY_LEN = 1099, 16 * 1024


def ber(sent, got):
    s = np.unpackbits(np.frombuffer(sent, np.uint8))
    g = np.unpackbits(np.frombuffer(got, np.uint8))
    n = min(s.size, g.size)
    return (int(np.sum(s[:n] != g[:n])) + abs(s.size - g.size)) / s.size


def snr_db(x, y):
    x, y = x.astype(np.float64), y.astype(np.float64)
    den = np.sum((x - y) ** 2)
    return float("inf") if den == 0 else 10 * np.log10(np.sum(x ** 2) / den)


def psnr_db(x, y):
    mse = np.mean((x.astype(np.float64) - y.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(32767.0 ** 2 / mse)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=a.DELTA)
    ap.add_argument("--trials", type=int, default=30)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    for w in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
        fs, clip = wavfile.read(w)
        if clip.dtype != np.int16 or clip.ndim != 1 or fs != 44100:
            print("SKIP:", w.name)
            continue
        for t in range(args.trials):
            rng = np.random.default_rng(1000 + t)
            header = rng.bytes(HEADER_LEN)
            body = rng.bytes(BODY_LEN)
            k = rng.bytes(16)
            row = {"clip": w.stem, "trial": t, "step": args.step, "status": "ok",
                   "SNR_dB": "", "PSNR_dB": "", "BER": "", "seconds": ""}
            t0 = time.perf_counter()
            try:
                s = a.embed_header(clip, header, args.step, dither_seed=2000 + t)
                s = a.embed_body(s, body, k, args.step, HEADER_LEN, dither_seed=3000 + t)
                got = (a.extract_header(s, HEADER_LEN, args.step) +
                       a.extract_body(s, k, args.step, HEADER_LEN, BODY_LEN))
                row.update(SNR_dB=round(snr_db(clip, s), 3), PSNR_dB=round(psnr_db(clip, s), 3),
                           BER=ber(header + body, got))
            except a.ClippingError as e:
                row["status"] = "GUARD: " + str(e)
            row["seconds"] = round(time.perf_counter() - t0, 3)
            rows.append(row)
        ok = [r for r in rows if r["clip"] == w.stem and r["status"] == "ok"]
        if ok:
            print(f"{w.stem}: {len(ok)}/{args.trials} ok | SNR mean {np.mean([r['SNR_dB'] for r in ok]):.2f} dB"
                  f" | PSNR mean {np.mean([r['PSNR_dB'] for r in ok]):.2f} dB"
                  f" | max BER {max(r['BER'] for r in ok)}")
        else:
            print(f"{w.stem}: no successful trials (clipping guard)")

    raw = OUT / "e5_raw.csv"
    with raw.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)
    print("saved", raw)

    summ = []
    for name in sorted({r["clip"] for r in rows}):
        ok = [r for r in rows if r["clip"] == name and r["status"] == "ok"]
        if not ok:
            summ.append({"clip": name, "step": args.step, "trials_ok": 0})
            continue
        sn = [r["SNR_dB"] for r in ok]
        ps = [r["PSNR_dB"] for r in ok]
        summ.append({"clip": name, "step": args.step, "trials_ok": len(ok),
                     "SNR_mean": round(float(np.mean(sn)), 3), "SNR_sd": round(float(np.std(sn, ddof=1)), 3) if len(sn) > 1 else 0,
                     "PSNR_mean": round(float(np.mean(ps)), 3), "PSNR_sd": round(float(np.std(ps, ddof=1)), 3) if len(ps) > 1 else 0,
                     "BER_max": max(r["BER"] for r in ok),
                     "trials_with_errors": sum(1 for r in ok if r["BER"] > 0)})
    sp = OUT / "e5_summary.csv"
    keys = sorted({k for r in summ for k in r}, key=lambda k: ["clip", "step", "trials_ok", "SNR_mean", "SNR_sd", "PSNR_mean", "PSNR_sd", "BER_max", "trials_with_errors"].index(k))
    with sp.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=keys)
        wr.writeheader()
        wr.writerows(summ)
    print("saved", sp)
