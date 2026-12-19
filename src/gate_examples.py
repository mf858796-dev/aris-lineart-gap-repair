"""Select the first eligible radius-four examples and render actual magnified edits."""

import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

from analyze_extension import read
from benchmark import ROOT, corrupt, render
from extension import OUT
from prepare_extension import extension_records
from repair import bridge_pixels

INK = "#243443"
RED = "#be421c"
GREEN = "#00796b"


def select():
    rows = {
        (r["key_id"], r["gaps"], r["method"]): r
        for r in read()
        if r["domain"] == "QuickDraw"
        and r["radius"] == 4
        and r["method"] in ("pair5", "image5")
    }
    for gaps in (1, 3):
        for key in sorted({k for k, n, m in rows if n == gaps}):
            pair = rows[key, gaps, "pair5"]
            whole = rows[key, gaps, "image5"]
            if gaps == 1:
                ok = pair["tp"] == 1 and pair["fp"] == 0 and whole["fp"] > 0
            else:
                ok = whole["tp"] == 3 and pair["tp"] < 3 and whole["fp"] == 0
            if ok:
                extra = next(
                    p for p in whole["predictions"] if p not in pair["predictions"]
                )
                yield key, gaps, pair, whole, extra
                break


def draw():
    records = {r["key_id"]: r for r in extension_records()[1]}
    fig, axes = plt.subplots(2, 5, figsize=(7.0, 2.98))
    titles = ["Full input", "Reference", "Input crop", "Pair gate", "Image gate"]
    details = []
    for i, (key, gaps, pair, whole, extra) in enumerate(select()):
        clean = render(records[key])
        observed, _, centers = corrupt(clean, 4, 0, key)
        if gaps == 1:
            yy, xx = np.ogrid[:256, :256]
            y, x = centers[0]
            observed = clean & ((yy - y) ** 2 + (xx - x) ** 2 > 16)
        y, x = np.mean(extra, axis=0)
        score = whole["scores"][whole["predictions"].index(extra)]
        details.append(dict(key_id=key, gaps=gaps, highlight_yx=extra, score=score))
        out = OUT / f"example_{gaps}.png"
        Image.fromarray((~observed).astype(np.uint8) * 255).save(out)
        for j, ax in enumerate(axes[i]):
            if i == 0:
                ax.set_title(titles[j], fontsize=9, weight="bold", color=INK, pad=5)
            src = clean if j == 1 else observed
            yy, xx = np.where(src)
            ax.scatter(
                xx,
                yy,
                marker="s",
                s=0.21 if j == 0 else 6,
                linewidths=0,
                c=INK,
                rasterized=True,
            )
            if j >= 3:
                row = pair if j == 3 else whole
                for pred in row["predictions"]:
                    rr, cc = bridge_pixels(*pred)
                    ax.plot(
                        cc,
                        rr,
                        lw=2.85,
                        color=GREEN if pred in row["targets"] else RED,
                        solid_capstyle="round",
                    )
            if j == 0:
                ax.add_patch(
                    Rectangle((x - 21, y - 21), 42, 42, ec="#1167a0", lw=1.5, fc="none")
                )
                ax.set(xlim=(-3, 258), ylim=(258, -3))
                ax.set_ylabel(
                    "One gap" if i == 0 else "Three gaps",
                    fontsize=8.5,
                    color=INK,
                    weight="bold",
                )
            else:
                ax.set(xlim=(x - 21, x + 21), ylim=(y + 21, y - 21))
            if j == 4:
                ax.text(
                    0.04,
                    0.88,
                    f"q = {score:.3f}",
                    transform=ax.transAxes,
                    fontsize=7.6,
                    color=RED if gaps == 1 else GREEN,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.5),
                )
            ax.set_aspect("equal")
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_color("#c8d2db")
                spine.set_linewidth(0.6)
    fig.subplots_adjust(
        left=0.036, right=0.997, top=0.902, bottom=0.01, wspace=0.055, hspace=0.06
    )
    fig.savefig(
        ROOT / "figures/gate_examples.pdf", dpi=360, bbox_inches="tight", pad_inches=0.03
    )
    fig.savefig(
        ROOT / "figures/gate_examples.png", dpi=200, bbox_inches="tight", pad_inches=0.03
    )
    (OUT / "illustrations.json").write_bytes(json.dumps(details, indent=2).encode())
    plt.close(fig)


if __name__ == "__main__":
    draw()
