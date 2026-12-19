"""Build the separate follow-up splits and rasterize the pinned Feather collection."""

import hashlib
import io
import json
import tarfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
from PIL import Image
from skimage.morphology import skeletonize

from prepare_data import CATEGORIES, DATA, encode, prefix

EXT = DATA / "extension"
URL = "https://registry.npmjs.org/feather-icons/-/feather-icons-4.29.2.tgz"
ARCHIVE_HASH = "28b6cad56600feee25c53051d65326621f2675d30d6f3d9bd3175f6117f84476"


def additional(category):
    records = prefix(category, 180)
    if encode(records[:80]) != (DATA / f"{category}.ndjson").read_bytes():
        raise ValueError(f"The original prefix changed in {category}")
    return records[80:]


def feather():
    import resvg_py

    response = requests.get(URL, timeout=45)
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != ARCHIVE_HASH:
        raise ValueError("Unexpected Feather archive")
    with tarfile.open(fileobj=io.BytesIO(response.content), mode="r:gz") as archive:
        (EXT / "FEATHER_LICENSE.txt").write_bytes(
            archive.extractfile("package/LICENSE").read().replace(b"\r\n", b"\n")
        )
        masks = {}
        for name in sorted(archive.getnames()):
            if not (name.startswith("package/dist/icons/") and name.endswith(".svg")):
                continue
            svg = archive.extractfile(name).read().decode()
            png = resvg_py.svg_to_bytes(
                svg_string=svg, width=256, height=256, skip_system_fonts=True
            )
            alpha = np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"))[:, :, 3]
            mask = skeletonize(alpha >= 128)
            if mask.shape != (256, 256) or not mask.any():
                raise ValueError(name)
            masks[name.split("/")[-1][:-4]] = np.packbits(mask)
    if len(masks) != 287:
        raise ValueError(f"Unexpected Feather icon count {len(masks)}")
    np.savez_compressed(
        EXT / "feather.npz",
        names=np.array(list(masks)),
        masks=np.stack(list(masks.values())),
    )


def extension_records():
    manifest = json.loads((EXT / "manifest.json").read_text())
    for filename, expected in manifest["sha256"].items():
        if hashlib.sha256((EXT / filename).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Wrong digest for {filename}")
    rows = [
        json.loads(line) for line in (EXT / "sketches.ndjson").read_bytes().splitlines()
    ]
    rows.sort(key=lambda r: hashlib.sha256(("gate-v1:" + r["key_id"]).encode()).digest())
    ids = [r["key_id"] for r in rows]
    original = json.loads((DATA / "manifest.json").read_text())["splits"]
    if len(set(ids)) != 500 or len(ids) != 500 or set(original).intersection(ids):
        raise ValueError("Invalid follow-up split")
    if ids[:200] != manifest["calibration"] or ids[200:] != manifest["test"]:
        raise ValueError("Unexpected split assignment")
    return rows[:200], rows[200:]


def icons():
    with np.load(EXT / "feather.npz", allow_pickle=False) as archive:
        for key, bits in zip(archive["names"], archive["masks"], strict=True):
            yield str(key), np.unpackbits(bits).reshape((256, 256)).astype(bool)


if __name__ == "__main__":
    EXT.mkdir(exist_ok=True)
    if not (EXT / "sketches.ndjson").exists():
        with ThreadPoolExecutor(max_workers=5) as pool:
            rows = [r for group in pool.map(additional, CATEGORIES) for r in group]
        (EXT / "sketches.ndjson").write_bytes(encode(rows))
    if not (EXT / "feather.npz").exists():
        feather()
    rows = [
        json.loads(line) for line in (EXT / "sketches.ndjson").read_bytes().splitlines()
    ]
    ids = sorted(
        [row["key_id"] for row in rows],
        key=lambda k: hashlib.sha256(("gate-v1:" + k).encode()).digest(),
    )
    manifest = {
        "sampling": "recognized nonempty QuickDraw records 81-180 per category, ordered by SHA256(gate-v1:ID)",
        "calibration": ids[:200],
        "test": ids[200:],
        "icon_archive": URL,
        "archive_sha256": ARCHIVE_HASH,
        "rasterization": "resvg-py 0.5.0, 256 square, alpha >= 128, skimage skeletonize, packed row-major",
        "sha256": {
            name: hashlib.sha256((EXT / name).read_bytes()).hexdigest()
            for name in ("sketches.ndjson", "feather.npz")
        },
    }
    file = EXT / "manifest.json"
    if file.exists() and json.loads(file.read_text()) != manifest:
        raise ValueError("Follow-up data changed. Compare with the released manifest.")
    file.write_bytes(json.dumps(manifest, indent=2).encode())
    cal, test = extension_records()
    print(f"{len(cal)} calibration, {len(test)} test, {sum(1 for _ in icons())} icons")
