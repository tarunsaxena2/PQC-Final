"""Print the final numbers from the result CSVs for the claims check.
Run: py -3.14 scripts/check_numbers.py
"""
import csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
R3 = ROOT / "results" / "week3" / "yatharth"


def rd(name):
    p = R3 / name
    if not p.exists():
        print(f"!! MISSING {name}")
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


e5 = rd("e5_summary.csv")
if e5:
    ps = [fl(r.get("PSNR_mean")) for r in e5 if fl(r.get("PSNR_mean")) is not None]
    sn = [fl(r.get("SNR_mean")) for r in e5 if fl(r.get("SNR_mean")) is not None]
    print("E5 PSNR mean range:", min(ps), "to", max(ps))
    print("E5 SNR mean range :", min(sn), "to", max(sn))
    print("E5 BER_max over clips:", max(fl(r.get("BER_max")) or 0 for r in e5))
    print("E5 trials with errors:", sum(int(r.get("trials_with_errors") or 0) for r in e5),
          "of", sum(int(r.get("trials_ok") or 0) for r in e5))

e7 = rd("e7_summary.csv")
for r in e7:
    print("E7", r["attack"], "n", r["n"], "BER mean", r["BER_mean"], "min", r["BER_min"],
          "max", r["BER_max"], "BER0", r["n_with_BER0"])

e9 = rd("e9_results.csv")
for r in e9:
    print("E9", r.get("clip"), r.get("fraction"), "parityV", r.get("parity_cramersV"),
          "offsetV", r.get("offset_cramersV"), "headerV", r.get("header_region_cramersV"),
          "magic stego", r.get("magic_read_stego_true_step"), "magic cover", r.get("magic_read_cover_true_step"))

for r in rd("eq420_recompute.csv"):
    print("EQ420", r["clip"], r["dither"], "sigma", r["sigma_meas_LSB"], "P_err", r["P_err_theory"])
for r in rd("eq_check_mse.csv"):
    print("MSE", r["clip"], "ratio", r["MSE_ratio_meas_over_pred"])
