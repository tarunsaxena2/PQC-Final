"""Figure 3.6 (v2): key hierarchy of the key layer. Run: python tools/make_v2_key_figure.py
Writes report/figures/vaibhav_fig_3_6_key_hierarchy_v2.png (shapes and labels, readable in black and white)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parents[1] / "report" / "figures" / "vaibhav_fig_3_6_key_hierarchy_v2.png"


def box(ax, x, y, w, h, text, fc="#ffffff", ec="#1f3a5f", fs=8.6, bold=False, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.3, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal")


def arrow(ax, p, q, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, lw=1.2, ls=ls, color="#222222"))


fig, ax = plt.subplots(figsize=(11.5, 6.6))
ax.set_xlim(0, 11.5); ax.set_ylim(0, 6.6); ax.axis("off")
ax.text(5.75, 6.35, "Figure 3.6: key hierarchy of the key layer (key schedule v2)", ha="center", fontsize=12, fontweight="bold")
# sources
box(ax, 0.2, 4.5, 2.3, 1.1, "ML-KEM (liboqs)\nEncaps / Decaps\nss_pq: 32 B", fc="#eaf0fa", bold=True)
box(ax, 0.2, 3.1, 2.3, 1.0, "X25519\n(hybrid-x25519 only)\nss_x: 32 B", fc="#eaf0fa")
box(ax, 0.2, 1.8, 2.3, 1.0, "Simulated QKD key file\n(hybrid-qkdsim only)\nK_QKD: simulation", fc="#fff7e6", ls="--")
box(ax, 3.1, 3.55, 2.3, 1.3, "Combiner\nHKDF(ss_pq | ss_x)\n-> ss: 32 B\n(pqc: ss = ss_pq)", fc="#ffffff")
arrow(ax, (2.5, 5.0), (3.1, 4.5)); arrow(ax, (2.5, 3.6), (3.1, 4.0))
# HKDF
box(ax, 6.0, 3.3, 2.1, 1.8, "HKDF-SHA256\nExtract once, then\nExpand per label\ncontext = version,\nlevel, mode, key size", fc="#e9f6ec", bold=True, fs=8.4)
arrow(ax, (5.4, 4.2), (6.0, 4.2))
arrow(ax, (2.5, 2.3), (6.0, 3.6), ls="--")
ax.text(4.9, 2.55, "ss | K_QKD (input)", fontsize=8, ha="center")
# keys
ys = [5.2, 4.45, 3.7, 2.95, 2.2]
keys = [("K_AES  32 B (16 B option)", "AES-256-GCM sealed block"),
        ("K_perm  16 B", "keyed permutation of the body"),
        ("K_MAC  32 B", "only CBC + HMAC option"),
        ("K_hdr  16 B", "reserved: header positions (not used yet)"),
        ("K_sync  16 B", "reserved: sync marker (not implemented)")]
for y, (k, use) in zip(ys, keys):
    box(ax, 8.7, y - 0.28, 2.6, 0.6, f"{k}\n-> {use}", fc="#ffffff", fs=8)
    arrow(ax, (8.1, 4.2), (8.7, y))
# signing key
box(ax, 3.1, 0.35, 5.0, 1.15, "ML-DSA-65 signing key (sender, long term)\nNOT derived from ss. Stored in .sigsk.enc (scrypt + AES-GCM).\nSignature goes inside the sealed block; the receiver pins the verification key.", fc="#fdeceb", ec="#9b2d25", fs=8.2)
box(ax, 8.7, 0.35, 2.6, 1.15, "Receiver private key dk\n(.dk.enc, scrypt + AES-GCM)\nunlocked by the passphrase", fc="#ffffff", fs=8.2)
ax.text(5.75, 1.62, "Independent keys", fontsize=9, ha="center", fontweight="bold")
fig.tight_layout()
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=200)
print("Saved", OUT)
