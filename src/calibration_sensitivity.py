"""Post hoc joint bootstrap of the calibration cutoff and paired evaluation sources."""

import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analyze_extension import read
from extension import OUT, ROOT


def run():
    cal = json.loads((OUT / "calibration.json").read_text())
    scores = np.array(list(cal["calibration_maxima"].values()))
    rows = [r for r in read() if r["domain"] == "QuickDraw" and r["method"] == "cer"]
    ids = sorted({r["key_id"] for r in rows})
    index = {k: i for i, k in enumerate(ids)}
    assert len(scores) == 200 and len(ids) == 300
    rng = np.random.default_rng(726)
    # Each row is one independent calibration draw and one paired source draw.
    h = np.sort(rng.choice(scores, (2000, 200)), axis=1)[:, 190]
    draw = rng.integers(0, 300, (2000, 300))
    values = np.zeros((2000, 4))
    values[:, 0] = h
    for threshold in np.unique(h):
        counts = np.zeros((300, 2, 2, 3), dtype=np.int64)
        trigger = np.zeros(300)
        for row in rows:
            idx = index[row["key_id"]]
            keep = [q > threshold for q in row["scores"]]
            if row["gaps"] == 0:
                trigger[idx] = any(keep)
                continue
            for mode, mask in enumerate((keep, [any(keep)] * len(keep))):
                tp = sum(
                    flag and link in row["targets"]
                    for flag, link in zip(mask, row["predictions"], strict=True)
                )
                counts[idx, row["gaps"] // 2, mode] += [
                    tp,
                    sum(mask) - tp,
                    row["gaps"] - tp,
                ]
        hit = h == threshold
        sample = draw[hit]
        values[hit, 1] = 100 * trigger[sample].mean(axis=1)
        t, f, n = np.moveaxis(counts[sample].sum(axis=1), -1, 0)
        f1 = 200 * t / (2 * t + f + n)
        values[hit, 2:] = f1[:, :, 1] - f1[:, :, 0]
    keys = ["cutoff", "intact_trigger_percent", "one_gap_pp", "three_gaps_pp"]
    summary = {
        key: np.quantile(v, [0.025, 0.5, 0.975]).tolist()
        for key, v in zip(keys, values.T, strict=True)
    }
    summary["reversal_count"] = int(((values[:, 2] < 0) & (values[:, 3] > 0)).sum())
    summary["draws"] = len(values)
    np.savetxt(
        OUT / "sensitivity.csv",
        values,
        delimiter=",",
        header=",".join(keys),
        comments="",
        fmt="%.12g",
    )
    (OUT / "sensitivity.json").write_bytes(json.dumps(summary, indent=2).encode())
    print(summary)
    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig, axes = plt.subplots(2, 1, figsize=(3.24, 2.15), sharex=True)
    for ax, i, label, color in zip(
        axes, (2, 3), ("One gap", "Three gaps"), ("#b24519", "#00766b")
    ):
        ax.hist(
            values[:, i],
            bins=np.arange(-13, 33, 1),
            weights=np.full(2000, 0.05),
            color=color,
            edgecolor="white",
            lw=0.35,
        )
        ax.axvline(0, color="#212935", lw=0.9, ls="--")
        ax.spines[["top", "right"]].set_visible(False)
        ax.text(
            0.98,
            0.77,
            label,
            transform=ax.transAxes,
            ha="right",
            weight="bold",
            color=color,
        )
        ax.set_xlim(-13, 32)
    axes[1].set_xlabel("Image minus pair F1 (percentage points)")
    fig.supylabel("Resamples (%)", fontsize=8, x=0.008)
    fig.subplots_adjust(left=0.16, right=0.98, top=0.97, bottom=0.21, hspace=0.15)
    fig.savefig(ROOT / "figures/sensitivity.pdf", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


if __name__ == "__main__":
    run()
