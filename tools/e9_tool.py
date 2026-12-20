"""E9 for the TOOL layer (code/audio_layer/audio_v2.py): chi-square on distance to the QIM lattice, cover vs stego."""
import os
os.environ["LAYER_SEL"] = "tool"
import argparse

import numpy as np
from scipy.stats import chisquare

from e_common import load_clips, write_csv, LAYER
import layer_tool as LT
from audio_layer import audio_core as A

ap = argparse.ArgumentParser()
ap.add_argument("--min-mag", type=float, default=5.0, help="test only coefficients with |c|/step >= this")
ap.add_argument("--bins", type=int, default=16)
args = ap.parse_args()
ALPHA = 0.01
FRACTIONS = (0.10, 0.30, 0.50)     # of TOTAL capacity (header + body); 0.50 is the policy maximum


def stats(x):
    _, X = A._transform(x)
    c = X[:, A.LO:A.HI].ravel() / A.DELTA
    c = c[np.abs(c) >= args.min_mag]
    d = np.abs(c - np.rint(c))                       # 0 = on the lattice, 0.5 = halfway
    counts = np.histogram(d, bins=args.bins, range=(0, 0.5))[0]
    chi2, p = chisquare(counts)
    excess = counts[0] / (len(d) / args.bins) - 1.0  # surplus in the bin nearest the lattice
    return float(chi2), float(p), float(d.mean()), float(excess), int(len(d))


clips, source, skipped = load_clips()
print(f"E9 (tool layer) | {source} | min-mag {args.min_mag} | {LAYER}")
rows = []
for name, cover in clips:
    cap = A.capacity(cover)
    chi_c, p, md, ex, n = stats(cover)
    rows.append({"clip": name, "kind": "cover", "fraction": 0.0, "n_coeff": n, "chi2": round(chi_c, 1),
                 "p_value": p, "mean_d": round(md, 4), "bin0_excess": round(ex, 4), "chi2_vs_cover": 1.0,
                 "detected": p < ALPHA, "note": "", "source": source, "layer": LAYER})
    for frac in FRACTIONS:
        body_n = int(cap * frac) - LT.HEADER_LEN
        rng = np.random.default_rng(int(frac * 1000))
        try:
            stego = LT.embed(cover, rng.bytes(body_n), rng.bytes(32))
        except Exception as exc:
            rows.append({"clip": name, "kind": "stego", "fraction": frac, "n_coeff": "", "chi2": "", "p_value": "",
                         "mean_d": "", "bin0_excess": "", "chi2_vs_cover": "", "detected": None,
                         "note": "embed failed: " + type(exc).__name__, "source": source, "layer": LAYER})
            continue
        chi2, p, md, ex, n = stats(stego)
        rows.append({"clip": name, "kind": "stego", "fraction": frac, "n_coeff": n, "chi2": round(chi2, 1),
                     "p_value": p, "mean_d": round(md, 4), "bin0_excess": round(ex, 4),
                     "chi2_vs_cover": round(chi2 / max(chi_c, 1e-9), 2), "detected": p < ALPHA, "note": "",
                     "source": source, "layer": LAYER})

write_csv("e9_tool_results.csv", rows)
print(f"\n{'group':<14}{'flagged':>9}{'mean chi2':>12}{'mean d':>9}{'bin0 excess':>13}")
for kind, frac in [("cover", 0.0)] + [("stego", f) for f in FRACTIONS]:
    r = [x for x in rows if x["kind"] == kind and x["fraction"] == frac and x["detected"] is not None]
    if not r:
        continue
    fl = sum(bool(x["detected"]) for x in r)
    print(f"{kind + ' ' + format(frac, '.2f'):<14}{str(fl) + '/' + str(len(r)):>9}"
          f"{np.mean([x['chi2'] for x in r]):>12.0f}{np.mean([x['mean_d'] for x in r]):>9.3f}"
          f"{np.mean([x['bin0_excess'] for x in r]):>13.3f}")
for x in rows:
    if x["note"]:
        print("  ", x["clip"], x["fraction"], x["note"])
print("\nRead it like this: covers flagged = false positives of this test. Compare stego chi2 with the cover chi2 of the")
print("same clip (chi2_vs_cover). If covers are flagged too, the test does not separate them and no claim follows.")
print("wrote e9_tool_results.csv in results/v2_tool")
