import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
N = {
    "none": "No repair",
    "closing": "Oriented closing",
    "distance": "Distance greedy",
    "tangent": "Tangent greedy",
    "matching": "Global matching",
    "mutual": "Mutual best",
    "conservative": "CER",
    "no_margin": "CER w/o margin",
    "no_obstacle": "CER w/o obstacle/contact",
}


def table(name, cols, header, rows):
    lines = [
        "\\begin{tabular}{" + cols + "}",
        "\\toprule",
        header + " \\\\",
        "\\midrule",
    ]
    lines += [" & ".join(str(x) for x in row) + " \\\\" for row in rows]
    lines += ["\\bottomrule", "\\end{tabular}"]
    (ROOT / "paper" / name).write_text("\n".join(lines))


if __name__ == "__main__":
    s = json.loads((ROOT / "results/summary.json").read_text())
    sel = json.loads((ROOT / "configs/selection.json").read_text())
    cats = list(s["per_category"])
    configs = {
        m: json.loads((ROOT / entry["config"]).read_text()) for m, entry in sel.items()
    }
    table(
        "table_category.tex",
        "l" + "r" * 5,
        "Method & " + " & ".join(c.title() for c in cats),
        [[N[m]] + [f"{100 * s['per_category'][c][m]['f1']:.2f}" for c in cats] for m in N],
    )
    table(
        "table_geometry.tex",
        "lrrrrr",
        "Method & Repair P & Repair R & Off-ref/img & CC error & ms",
        [
            [
                N[m],
                f"{100 * s['damaged'][m]['repair_pixel_precision']:.2f}",
                f"{100 * s['damaged'][m]['repair_pixel_recall']:.2f}",
                f"{s['damaged'][m]['off_reference_pixels']:.2f}",
                f"{s['damaged'][m]['cc_error']:.3f}",
                f"{s['damaged'][m]['median_ms']:.2f}",
            ]
            for m in N
        ],
    )
    table(
        "table_ci.tex",
        "lrr",
        "CER minus & Lower & Upper",
        [
            [N[x["comparison"].split(" minus ")[1]]]
            + [f"{100 * v:.3f}" for v in x["ci95_f1_difference"]]
            for x in s["bootstrap"]
        ],
    )
    table(
        "table_params.tex",
        "lrrrr",
        "Method & D & Threshold & Margin & Close radius",
        [
            [
                N[m],
                configs[m]["max_distance"] if m != "closing" else "--",
                configs[m]["threshold"] if m not in ("closing", "distance") else "--",
                configs[m]["margin"] if m == "conservative" else "--",
                configs[m]["closing_radius"] if m == "closing" else "--",
            ]
            for m in [
                "closing",
                "distance",
                "tangent",
                "matching",
                "mutual",
                "conservative",
            ]
        ],
    )
    g = json.loads((ROOT / "results/development_grid.json").read_text())
    table(
        "table_grid.tex",
        "lrrrr",
        "Configuration & Distance & Tangent & Mutual & CER",
        [
            [x["config"].replace("_", "\\_").replace(".json", "")]
            + [
                f"{100 * x['scores'][m]:.2f}"
                for m in ["distance", "tangent", "mutual", "conservative"]
            ]
            for x in g
        ],
    )
