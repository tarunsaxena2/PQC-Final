"""E9: chi-square steganalysis of QIM. Cover vs stego at 10 / 30 / 63 % of capacity.

Statistic 1: histogram of (coefficient / STEP) mod 1 over mid-band DCT coefficients, chi-square vs uniform.
             QIM puts coefficients on a lattice (fraction 0 and 0.5), so stego should NOT look uniform.
Statistic 2: mean distance to the nearest half-step lattice point (0 = on lattice, 0.5 = uniform).
"""
import numpy as np
from scipy.fft import dct
from scipy.stats import chisquare
from e_common import *

BINS = 16
ALPHA = 0.01
FRACTIONS = (0.10, 0.30, 0.63)


def stats(x):
    f = len(x) // N
    c = dct(x[: f * N].reshape(f, N).astype(np.float64), axis=1, norm="ortho")[1:, BAND_LO: BAND_LO + BPF].ravel()
    frac = np.mod(c / STEP, 1.0)
    counts = np.histogram(frac, bins=BINS, range=(0, 1))[0]
    chi2, p = chisquare(counts)
    half = STEP / 2
    r = np.mod(c, half)
    dist = float(np.mean(np.minimum(r, half - r) / half))
    return float(chi2), float(p), dist


clips, source, skipped = load_clips()
print(f"E9 | {source} | layer: {LAYER}")
rows = []
for name, cover in clips:
    cap = capacity_bytes(len(cover))
    chi2, p, dist = stats(cover)
    rows.append({"clip": name, "kind": "cover", "fraction": 0.0, "chi2": round(chi2, 1), "p_value": p,
                 "lattice_dist": round(dist, 4), "detected": p < ALPHA, "source": source})
    for frac in FRACTIONS:
        rng = np.random.default_rng(int(frac * 1000))
        payload, ss = rng.bytes(int(cap * frac)), rng.bytes(32)
        stego = embed(cover, payload, ss)
        chi2, p, dist = stats(stego)
        rows.append({"clip": name, "kind": "stego", "fraction": frac, "chi2": round(chi2, 1),
                     "p_value": p, "lattice_dist": round(dist, 4), "detected": p < ALPHA, "source": source})

write_csv("e9_results.csv", rows)
print(f"\n{'clip':<20}{'kind':<7}{'frac':>6}{'chi2':>12}{'p':>11}{'lattice':>9}  detected (p<{ALPHA})")
for r in rows:
    print(f"{r['clip']:<20}{r['kind']:<7}{r['fraction']:>6.2f}{r['chi2']:>12.1f}{r['p_value']:>11.2e}{r['lattice_dist']:>9.3f}  {r['detected']}")

stego_rows = [r for r in rows if r["kind"] == "stego"]
cover_rows = [r for r in rows if r["kind"] == "cover"]
print(f"\nStego flagged: {sum(r['detected'] for r in stego_rows)}/{len(stego_rows)}"
      f" | cover falsely flagged: {sum(r['detected'] for r in cover_rows)}/{len(cover_rows)}")
print("READ THIS: if stego is flagged at every fraction, plain QIM is detectable by this test. That is a")
print("real finding for section 6.12b, not a bug. Report it. The reference layer has no dither, and its")
print("unused slots hold random bits, so results do not change with fraction.")
