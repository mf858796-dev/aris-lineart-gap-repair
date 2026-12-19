"""Development-only configuration selection followed by frozen held-out experiments."""

import csv
import itertools
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def scores(path):
    groups = {}
    for r in csv.DictReader(path.open()):
        a = groups.setdefault(r["method"], [0, 0, 0])
        for j, k in enumerate(("tp", "fp", "fn")):
            a[j] += int(r[k])
    return {m: 2 * t / max(1, 2 * t + f + n) for m, (t, f, n) in groups.items()}


def run(config, out, split, methods=None, seeds="0", examples=False, intact=False):
    cmd = [
        sys.executable,
        str(ROOT / "src/benchmark.py"),
        "--split",
        split,
        "--workers",
        "6",
        "--config",
        str(config.relative_to(ROOT)),
        "--output",
        str(out.relative_to(ROOT)),
        "--seeds",
        seeds,
    ]
    if methods:
        cmd += ["--methods", ",".join(methods)]
    if examples:
        cmd += ["--examples"]
    if intact:
        cmd += ["--intact"]
    with out.with_suffix(".log").open("w") as f:
        subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, check=True)
    print(out.name, scores(out), flush=True)


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else "dev"
    if phase == "dev":
        selection = {}
        grid = []
        for d, tau in itertools.product((14.0, 18.0, 22.0), (0.05, 0.25, 0.45)):
            tag = f"d{int(d)}_t{int(tau * 100)}"
            config = ROOT / "configs" / f"{tag}.json"
            cfg = {
                "max_distance": d,
                "tangent_steps": 8,
                "min_cosine": 0.5,
                "threshold": tau,
                "margin": 0.05,
                "closing_radius": {14.0: 3, 18.0: 5, 22.0: 7}[d],
            }
            config.write_text(json.dumps(cfg, indent=2))
            out = ROOT / "results" / f"dev_{tag}.csv"
            run(config, out, "dev")
            sc = scores(out)
            grid.append({"config": config.name, "scores": sc})
            for m, s in sc.items():
                # Stable first-best tie handling; never inspect test metrics here.
                if m not in selection or s > selection[m]["development_f1"]:
                    selection[m] = {
                        "config": config.relative_to(ROOT).as_posix(),
                        "development_f1": s,
                    }
        (ROOT / "configs/selection.json").write_text(json.dumps(selection, indent=2))
        (ROOT / "results/development_grid.json").write_text(json.dumps(grid, indent=2))
        print("FROZEN", selection, flush=True)
    elif phase == "test":
        selection = json.loads((ROOT / "configs/selection.json").read_text())
        groups = {}
        for m, s in selection.items():
            if m.startswith("no_"):
                continue
            groups.setdefault(s["config"], []).append(m)
        for i, (cfg, methods) in enumerate(groups.items()):
            if "conservative" in methods:
                methods += ["no_margin", "no_obstacle"]
            run(
                ROOT / cfg,
                ROOT / "results" / f"test_group{i}.csv",
                "test",
                methods,
                "0,1,2",
                True,
                True,
            )
        print("HELD-OUT RUN COMPLETE", flush=True)
    else:
        raise ValueError(phase)
