import argparse
import csv
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, label
from scipy.spatial.distance import cdist
from skimage.morphology import skeletonize

from repair import METHODS, Config, degree, endpoints, export_svg, infer

ROOT = Path(__file__).resolve().parents[1]


def render(record):
    img = np.zeros((256, 256), np.uint8)
    for stroke in record["drawing"]:
        a = np.column_stack(stroke[:2]).astype(float)
        a = np.round(a * (239 / 255) + 8).astype(np.int32)
        if len(a) > 1:
            cv2.polylines(img, [a], False, 1, 1, lineType=cv2.LINE_8)
    return skeletonize(img > 0)


def corrupt(clean, radius, seed, key, return_audit=False):
    rng = np.random.default_rng(
        int.from_bytes(hashlib.sha256(f"{key}:{seed}".encode()).digest()[:8], "little")
    )
    deg = degree(clean)
    critical = clean & (deg != 2)
    away = distance_transform_edt(~critical)
    # Eligibility depends only on reference degree/location, never on repair scores.
    eligible = np.argwhere(clean & (deg == 2) & (away > radius + 8))
    audit = {
        "eligible_sites": len(eligible),
        "examined_sites": 0,
        "near_previous_cut": 0,
        "disconnected_removal": 0,
        "non_simple_path": 0,
        "not_two_local_ends": 0,
        "preexisting_end": 0,
    }
    if len(eligible):
        rng.shuffle(eligible)
    out = clean.copy()
    targets = []
    centers = []
    for center in eligible:
        audit["examined_sites"] += 1
        if any(np.linalg.norm(center - c) < 36 for c in centers):
            audit["near_previous_cut"] += 1
            continue
        y, x = map(int, center)
        yy, xx = np.ogrid[: clean.shape[0], : clean.shape[1]]
        mask = (yy - y) ** 2 + (xx - x) ** 2 <= radius**2
        removed = out & mask
        if label(removed, np.ones((3, 3)))[1] != 1:
            audit["disconnected_removal"] += 1
            continue
        rd = degree(removed)
        if (
            np.any(degree(out)[removed] != 2)
            or np.any(rd[removed] > 2)
            or np.sum(removed & (rd == 1)) != 2
        ):
            audit["non_simple_path"] += 1
            continue
        trial = out & ~mask
        ep = endpoints(trial)
        dist = np.linalg.norm(ep - center, axis=1) if len(ep) else np.array([])
        local = ep[(dist >= radius - 0.5) & (dist <= radius + 2.5)]
        if len(local) != 2:
            audit["not_two_local_ends"] += 1
            continue
        # Ensure these are newly created ends, not pre-existing nearby ones.
        original = endpoints(out)
        if len(original) and np.min(cdist(local, original)) < 2:
            audit["preexisting_end"] += 1
            continue
        out = trial
        targets.append([local[0].tolist(), local[1].tolist()])
        centers.append(center)
        if len(targets) >= 3:
            break
    result = (out, targets, [c.tolist() for c in centers])
    audit["accepted_sites"] = len(targets)
    return result + (audit,) if return_audit else result


def evaluate(clean, observed, targets, repaired, bridges, ep):
    truth = {tuple(sorted((tuple(a), tuple(b)))) for a, b in targets}
    prediction = {tuple(sorted((tuple(ep[p["i"]]), tuple(ep[p["j"]])))) for p in bridges}
    tp = len(truth & prediction)
    fp = len(prediction - truth)
    fn = len(truth - prediction)
    inter = int(np.sum(repaired & clean))
    pc = int(repaired.sum())
    gc = int(clean.sum())
    # No image border wrapping: 8-connected component counts.
    components = label(repaired, np.ones((3, 3)))[1]
    reference = label(clean, np.ones((3, 3)))[1]
    added = repaired & ~observed
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "targets": len(truth),
        "predictions": len(prediction),
        "pixel_intersection": inter,
        "pixel_prediction": pc,
        "pixel_reference": gc,
        "cc_error": abs(components - reference),
        "added_pixels": int(added.sum()),
        "off_reference_pixels": int(np.sum(repaired & ~clean)),
        "changed_image": int(np.any(added)),
        "component_changed": int(components != label(observed, np.ones((3, 3)))[1]),
    }


def task(job):
    record, radius, seed, config, methods, save = job
    cfg = Config(**config)
    clean = render(record)
    observed, targets, centers, audit = (
        corrupt(clean, radius, seed, record["key_id"], True)
        if radius
        else (
            clean.copy(),
            [],
            [],
            {"eligible_sites": 0, "examined_sites": 0, "accepted_sites": 0},
        )
    )
    rows = []
    for method in methods:
        st = time.perf_counter()
        out, bridges, ep = infer(observed, method, cfg)
        ms = (time.perf_counter() - st) * 1000
        row = {
            "key_id": record["key_id"],
            "category": record["word"],
            "radius": radius,
            "seed": seed,
            "method": method,
            "runtime_ms": ms,
            "endpoints": len(ep),
            "corruption_audit": json.dumps(audit, sort_keys=True),
            "target_pairs": json.dumps(targets),
            "centers": json.dumps(centers),
            **evaluate(clean, observed, targets, out, bridges, ep),
        }
        rows.append(row)
        if save:
            d = (
                ROOT
                / "results/examples"
                / f"{record['word']}_{record['key_id']}_r{radius}_s{seed}"
            )
            d.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(d / "clean.png"), (255 * (~clean)).astype(np.uint8))
            cv2.imwrite(str(d / "observed.png"), (255 * (~observed)).astype(np.uint8))
            cv2.imwrite(str(d / (method + ".png")), (255 * (~out)).astype(np.uint8))
            (d / "targets.json").write_text(
                json.dumps({"targets": targets, "centers": centers})
            )
            if method in ("conservative", "tangent", "matching"):
                export_svg(out, d / (method + ".svg"))
    return rows


def load_records(split):
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    records = []
    for cat in manifest["categories"]:
        data = (ROOT / "data" / f"{cat}.ndjson").read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest[cat + "_sha256"]:
            raise ValueError(f"Unexpected data for {cat}. Check data/manifest.json.")
        for line in data.decode("utf8").splitlines():
            r = json.loads(line)
            if manifest["splits"][r["key_id"]] == split:
                records.append(r)
    ids = [r["key_id"] for r in records]
    if (
        not ids
        or len(set(ids)) != len(ids)
        or set(ids) != {k for k, v in manifest["splits"].items() if v == split}
    ):
        raise ValueError(f"Invalid or incomplete {split} split")
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--config", default="configs/default.json")
    ap.add_argument("--output", default="results/pilot.csv")
    ap.add_argument("--radii", default="2,4,6")
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--intact", action="store_true")
    ap.add_argument("--methods", default=",".join(METHODS))
    ap.add_argument("--examples", action="store_true")
    args = ap.parse_args()
    if not set(args.methods.split(",")) <= set(METHODS):
        ap.error("Unknown method")
    if args.workers < 1 or args.limit < 0:
        ap.error("Invalid worker count or limit")
    records = load_records(args.split)
    records = records[: args.limit] if args.limit else records
    cfg = json.loads((ROOT / args.config).read_text())
    radii = list(map(int, args.radii.split(",")))
    seeds = list(map(int, args.seeds.split(",")))
    if (
        not radii
        or min(radii) < 1
        or len(set(radii)) != len(radii)
        or len(set(seeds)) != len(seeds)
    ):
        ap.error("Use unique positive radii and unique seeds. Use --intact for controls.")
    jobs = []
    for i, r in enumerate(records):
        for rad in radii:
            for seed in seeds:
                jobs.append(
                    (
                        r,
                        rad,
                        seed,
                        cfg,
                        args.methods.split(","),
                        args.examples
                        and i % max(1, len(records) // 10) == 0
                        and rad == 4
                        and seed == 0,
                    )
                )
        if args.intact:
            jobs.append((r, 0, 0, cfg, args.methods.split(","), False))
    out = ROOT / args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    with (
        ProcessPoolExecutor(max_workers=args.workers) as pool,
        out.open("w", newline="") as f,
    ):
        writer = None
        for i, rows in enumerate(pool.map(task, jobs, chunksize=4)):
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
            writer.writerows(rows)
            if (i + 1) % 50 == 0:
                print(
                    f"{i + 1}/{len(jobs)} images, {time.time() - started:.1f}s",
                    flush=True,
                )
    metadata = {
        "split": args.split,
        "source_count": len(records),
        "image_count": len(jobs),
        "config": cfg,
        "radii": radii,
        "seeds": seeds,
        "methods": args.methods.split(","),
        "wall_seconds": time.time() - started,
        "arguments": vars(args),
        "predictor_input": "observed raster only",
        "protocol": "v2-simple-path-audited",
        "source_hashes": {
            n: hashlib.sha256((ROOT / "src" / n).read_bytes()).hexdigest()
            for n in ("repair.py", "benchmark.py", "prepare_data.py")
        },
    }
    out.with_suffix(".json").write_text(json.dumps(metadata, indent=2))
    print(metadata, flush=True)


if __name__ == "__main__":
    main()
