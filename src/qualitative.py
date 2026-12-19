"""Deterministically select success/false-bridge/missed-gap panels from held-out CSV."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from analyze import read_rows
from benchmark import load_records, task

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    rows = [
        r
        for r in read_rows()
        if r["method"] == "conservative" and r["radius"] == 4 and r["seed"] == 0
    ]
    rows.sort(key=lambda r: r["key_id"])
    selection = json.loads((ROOT / "configs/selection.json").read_text())
    records = {r["key_id"]: r for r in load_records("test")}
    chosen = []
    for name, condition in [
        ("Success", lambda r: r["tp"] == 3 and r["fp"] == 0),
        ("False bridge", lambda r: r["fp"] > 0),
        ("Missed gap", lambda r: r["fn"] > 0),
    ]:
        r = next(r for r in rows if condition(r))
        chosen.append(
            {
                "label": name,
                "key_id": r["key_id"],
                "category": r["category"],
                "tp": r["tp"],
                "fp": r["fp"],
                "fn": r["fn"],
            }
        )
        for m in ("tangent", "conservative"):
            cfg = json.loads((ROOT / selection[m]["config"]).read_text())
            task((records[r["key_id"]], 4, 0, cfg, [m], True))
    fig, axes = plt.subplots(3, 4, figsize=(7.1, 5.4))
    for i, r in enumerate(chosen):
        folder = ROOT / "results/examples" / f"{r['category']}_{r['key_id']}_r4_s0"
        for j, name in enumerate(["clean", "observed", "tangent", "conservative"]):
            axes[i, j].imshow(Image.open(folder / (name + ".png")), cmap="gray")
            axes[i, j].axis("off")
            if i == 0:
                axes[i, j].set_title(
                    {
                        "clean": "Reference",
                        "observed": "Observed",
                        "tangent": "Tangent greedy",
                        "conservative": "CER",
                    }[name],
                    fontsize=9,
                )
            if j == 0:
                axes[i, j].text(
                    -0.08,
                    0.5,
                    r["label"] + "\n" + r["category"],
                    transform=axes[i, j].transAxes,
                    ha="right",
                    va="center",
                    fontsize=8,
                )
    fig.tight_layout()
    fig.savefig(ROOT / "figures/qualitative.pdf")
    (ROOT / "results/qualitative_selection.json").write_text(
        json.dumps(
            {
                "rule": "deterministic post-hoc illustration: lexicographically first source ID per success/fp/fn condition, radius4 seed0",
                "cases": chosen,
            },
            indent=2,
        )
    )
