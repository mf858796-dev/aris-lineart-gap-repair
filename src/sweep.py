import collections
import csv
import json
import subprocess
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Recompute the descriptive sweep or redraw its stored results."
    )
    parser.add_argument("--plot-only", action="store_true")
    args = parser.parse_args()
    selection = json.loads((ROOT / "configs/selection.json").read_text())
    base = json.loads((ROOT / selection["conservative"]["config"]).read_text())
    results = []
    for i, tau in enumerate(np.linspace(0, 0.8, 9)):
        cfg = dict(base, threshold=float(tau))
        cp = ROOT / "configs" / f"sweep_{i}.json"
        out = ROOT / "results" / f"sweep_{i}.csv"
        if not args.plot_only:
            cp.write_text(json.dumps(cfg, indent=2))
            cmd = [
                sys.executable,
                str(ROOT / "src/benchmark.py"),
                "--split",
                "test",
                "--workers",
                "6",
                "--config",
                cp.relative_to(ROOT).as_posix(),
                "--output",
                out.relative_to(ROOT).as_posix(),
                "--radii",
                "4",
                "--seeds",
                "0",
                "--methods",
                "tangent,mutual,conservative",
            ]
            with out.with_suffix(".log").open("w") as f:
                subprocess.run(
                    cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, check=True
                )
        group = collections.defaultdict(lambda: np.zeros(3, int))
        for r in csv.DictReader(out.open()):
            group[r["method"]] += np.array([int(r[x]) for x in ["tp", "fp", "fn"]])
        for m, (t, f, n) in group.items():
            results.append(
                {
                    "method": m,
                    "threshold": float(tau),
                    "tp": int(t),
                    "fp": int(f),
                    "fn": int(n),
                    "precision": float(t / max(1, t + f)),
                    "recall": float(t / max(1, t + n)),
                }
            )
        print("Threshold", tau, "done", flush=True)
    summary = {
        "protocol": "held-out descriptive operating-point sweep, common geometry; radius4 seed0, 300 sources; no test-selected headline settings",
        "fixed_geometry": base,
        "points": results,
        "precision_at_recall_80": {},
    }
    plt.rcParams.update({"font.size": 9, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    for m, name in [
        ("tangent", "Tangent greedy"),
        ("mutual", "Mutual best"),
        ("conservative", "CER"),
    ]:
        pts = sorted([r for r in results if r["method"] == m], key=lambda p: p["recall"])
        x = [r["recall"] for r in pts]
        y = [r["precision"] for r in pts]
        if min(x) <= 0.8 <= max(x):
            summary["precision_at_recall_80"][m] = float(np.interp(0.8, x, y))
        colors = {"tangent": "#ac501f", "mutual": "#526172", "conservative": "#00756c"}
        ax.plot(
            np.array(x[1:]) * 100,
            np.array(y[1:]) * 100,
            {"tangent": "-s", "mutual": "--.", "conservative": "-^"}[m],
            ms=4,
            color=colors[m],
            label=name,
        )
    ax.set_xlim(68, 98)
    ax.set_ylim(88, 99)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set(xlabel="Exact-pair recall (%)", ylabel="Exact-pair precision (%)")
    ax.grid(alpha=0.2)
    ax.legend(fontsize=7, frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(ROOT / "figures/operating_points.pdf")
    (ROOT / "results/operating_points.json").write_text(json.dumps(summary, indent=2))
