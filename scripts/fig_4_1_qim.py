"""Figure 4.1: QIM with step D. Bit 0 -> even multiples of D, bit 1 -> odd multiples.
Run: py -3.14 scripts/fig_4_1_qim.py --step 6
"""
import argparse
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

ap = argparse.ArgumentParser()
ap.add_argument("--step", type=float, default=a.DELTA)
D = ap.parse_args().step

c = 1.3 * D                                   # example original coefficient
v = c / D
q = np.rint(v)
fig, ax = plt.subplots(figsize=(9, 3.2))
for k in range(-1, 5):
    bit = k % 2
    ax.plot(k * D, 0, "o" if bit == 0 else "s", color="tab:blue" if bit == 0 else "tab:red", ms=10)
    ax.text(k * D, -0.35, f"{k}D", ha="center", fontsize=9)
ax.plot([], [], "o", color="tab:blue", label="bit 0 (even multiples of D)")
ax.plot([], [], "s", color="tab:red", label="bit 1 (odd multiples of D)")
ax.axvline(c, color="k", ls=":")
ax.text(c, 0.55, f"original c = {c:.2f}", ha="center", fontsize=9)
for bit in (0, 1):
    qq = q if (q % 2) == bit else q + (1 if v >= q else -1)
    ax.annotate("", xy=(qq * D, 0.12), xytext=(c, 0.12),
                arrowprops=dict(arrowstyle="->", color="tab:blue" if bit == 0 else "tab:red"))
    ax.text((qq * D + c) / 2, 0.2 + 0.18 * bit, f"embed {bit}", ha="center", fontsize=8,
            color="tab:blue" if bit == 0 else "tab:red")
ax.axvspan(c - D / 2, c + D / 2, alpha=0.08)
ax.text(c, -0.7, "decision margin D/2 each side of a lattice point", ha="center", fontsize=8)
ax.set_xlim(-1.5 * D, 4.5 * D); ax.set_ylim(-0.9, 0.9)
ax.set_yticks([]); ax.set_xlabel(f"DCT coefficient value (step D = {D:g})")
ax.set_title("QIM embedding: move c to the nearest lattice point of the bit's parity")
ax.legend(loc="upper right", fontsize=8, frameon=False)
fig.tight_layout()
out = ROOT / "report" / "figures" / "fig_4_1_qim.png"
fig.savefig(out, dpi=200)
print("saved", out)
