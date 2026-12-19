import csv
import json
import platform
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
NAMES = {
    "none": "No repair",
    "closing": "Oriented closing",
    "distance": "Distance greedy",
    "tangent": "Tangent greedy",
    "matching": "Global matching",
    "mutual": "Mutual best",
    "conservative": "Conservative (CER)",
    "no_margin": "CER w/o margin",
    "no_obstacle": "CER w/o obstacle/contact",
}
ORDER = list(NAMES)


def read_rows():
    result = []
    for p in sorted((ROOT / "results").glob("test_group*.csv")):
        for r in csv.DictReader(p.open()):
            for k in [
                "radius",
                "seed",
                "tp",
                "fp",
                "fn",
                "targets",
                "predictions",
                "pixel_intersection",
                "pixel_prediction",
                "pixel_reference",
                "cc_error",
                "added_pixels",
                "off_reference_pixels",
                "changed_image",
                "component_changed",
            ]:
                r[k] = int(r[k])
            r["runtime_ms"] = float(r["runtime_ms"])
            result.append(r)
    return result


def summary(rows):
    t = sum(r["tp"] for r in rows)
    f = sum(r["fp"] for r in rows)
    n = sum(r["fn"] for r in rows)
    added = sum(r["added_pixels"] for r in rows)
    observed = sum(r["pixel_prediction"] - r["added_pixels"] for r in rows)
    correct_added = sum(r["pixel_intersection"] for r in rows) - observed
    removed = sum(r["pixel_reference"] for r in rows) - observed
    return {
        "n": len(rows),
        "tp": t,
        "fp": f,
        "fn": n,
        "precision": t / max(1, t + f),
        "recall": t / max(1, t + n),
        "f1": 2 * t / max(1, 2 * t + f + n),
        "fp_per_image": f / max(1, len(rows)),
        "cc_error": np.mean([r["cc_error"] for r in rows]) if rows else 0.0,
        "changed_fraction": np.mean([r["changed_image"] for r in rows]) if rows else 0.0,
        "off_reference_pixels": np.mean([r["off_reference_pixels"] for r in rows])
        if rows
        else 0.0,
        "pixel_f1": 2
        * sum(r["pixel_intersection"] for r in rows)
        / max(1, sum(r["pixel_prediction"] + r["pixel_reference"] for r in rows)),
        "repair_pixel_precision": correct_added / max(1, added),
        "repair_pixel_recall": correct_added / max(1, removed),
        "median_ms": float(np.median([r["runtime_ms"] for r in rows])) if rows else 0.0,
    }


def bootstrap(rows, a, b, reps=2000):
    ids = sorted({r["key_id"] for r in rows})
    index = {x: i for i, x in enumerate(ids)}
    arrays = {m: np.zeros((len(ids), 3), int) for m in (a, b)}
    for r in rows:
        if r["method"] in arrays:
            arrays[r["method"]][index[r["key_id"]]] += np.array([r["tp"], r["fp"], r["fn"]])
    rng = np.random.default_rng(726)
    diff = []
    for _ in range(reps):
        sample = rng.integers(0, len(ids), len(ids))
        vals = []
        for m in (a, b):
            t, f, n = arrays[m][sample].sum(axis=0)
            vals.append(2 * t / max(1, 2 * t + f + n))
        diff.append(vals[0] - vals[1])
    return {
        "comparison": a + " minus " + b,
        "repetitions": reps,
        "cluster": "source drawing; all severities and seeds stay together",
        "seed": 726,
        "ci95_f1_difference": np.quantile(diff, [0.025, 0.975]).tolist(),
    }


def fmt(x):
    return f"{100 * x:.2f}"


if __name__ == "__main__":
    rows = read_rows()
    damaged = [r for r in rows if r["radius"] > 0]
    intact = [r for r in rows if r["radius"] == 0]
    sums = {m: summary([r for r in damaged if r["method"] == m]) for m in ORDER}
    controls = {m: summary([r for r in intact if r["method"] == m]) for m in ORDER}
    ids = {r["key_id"] for r in rows}
    assert len(ids) == 300
    for m in ORDER:
        assert sums[m]["n"] == 2700 and controls[m]["n"] == 300, (m, sums[m]["n"])
    cis = [
        bootstrap(damaged, "conservative", m)
        for m in ["distance", "tangent", "mutual", "no_margin", "no_obstacle"]
    ]
    result = {
        "damaged": sums,
        "intact": controls,
        "bootstrap": cis,
        "source_count": len(ids),
        "damaged_cases_per_method": 2700,
        "intact_cases_per_method": 300,
        "per_radius": {
            str(rad): {
                m: summary([r for r in damaged if r["method"] == m and r["radius"] == rad])
                for m in ORDER
            }
            for rad in [2, 4, 6]
        },
        "per_category": {
            cat: {
                m: summary(
                    [r for r in damaged if r["method"] == m and r["category"] == cat]
                )
                for m in ORDER
            }
            for cat in sorted({r["category"] for r in rows})
        },
    }
    # Verify corruption metadata and targets agree across methods despite different configurations.
    obs = {}
    for r in rows:
        key = (r["key_id"], r["radius"], r["seed"])
        v = (r["targets"], r["target_pairs"], r["corruption_audit"])
        if key in obs:
            assert obs[key] == v, "Method-dependent corruption detected"
        obs[key] = v
    audits = [json.loads(v[2]) for k, v in obs.items() if k[1] > 0]
    result["corruption_totals"] = {
        key: sum(a.get(key, 0) for a in audits) for key in audits[0]
    }
    result["zero_target_damaged_cases"] = sum(v[0] == 0 for k, v in obs.items() if k[1] > 0)
    result["hardware"] = {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "execution": "6 CPU worker processes; no training or GPU inference",
    }
    (ROOT / "results/summary.json").write_text(json.dumps(result, indent=2))
    lines = [
        "\\begin{tabular}{lrrrrrr}",
        "\\toprule",
        "Method & P & R & F1 & FP/img & Pixel F1 & Intact edit \\\\",
        "\\midrule",
    ]
    for m in ORDER:
        s = sums[m]
        p = "--" if m == "none" else fmt(s["precision"])
        lines.append(
            f"{NAMES[m].replace('w/o', 'w/o')} & {p} & {fmt(s['recall'])} & {fmt(s['f1'])} & {s['fp_per_image']:.3f} & {fmt(s['pixel_f1'])} & {fmt(controls[m]['changed_fraction'])} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    (ROOT / "paper/table_main.tex").write_text("\n".join(lines))
    lines = [
        "\\begin{tabular}{lrrr}",
        "\\toprule",
        "Method & Radius 2 & Radius 4 & Radius 6 \\\\",
        "\\midrule",
    ]
    for m in (
        "distance",
        "tangent",
        "mutual",
        "conservative",
        "no_margin",
        "no_obstacle",
    ):
        lines.append(
            NAMES[m]
            + " & "
            + " & ".join(fmt(result["per_radius"][str(rad)][m]["f1"]) for rad in [2, 4, 6])
            + " \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    (ROOT / "paper/table_severity.tex").write_text("\n".join(lines))
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    for m in ("distance", "tangent", "conservative"):
        ax.plot(
            [2, 4, 6],
            [100 * result["per_radius"][str(rad)][m]["f1"] for rad in [2, 4, 6]],
            {"distance": "-o", "tangent": "-s", "conservative": "-^"}[m],
            color={"distance": "#526172", "tangent": "#ac501f", "conservative": "#00756c"}[
                m
            ],
            ms=4,
            label=NAMES[m],
        )
    ax.set(xlabel="Deletion radius (pixels)", ylabel="Exact-pair F1 (%)", xticks=[2, 4, 6])
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.2)
    ax.legend(fontsize=7, frameon=False, loc="center left")
    fig.tight_layout()
    fig.savefig(ROOT / "figures/severity.pdf")
    plt.close(fig)
    print(
        json.dumps(
            {
                "damaged": sums,
                "intact": controls,
                "bootstrap": cis,
                "corruption_totals": result["corruption_totals"],
            },
            indent=2,
        )
    )
