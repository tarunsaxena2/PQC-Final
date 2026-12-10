r"""Draw Figure 3.6 (key hierarchy) and the authentication diagram for 6.12a. Black and white, no data needed.

    python tools\make_diagrams.py
Writes report\figures\vaibhav_fig_3_6_key_hierarchy.png and vaibhav_fig_6_12a_authentication.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

FIGS = Path(__file__).resolve().parents[1] / "report" / "figures"


def box(ax, x, y, w, h, text, dashed=False, bold=False, size=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc="white", ec="black",
                                lw=1.6 if bold else 1.1, ls="--" if dashed else "-"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, fontweight="bold" if bold else "normal")


def arrow(ax, x1, y1, x2, y2, text=None, dashed=False):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color="black", lw=1.1, ls="--" if dashed else "-"))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, text, ha="center", fontsize=7.5)


def fig_key_hierarchy():
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.4)
    ax.axis("off")
    box(ax, 0.2, 4.7, 3.4, 1.0, "ML-KEM shared secret ss\n(32 bytes, from decapsulation)", bold=True)
    box(ax, 0.2, 2.9, 3.4, 1.0, "optional: K_QKD (16 bytes)\nsimulated-QKD key file\n(mode hybrid-qkdsim, ss || K_QKD)", dashed=True, size=8)
    box(ax, 0.2, 1.1, 3.4, 1.2, "optional: X25519 secret\ncombined with ss by HKDF\n(mode hybrid-x25519)", dashed=True, size=8)
    box(ax, 4.9, 2.6, 2.6, 1.6, "HKDF-SHA256\ninfo = \"pqc-stego-v1\"\noutput 64 bytes", bold=True)
    for y in (5.2, 3.4, 1.7):
        arrow(ax, 3.6, y, 4.9, 3.4)
    box(ax, 8.9, 4.9, 2.9, 1.0, "K_AES: bytes 0-15 (16 B)\nAES-128 body encryption", size=8.5)
    box(ax, 8.9, 3.15, 2.9, 1.0, "K_perm: bytes 16-31 (16 B)\nkeyed permutation of positions", size=8.5)
    box(ax, 8.9, 1.4, 2.9, 1.0, "K_MAC: bytes 32-63 (32 B)\nHMAC-SHA256 (encrypt-then-MAC)", size=8.5)
    for y in (5.4, 3.65, 1.9):
        arrow(ax, 7.5, 3.4, 8.9, y)
    ax.text(6.0, 0.3, "Dashed boxes are optional inputs. Key exchange alone does not authenticate the receiver.", ha="center", fontsize=8)
    fig.tight_layout()
    p = FIGS / "vaibhav_fig_3_6_key_hierarchy.png"
    fig.savefig(p, dpi=200)
    plt.close(fig)
    return p


def fig_authentication():
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7)
    ax.axis("off")
    for x, name in ((0.2, "Receiver"), (5.0, "Attacker (active)"), (9.8, "Sender")):
        box(ax, x, 6.0, 3.0, 0.7, name, bold=True)
        ax.plot([x + 1.5, x + 1.5], [0.4, 6.0], color="gray", lw=0.8, ls=":", zorder=0)
    box(ax, 0.2, 4.6, 3.0, 1.1, "1. creates ML-KEM key pair\n(ek, dk) and ML-DSA key pair\n(verification key vk)", size=8)
    box(ax, 0.2, 3.1, 3.0, 1.1, "2. signs ek with ML-DSA-65\nsignature on level + hash(ek)", size=8)
    arrow(ax, 3.2, 3.6, 9.8, 3.6, "3. ek + signature sent (untrusted channel)")
    box(ax, 5.0, 2.0, 3.0, 1.1, "4. swaps in his own ek'\nkeeps the receiver's signature", size=8, dashed=True)
    box(ax, 9.8, 4.6, 3.0, 1.1, "vk fingerprint compared over\na trusted channel (once)", size=8)
    arrow(ax, 3.2, 5.1, 9.8, 5.1, "vk fingerprint (trusted channel)", dashed=True)
    box(ax, 9.8, 2.0, 3.0, 1.1, "5. verify(vk, ek', signature)\nresult: REJECTED", size=8, bold=True)
    box(ax, 9.8, 0.5, 3.0, 1.0, "genuine ek: verify = accepted\nthen encapsulate to ek", size=8)
    arrow(ax, 8.0, 2.5, 9.8, 2.5)
    fig.tight_layout()
    p = FIGS / "vaibhav_fig_6_12a_authentication.png"
    fig.savefig(p, dpi=200)
    plt.close(fig)
    return p


def main():
    FIGS.mkdir(parents=True, exist_ok=True)
    for p in (fig_key_hierarchy(), fig_authentication()):
        print("wrote", p.relative_to(FIGS.parents[1]))


if __name__ == "__main__":
    main()
