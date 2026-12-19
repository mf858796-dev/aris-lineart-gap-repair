from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
fig, axes = plt.subplots(1, 4, figsize=(7.1, 1.9))
for i, ax in enumerate(axes):
    ax.set(xlim=(0, 1), ylim=(0, 1), aspect="equal")
    ax.axis("off")
    ax.plot([0.05, 0.36], [0.46, 0.46], c="#263645", lw=3)
    ax.plot([0.65, 0.95], [0.46, 0.46], c="#263645", lw=3)
    ax.plot([0.62, 0.84], [0.75, 0.95], c="#263645", lw=3)
    ax.scatter([0.36, 0.65, 0.62], [0.46, 0.46, 0.75], s=18, c="#263645", zorder=4)
    if i in [1, 2]:
        ax.plot([0.36, 0.65], [0.46, 0.46], "--", c="#6a99b6", lw=1.5)
        ax.plot([0.36, 0.62], [0.46, 0.75], "--", c="#d49669", lw=1.5)
    if i == 2:
        ax.text(0.54, 0.78, "reject", color="#a45c3a", fontsize=8)
        ax.text(0.47, 0.32, "keep", color="#29745b", fontsize=8)
    if i == 3:
        ax.plot([0.36, 0.65], [0.46, 0.46], c="#29745b", lw=3)
    ax.set_title(
        [
            "Observed raster",
            "Local proposals",
            "Geometry + margin\n+ obstacle/contact",
            "Editable bridge",
        ][i],
        fontsize=8,
    )
fig.tight_layout()
fig.savefig(ROOT / "figures/method.pdf")
