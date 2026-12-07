"""Figure 3.2: development process. EDIT phases to match the report's SDLC model."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
phases = ["Requirements\nand scope", "Design\n(layers, frozen\ninterfaces)", "Implementation\n(own layer + stubs)",
          "Integration\nday", "Testing\n(T1 to T16)", "Experiments\n(E1 to E9)", "Report and\nreview"]
fig, ax = plt.subplots(figsize=(12, 2.6))
w, gap = 1.5, 0.25
for i, p in enumerate(phases):
    x = i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, 0), w, 1, boxstyle="round,pad=0.03", fc="#e8eef7", ec="k"))
    ax.text(x + w / 2, 0.5, p, ha="center", va="center", fontsize=8)
    if i < len(phases) - 1:
        ax.annotate("", xy=(x + w + gap, 0.5), xytext=(x + w, 0.5), arrowprops=dict(arrowstyle="->"))
ax.annotate("", xy=(0.5, -0.12), xytext=(len(phases) * (w + gap) - gap - 0.5, -0.12),
            arrowprops=dict(arrowstyle="->", ls="--", color="gray", connectionstyle="arc3,rad=0"))
ax.text(len(phases) * (w + gap) / 2, -0.3, "feedback: supervisor review and ring code review", ha="center", fontsize=8, color="gray")
ax.set_xlim(-0.2, len(phases) * (w + gap)); ax.set_ylim(-0.5, 1.2); ax.axis("off")
out = ROOT / "report" / "figures" / "fig_3_2_sdlc.png"
fig.savefig(out, dpi=200, bbox_inches="tight")
print("saved", out)
