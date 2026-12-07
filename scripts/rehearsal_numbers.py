"""Print the numbers you will say aloud. Run: py -3.14 scripts/rehearsal_numbers.py"""
import csv
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

def rd(p):
    p = Path(p)
    if not p.exists():
        print("!! MISSING", p.name); return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

print("Constants: N", a.FRAME, "| band", a.LO, "to", a.HI, "| default step", a.DELTA)
print("Capacity 20 s:", a.capacity(np.zeros(882000, dtype=np.int16)), "B")
for r in rd(ROOT / "audio" / "stego_samples" / "demo_metrics.csv"):
    print("DEMO", r["clip"], "PSNR", r["PSNR_dB"], "SNR", r["SNR_dB"], "BER", r["BER"])
for r in rd(ROOT / "results" / "week3" / "yatharth" / "e7_summary.csv"):
    if any(k in r["attack"] for k in ("none", "mp3", "resample", "trim", "noise")):
        print("E7", r["attack"], "BER mean", r["BER_mean"], "BER0 clips", r["n_with_BER0"], "of", r["n"])
for r in rd(ROOT / "results" / "week3" / "yatharth" / "e9_results.csv"):
    if str(r.get("fraction")) == "0.63":
        print("E9", r["clip"], "parityV", r.get("parity_cramersV"), "magic stego", r.get("magic_read_stego_true_step"), "cover", r.get("magic_read_cover_true_step"))
