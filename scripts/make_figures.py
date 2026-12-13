r"""Draw Figure 3.1 (workflow) and Figure 3.5 (architecture). Black and white, no data needed, matplotlib only.

    python scripts\make_figures.py
Writes report\figures\fig_3_1_workflow.(png|svg) and fig_3_5_architecture.(png|svg).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

FIGS = Path(__file__).resolve().parents[1] / "report" / "figures"


def box(ax, x, y, w, h, text, dashed=False, bold=False, size=8, fc="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec="black",
                                lw=1.6 if bold else 1.0, ls="--" if dashed else "-"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, fontweight="bold" if bold else "normal")


def arrow(ax, x1, y1, x2, y2, text=None, dy=0.12, size=7):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="black", lw=1.0))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, text, ha="center", va="bottom", fontsize=size, style="italic")


def save(fig, name):
    for ext in ("png", "svg"):
        fig.savefig(FIGS / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig_3_1():
    fig, ax = plt.subplots(figsize=(10.4, 5.8))
    ax.set_xlim(0, 16); ax.set_ylim(0, 8); ax.axis("off")
    ax.text(0.1, 7.8, "Receiver (once)", fontsize=8.5, fontweight="bold")
    box(ax, 0.1, 6.4, 3.4, 1.2, "keygen(level)\nek (public)\ndk (private, scrypt file)")
    arrow(ax, 3.5, 7.0, 4.4, 7.0)
    ax.text(3.95, 6.55, "ek shared\nin advance", ha="center", va="top", fontsize=6.5, style="italic")
    ax.text(4.4, 7.8, "Sender", fontsize=8.5, fontweight="bold")
    box(ax, 4.4, 6.4, 3.6, 1.2, "encaps(ek)\nciphertext ct, secret ss\n(+ K_QKD or X25519 if hybrid)")
    arrow(ax, 8.0, 7.0, 8.9, 7.0)
    box(ax, 8.9, 6.4, 3.7, 1.2, "HKDF-SHA256, 64 B\nK_AES 16 | K_perm 16\n| K_MAC 32")
    arrow(ax, 12.6, 7.0, 13.2, 7.0)
    box(ax, 13.2, 6.4, 2.7, 1.2, "AES-128-CBC\n+ HMAC-SHA256\n(encrypt-then-MAC)")
    arrow(ax, 14.55, 6.4, 14.55, 5.55)
    box(ax, 8.9, 4.4, 7.0, 1.15, "Embed in 16-bit WAV (QIM on DCT mid-band, dither)\nheader, fixed positions: magic, version, level, MODE BYTE, ct, length\nbody, K_perm positions: IV + ciphertext + 32 B tag", size=7)
    arrow(ax, 8.9, 4.97, 8.0, 4.97)
    box(ax, 4.4, 4.4, 3.6, 1.15, "stego WAV\n(sent to the receiver)", bold=True)
    ax.plot([0.1, 15.9], [3.8, 3.8], color="black", lw=0.6, ls=":")
    ax.text(0.1, 3.45, "Receiver (each message)", fontsize=8.5, fontweight="bold")
    box(ax, 0.1, 2.05, 3.0, 1.2, "read header\n(mode, level, ct)")
    arrow(ax, 3.1, 2.65, 4.0, 2.65)
    box(ax, 4.0, 2.05, 3.7, 1.2, "decaps(dk, ct) gives ss\n(+ K_QKD from key file\nif the mode uses one)")
    arrow(ax, 7.7, 2.65, 8.6, 2.65)
    box(ax, 8.6, 2.05, 3.4, 1.2, "HKDF: same\nK_AES, K_perm, K_MAC")
    arrow(ax, 12.0, 2.65, 12.9, 2.65)
    box(ax, 12.9, 2.05, 3.0, 1.2, "read body (K_perm);\nverify MAC first,\nthen decrypt")
    arrow(ax, 14.4, 2.05, 14.4, 1.4)
    box(ax, 12.9, 0.25, 3.0, 1.15, "hidden file, or a clean\nerror and no output", bold=True)
    ax.text(0.1, 0.8, "Modes: pqc (default) | hybrid-x25519 | hybrid-qkdsim (K_QKD from a simulated key file: a simulation)", fontsize=7, style="italic")
    save(fig, "fig_3_1_workflow")


def fig_3_5():
    fig, ax = plt.subplots(figsize=(10.4, 7.0))
    ax.set_xlim(0, 16); ax.set_ylim(0, 9.4); ax.axis("off")
    box(ax, 0.2, 8.2, 4.9, 0.9, "CLI: keygen | hide | extract", size=8)
    box(ax, 5.55, 8.2, 4.9, 0.9, "GUI: Benchmark | Keygen | Hide | Extract", size=8)
    box(ax, 10.9, 8.2, 4.9, 0.9, "Benchmark harness (E1 to E9)", size=8)
    box(ax, 0.2, 6.7, 15.6, 1.0, "Tool layer facade:  hide(carrier, file, ek, level, mode)   |   extract(stego, dk)", bold=True, size=8.5)
    for x in (2.65, 8.0, 13.35):
        arrow(ax, x, 8.2, x, 7.7)
    ax.text(3.2, 6.32, "Frozen interfaces, one module per team member", fontsize=7, style="italic")
    box(ax, 0.2, 2.5, 4.9, 3.6, "KEY LAYER\n\nML-KEM back-ends: liboqs\n(headline), pure-Python, OpenSSL\nBB84-sim, X25519 hybrid,\nsimulated-QKD key file\nHKDF-SHA256 gives 64 B\ndk storage (scrypt)", size=7.5)
    box(ax, 5.55, 2.5, 4.9, 3.6, "CONTAINER LAYER (v1)\n\nHeader: magic | version | level |\nMODE BYTE | KEM ciphertext | length\nBody: IV | AES-128-CBC |\nHMAC-SHA256 tag (32 B)\nMAC checked before decrypt\n(AES-GCM is an option)", size=7.5)
    box(ax, 10.9, 2.5, 4.9, 3.6, "AUDIO LAYER\n\nKeyed permutation (K_perm)\nQIM on DCT mid-band, dither\n16-bit PCM WAV I/O\ncapacity check, clipping guard\nSNR / PSNR / BER", size=7.5)
    for x in (2.65, 8.0, 13.35):
        arrow(ax, x, 6.7, x, 6.1)
    arrow(ax, 5.1, 4.3, 5.55, 4.3)
    arrow(ax, 10.45, 4.3, 10.9, 4.3)
    ax.text(5.32, 4.55, "K_AES\nK_MAC", ha="center", fontsize=6, style="italic")
    ax.text(10.67, 4.55, "bits", ha="center", fontsize=6, style="italic")
    ax.annotate("", xy=(13.35, 2.5), xytext=(2.65, 2.5), arrowprops=dict(arrowstyle="-|>", color="black", lw=1.0, ls="--", connectionstyle="arc3,rad=0.22"))
    ax.text(8.0, 1.15, "K_perm (key layer to audio layer)", ha="center", fontsize=7, style="italic")
    box(ax, 0.2, 0.15, 6.4, 0.75, "Results: Excel workbook + JSON (no secrets)", size=7.5, dashed=True)
    box(ax, 9.4, 0.15, 6.4, 0.75, "Files: receiver ek / dk, carrier WAV, stego WAV", size=7.5, dashed=True)
    save(fig, "fig_3_5_architecture")


if __name__ == "__main__":
    FIGS.mkdir(parents=True, exist_ok=True)
    fig_3_1()
    fig_3_5()
    print("written to", FIGS)
