"""Recompute the gate comparison from link-level predictions and source IDs."""

import csv
import json
from collections import defaultdict

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analyze import fmt
from appendix_tables import table
from extension import DOMAINS, OUT, ROOT

LABELS = {
    "tangent": "Tangent, tuned",
    "matched": "Tangent, matched",
    "cer": "CER",
    "pair1": "Pair 1\\%",
    "image1": "Image 1\\%",
    "pair5": "Pair 5\\%",
    "image5": "Image 5\\%",
    "pair10": "Pair 10\\%",
    "image10": "Image 10\\%",
}


def read():
    with (OUT / "cases.csv").open() as f:
        for row in csv.DictReader(f):
            for field in (
                "radius",
                "gaps",
                "tp",
                "fp",
                "fn",
                "added",
                "off_ref",
                "changed",
            ):
                row[field] = int(row[field])
            for field in ("predictions", "targets", "scores", "centers"):
                row[field] = json.loads(row[field])
            yield row


def aggregate(rows):
    t, f, n, c, p, o = (
        sum(r[k] for r in rows) for k in ("tp", "fp", "fn", "changed", "added", "off_ref")
    )
    return dict(
        n=len(rows),
        tp=t,
        fp=f,
        fn=n,
        precision=t / max(1, t + f),
        recall=t / max(1, t + n),
        f1=2 * t / max(1, 2 * t + f + n),
        edits=c,
        rate=c / len(rows),
        total_added=p,
        off_reference=o,
    )


def contrasts(rows):
    # The two deletion counts share a source draw in every replicate.
    ids = sorted({r["key_id"] for r in rows if r["gaps"]})
    index = {key: i for i, key in enumerate(ids)}
    methods = ["pair5", "image5", "matched", "cer"]
    counts = np.zeros((len(ids), 2, len(methods), 3), dtype=np.int64)
    for r in rows:
        if r["gaps"] and r["method"] in methods:
            counts[index[r["key_id"]], r["gaps"] // 2, methods.index(r["method"])] += [
                r["tp"],
                r["fp"],
                r["fn"],
            ]
    assert np.all(
        counts[:, :, :, 0] + counts[:, :, :, 2] == np.array([3, 9])[None, :, None]
    )
    rng = np.random.default_rng(726)
    # Batch resamples to bound peak memory and preserve shared sampling.
    sums = [counts.sum(axis=0, keepdims=True)]
    for _ in range(20):
        sums.append(counts[rng.integers(len(ids), size=(100, len(ids)))].sum(axis=1))
    t, f, n = np.moveaxis(np.concatenate(sums), -1, 0)
    scores = 200 * t / np.maximum(1, 2 * t + f + n)

    def interval(vec):
        return dict(
            points=float(vec[0]), ci95=np.quantile(vec[1:], [0.025, 0.975]).tolist()
        )

    out = {}
    for k, name in ((0, "image_minus_pair"), (2, "cer_minus_matched")):
        d = scores[:, :, k + 1] - scores[:, :, k]
        out[name] = {
            "one": interval(d[:, 0]),
            "three": interval(d[:, 1]),
            "interaction": interval(d[:, 1] - d[:, 0]),
        }
    return out


def summarize(rows):
    data = {}
    for domain in DOMAINS:
        subset = [r for r in rows if r["domain"] == domain]
        groups = defaultdict(list)
        for row in subset:
            groups[row["method"], row["gaps"]].append(row)
        result = {}
        for method in LABELS:
            entry = {str(k): aggregate(groups[method, k]) for k in (0, 1, 3)}
            intact = {r["key_id"]: r["predictions"] for r in groups[method, 0]}
            for n in (1, 3):
                damaged = groups[method, n]
                entry[str(n)]["persistent_fp"] = sum(
                    link not in r["targets"] and link in intact[r["key_id"]]
                    for r in damaged
                    for link in r["predictions"]
                )
                entry[str(n)]["radii"] = {
                    str(rad): aggregate([r for r in damaged if r["radius"] == rad])
                    for rad in (2, 4, 6)
                }
            result[method] = entry
        data[domain] = dict(methods=result, contrasts_pp=contrasts(subset))
    return data


def tables(data):
    full = []
    main = []
    for domain, section in data.items():
        for method, label in LABELS.items():
            rec = section["methods"][method]
            zero = rec["0"]
            values = [domain, label, zero["edits"], zero["total_added"]]
            for n in ("1", "3"):
                v = rec[n]
                values.extend(
                    [fmt(v["precision"]), fmt(v["recall"]), fmt(v["f1"]), v["fp"]]
                )
            full.append(values)
            if domain == "QuickDraw" and method in (
                "tangent",
                "matched",
                "cer",
                "pair5",
                "image5",
            ):
                main.append([label, fmt(zero["rate"]), zero["total_added"], *values[4:]])
    header = (
        " & $P_1$ & $R_1$ & $F_1^{(1)}$ & FP$_1$ & $P_3$ & $R_3$ & $F_1^{(3)}$ & FP$_3$"
    )
    table("table_gates.tex", "l" + "r" * 10, "Policy & Edit & Pixels" + header, main)
    table(
        "table_all_gates.tex",
        "ll" + "r" * 10,
        "Source & Policy & Edits & Pixels" + header,
        full,
    )
    rows = []
    for domain, section in data.items():
        for kind, label in (
            ("image_minus_pair", "Image $-$ pair"),
            ("cer_minus_matched", "CER $-$ matched"),
        ):
            values = [domain, label]
            for group in ("one", "three", "interaction"):
                v = section["contrasts_pp"][kind][group]
                low, high = v["ci95"]
                values.append(f"{v['points']:.2f} [{low:.2f}, {high:.2f}]")
            rows.append(values)
    table("table_contrasts.tex", "llrrr", "Source & Contrast & One & Three & Change", rows)


def figure(data):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(6.85, 2.12))
    specs = [
        ("QuickDraw", "1", "a   QuickDraw, one gap"),
        ("QuickDraw", "3", "b   QuickDraw, three gaps"),
        ("Feather", "3", "c   Feather, three gaps"),
    ]
    for ax, (domain, n, title) in zip(axes, specs):
        for m, name, col, mark in (
            ("cer", "Ungated CER", "#526172", "o"),
            ("pair5", "Pair gate", "#ac501f", "s"),
            ("image5", "Image gate", "#00756c", "^"),
        ):
            v = data[domain]["methods"][m][n]["radii"]
            ax.plot(
                [2, 4, 6],
                [100 * v[str(r)]["f1"] for r in (2, 4, 6)],
                color=col,
                marker=mark,
                ms=4,
                label=name,
                lw=1.5,
            )
        ax.set(
            xticks=[2, 4, 6],
            ylim=(60, 102),
            yticks=[60, 70, 80, 90, 100],
            xlabel="Deletion radius (px)",
        )
        ax.set_title(title, fontsize=8.4, loc="left", fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.22)
    axes[0].set_ylabel("Pair F1 (%)")
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper center",
        ncol=3,
        frameon=False,
        bbox_to_anchor=(0.5, 1.02),
    )
    fig.subplots_adjust(top=0.72, bottom=0.21, left=0.082, right=0.985, wspace=0.32)
    fig.savefig(ROOT / "figures/gates.pdf", bbox_inches="tight", pad_inches=0.025)
    plt.close(fig)


if __name__ == "__main__":
    data = summarize(list(read()))
    (OUT / "summary.json").write_bytes(json.dumps(data, indent=2).encode())
    tables(data)
    figure(data)
    print((ROOT / "paper/table_gates.tex").read_text())
    print((ROOT / "paper/table_contrasts.tex").read_text())
    for method in ("cer", "image5", "pair5"):
        for n in ("1", "3"):
            s = data["QuickDraw"]["methods"][method][n]
            print(
                method,
                n,
                s["persistent_fp"],
                s["fp"],
                [fmt(v["f1"]) for v in s["radii"].values()],
            )
