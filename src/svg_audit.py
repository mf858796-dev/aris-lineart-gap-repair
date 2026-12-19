"""Post hoc export audit on all eligible radius-4 three-gap follow-up cases."""

import csv
import io
import json
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import resvg_py
from PIL import Image
from skimage.draw import line

from benchmark import corrupt, render
from extension import CER, DOMAINS, OUT
from prepare_extension import extension_records, icons
from repair import infer
from vectorize import compact_svg


def decode(path, shape):
    # A discrete centerline readback is distinct from an antialiased visual render.
    mask = np.zeros(shape, bool)
    tree = ET.parse(path)
    for node in tree.findall(".//{*}circle"):
        mask[int(float(node.get("cy"))), int(float(node.get("cx")))] = True
    for poly in tree.findall(".//{*}polyline"):
        points = [
            tuple(int(float(v)) for v in p.split(",")) for p in poly.get("points").split()
        ]
        for (x, y), (x2, y2) in zip(points, points[1:]):
            mask[line(y, x, y2, x2)] = True
    return mask


def audit(job):
    domain, key, clean = job
    observed, pairs, _ = corrupt(clean, 4, 0, key)
    if len(pairs) != 3:
        return None
    repaired = infer(observed, "conservative", CER)[0]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "drawing.svg"
        stats = compact_svg(repaired, path)
        decoded = decode(path, repaired.shape)
        png = resvg_py.svg_to_bytes(
            svg_path=str(path), width=256, height=256, skip_system_fonts=True
        )
        rendered = np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"))[:, :, 3] >= 128
        return dict(
            domain=domain,
            key_id=key,
            **stats,
            disagreement=int((decoded != repaired).sum()),
            intersection=int((rendered & repaired).sum()),
            predicted=int(rendered.sum()),
            reference=int(repaired.sum()),
        )


def run():
    jobs = [("QuickDraw", r["key_id"], render(r)) for r in extension_records()[1]]
    jobs.extend(("Feather", "icon-" + key, mask) for key, mask in icons())
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = [r for r in pool.map(audit, jobs, chunksize=8) if r is not None]
    with (OUT / "svg_audit.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result = {}
    for domain in DOMAINS:
        subset = [r for r in rows if r["domain"] == domain]
        sums = {k: sum(r[k] for r in subset) for k in list(rows[0])[2:]}
        result[domain] = dict(
            n=len(subset),
            **sums,
            reduction=1 - sums["vertices_after"] / sums["vertices_before"],
            render_f1=2 * sums["intersection"] / (sums["predicted"] + sums["reference"]),
        )
    (OUT / "svg_audit.json").write_bytes(json.dumps(result, indent=2).encode())
    print(result)


if __name__ == "__main__":
    run()
