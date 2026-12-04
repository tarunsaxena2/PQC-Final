"""Y3: measured coefficient noise on real clips, P_err = 2Q(step/(2 sigma)).
Run: py -3.14 scripts/eq420_recompute.py --step 6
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

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=a.DELTA)
    step = ap.parse_args().step
    rows = []
    for w in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
        fs, clip = wavfile.read(w)
        if clip.dtype != np.int16 or clip.ndim != 1 or fs != 44100:
            continue
        F, X0 = a._transform(clip)
        for dither in (True, False):
            y = a._write(clip, X0.copy(), F, 1, dither=dither, guard=False)
            _, X1 = a._transform(y)
            sigma = float(np.std((X1 - X0)[:, a.LO:a.HI]))
            p = 2 * norm.sf(step / (2 * sigma)) if sigma > 0 else 0.0
            rows.append({"clip": w.stem, "step": step, "dither": "on" if dither else "off",
                         "sigma_meas_LSB": round(sigma, 4), "margin_step_over_2": step / 2,
                         "margin_over_sigma": round(step / 2 / sigma, 2) if sigma else "inf",
                         "P_err_theory": f"{p:.3e}"})
            print(rows[-1])
    with (OUT / "eq420_recompute.csv").open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)
    print("saved", OUT / "eq420_recompute.csv")
