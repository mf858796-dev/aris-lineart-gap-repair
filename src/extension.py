"""Evaluate frozen repair rules on disjoint QuickDraw drawings and Feather icons."""

import csv
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict

import numpy as np

from benchmark import ROOT, corrupt, render
from gating import cutoff, filter_bridges, maximum_score, paint
from prepare_extension import extension_records, icons
from repair import Config, infer

OUT = ROOT / "results/extension"
LEVELS = (1, 5, 10)
DOMAINS = ("QuickDraw", "Feather")
SELECTION = json.loads((ROOT / "configs/selection.json").read_text())


def selected(method):
    return Config(**json.loads((ROOT / SELECTION[method]["config"]).read_text()))


CER = selected("conservative")
TANGENT = selected("tangent")


def pair_coords(bridges, ep):
    return [sorted([ep[b["i"]].tolist(), ep[b["j"]].tolist()]) for b in bridges]


def predict(observed, cutoffs):
    """Only observed pixels and frozen thresholds enter this function."""
    for name, cfg in (("tangent", TANGENT), ("matched", CER)):
        raster, links, ep = infer(observed, "tangent", cfg)
        yield name, links, ep, raster
    raster, links, ep = infer(observed, "conservative", CER)
    yield "cer", links, ep, raster
    for level, value in cutoffs.items():
        for mode in ("pair", "image"):
            keep = filter_bridges(links, mode, value)
            yield f"{mode}{level}", keep, ep, paint(observed, keep, ep)


def conditions(clean, key):
    yield 0, 0, clean, [], []
    yy, xx = np.ogrid[: clean.shape[0], : clean.shape[1]]
    for radius in (2, 4, 6):
        damaged, pairs, centers = corrupt(clean, radius, 0, key)
        if len(pairs) != 3:
            yield radius, -1, None, pairs, centers
            continue
        y, x = centers[0]
        single = clean & ((yy - y) ** 2 + (xx - x) ** 2 > radius**2)
        yield radius, 1, single, pairs[:1], centers[:1]
        yield radius, 3, damaged, pairs, centers


def evaluate_source(job):
    domain, key, category, clean, thresholds = job
    rows = []
    excluded = []
    for radius, n, observed, pairs, centers in conditions(clean, key):
        if n < 0:
            excluded.append(
                dict(domain=domain, key_id=key, radius=radius, available=len(pairs))
            )
            continue
        for method, links, ep, out in predict(observed, thresholds):
            predictions = pair_coords(links, ep)
            tp = sum(pair in pairs for pair in predictions)
            rows.append(
                dict(
                    domain=domain,
                    key_id=key,
                    category=category,
                    radius=radius,
                    gaps=n,
                    method=method,
                    tp=tp,
                    fp=len(links) - tp,
                    fn=n - tp,
                    added=int((out & ~observed).sum()),
                    off_ref=int((out & ~clean).sum()),
                    changed=int(not np.array_equal(out, observed)),
                    targets=json.dumps(pairs),
                    centers=json.dumps(centers),
                    predictions=json.dumps(predictions),
                    scores=json.dumps([b["score"] for b in links]),
                )
            )
    return rows, excluded


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    calibration, test = extension_records()
    maxima = {
        r["key_id"]: maximum_score(infer(render(r), "conservative", CER)[1])
        for r in calibration
    }
    thresholds = {
        str(level): cutoff(list(maxima.values()), level / 100) for level in LEVELS
    }
    record = {
        "config": asdict(CER),
        "levels_percent": thresholds,
        "calibration_maxima": maxima,
        "strict_exceedance": True,
        "calibration_split": "QuickDraw follow-up, intact only",
    }
    (OUT / "calibration.json").write_bytes(json.dumps(record, indent=2).encode())
    print("Frozen gates", thresholds, flush=True)
    jobs = [("QuickDraw", r["key_id"], r["word"], render(r), thresholds) for r in test]
    jobs.extend(("Feather", "icon-" + key, key, mask, thresholds) for key, mask in icons())
    excluded = []
    with (
        (OUT / "cases.csv").open("w", newline="") as f,
        ProcessPoolExecutor(max_workers=6) as pool,
    ):
        writer = None
        for rows, skipped in pool.map(evaluate_source, jobs, chunksize=4):
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
            writer.writerows(rows)
            excluded.extend(skipped)
    meta = {
        "sources": {"QuickDraw": len(test), "Feather": len(jobs) - len(test)},
        "excluded_source_radii": excluded,
        "seed": 0,
        "tangent": asdict(TANGENT),
        "cer": asdict(CER),
        "sha256": {
            f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
            for f in (
                "src/repair.py",
                "src/benchmark.py",
                "src/extension.py",
                "src/gating.py",
                "src/prepare_extension.py",
                "data/extension/manifest.json",
                "results/extension/cases.csv",
                "results/extension/calibration.json",
            )
        },
    }
    (OUT / "protocol.json").write_bytes(json.dumps(meta, indent=2).encode())
    print(meta["sources"], "Excluded source-radius combinations:", len(excluded))


if __name__ == "__main__":
    run()
