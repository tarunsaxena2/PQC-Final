"""Figure for section 6.12a (Week 5): sender authentication with ML-DSA and key pinning.

    python tools/make_v8_figure.py
Writes report/figures/vaibhav_fig_6_12a_v8_sender_auth.png. Black and white safe (shapes and labels, not colour alone).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures" / "vaibhav_fig_6_12a_v8_sender_auth.png"


def box(ax, x, y, w, h, text, fc="#ffffff", ec="#1f3a5f", lw=1.4, fs=9, bold=False, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=lw, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, p, q, text="", dy=0.12, ls="-", rad=0.0, fs=8):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=12, lw=1.3, ls=ls, color="#222222",
                                 connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + dy, text, ha="center", fontsize=fs)


def main():
    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.set_xlim(0, 11); ax.set_ylim(0, 6.2); ax.axis("off")
    ax.text(5.5, 5.95, "Sender authentication with ML-DSA and key pinning (Week 5, V8-2)", ha="center", fontsize=12, fontweight="bold")
    # sender
    box(ax, 0.2, 3.9, 2.9, 1.5, "SENDER (Alice)\nlong-term ML-DSA-65\nsigning key\n(passphrase-protected file)", fc="#eaf0fa", bold=True)
    box(ax, 0.2, 2.1, 2.9, 1.3, "1. Encapsulate to the receiver's ek\n2. Derive keys (AES-256, K_perm ...)\n3. Sign header + nonce\n    + hash(receiver ek)", fs=8.5)
    arrow(ax, (1.65, 3.9), (1.65, 3.4))
    # container
    box(ax, 4.0, 3.9, 3.0, 1.5, "STEGO AUDIO (container v2)\nheader: mode byte + KEM ct (public)\nsignature field (3,309 B)\nbody: AES-256-GCM(file)\ntag covers header + signature", fc="#fff7e6", fs=8.5)
    arrow(ax, (3.1, 2.75), (4.0, 4.4), rad=-0.15)
    ax.text(3.55, 4.55, "embed", fontsize=8, ha="center")
    # receiver
    box(ax, 7.9, 3.9, 2.9, 1.5, "RECEIVER (Bob)\npin store: Alice's verification\nkey, added only after the\nfingerprint was compared", fc="#e9f6ec", bold=True, fs=8.5)
    arrow(ax, (7.0, 4.65), (7.9, 4.65), "extract")
    box(ax, 7.9, 2.1, 2.9, 1.3, "Check order:\n1. signature under the PINNED key\n2. GCM tag (header, signature, body)\n3. only then release the file", fs=8.5)
    arrow(ax, (9.35, 3.9), (9.35, 3.4))
    # trusted channel
    box(ax, 4.0, 2.1, 3.0, 1.3, "Trusted channel (voice, in person)\nAlice reads her key fingerprint\nBob compares it before pinning", fc="#ffffff", ls="--", fs=8.5)
    arrow(ax, (3.1, 2.4), (4.0, 2.6), ls="--")
    arrow(ax, (7.0, 2.6), (7.9, 2.6), ls="--")
    # attacker row
    box(ax, 0.2, 0.2, 5.0, 1.3, "Mallory builds a valid-looking file for Bob\n-> she must sign it with HER key -> Bob's pinned key rejects it\n-> 'sender signature is not valid'", fc="#fdeceb", ec="#9b2d25", fs=8.5)
    box(ax, 5.6, 0.2, 5.2, 1.3, "Mallory sends Bob her own key as 'Alice's'\n-> fingerprint differs from the pin -> hard failure\n-> 'sender key does not match the pinned key'", fc="#fdeceb", ec="#9b2d25", fs=8.5)
    ax.text(5.5, 1.72, "Attacks that fail", ha="center", fontsize=9, fontweight="bold", color="#9b2d25")
    fig.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=200)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
