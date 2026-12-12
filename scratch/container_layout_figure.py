import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import container as c

ct = c.CT_LEN
header = [("magic", "4 B", 1.3, "", "0.95"),
          ("version", "1 B", 1.0, "", "0.80"),
          ("level", "1 B", 1.0, "", "0.95"),
          ("mode byte", "1 B", 1.3, "//", "0.80"),
          ("KEM ciphertext", f"{ct[1]} / {ct[2]} / {ct[3]} B", 4.2, "", "0.95"),
          ("body_len", "4 B", 1.4, "", "0.80")]
body = [("IV", "16 B", 1.6, "", "0.95"),
        ("ciphertext (AES-128-CBC)", "16 x (n//16 + 1) B", 6.0, "xx", "0.80"),
        ("HMAC tag", "32 B", 2.6, "", "0.95")]


def draw_row(ax, y, items, h=0.9):
    x = 0.0
    for name, size, w, hatch, shade in items:
        ax.add_patch(Rectangle((x, y), w, h, facecolor=shade, edgecolor="black", hatch=hatch, linewidth=1.2))
        ax.text(x + w / 2, y + h * 0.66, name, ha="center", va="center", fontsize=9)
        ax.text(x + w / 2, y + h * 0.28, size, ha="center", va="center", fontsize=8, style="italic")
        x += w


ov = [c.body_length(n) - n for n in range(64)]
notes = [
    "mode byte: bits 0-3 = key mode (0 pqc, 1 hybrid-x25519, 2 hybrid-qkdsim), bit 4 = AES-GCM",
    f"hybrid-x25519 (ML-KEM-768 only): KEM field = {ct[2]} B ciphertext + {c.X25519_PK_LEN} B X25519 key = {c.ct_len(2, c.MODE_HYBRID_X25519)} B",
    f"ML-KEM-768 header = {c.header_len(2, c.MODE_PQC)} B ({c.header_len(2, c.MODE_HYBRID_X25519)} B in hybrid-x25519); CBC body overhead = {min(ov)} to {max(ov)} B",
    "Tag = HMAC-SHA256(K_MAC, header || IV || ciphertext): the header is authenticated, not encrypted",
    "GCM option: nonce 12 B + ciphertext + tag 16 B, header used as associated data. Not drawn to scale.",
]

fig, ax = plt.subplots(figsize=(11, 5.2))
ax.set_xlim(-0.3, 10.5)
ax.set_ylim(-2.6, 4.2)
ax.axis("off")
ax.text(0, 3.55, "Header: fixed positions, embedded first (read by the receiver before decapsulation)",
        fontsize=10, fontweight="bold")
draw_row(ax, 2.5, header)
ax.text(0, 1.75, "Body: keyed-permuted positions (order set by K_perm)", fontsize=10, fontweight="bold")
draw_row(ax, 0.6, body)
for i, line in enumerate(notes):
    ax.text(0, -0.2 - 0.5 * i, line, fontsize=8.5)

out = ROOT / "report" / "figures"
out.mkdir(parents=True, exist_ok=True)
fig.savefig(out / "container_layout.png", dpi=300, bbox_inches="tight")
fig.savefig(out / "container_layout.svg", bbox_inches="tight")
print("saved", out / "container_layout.png")