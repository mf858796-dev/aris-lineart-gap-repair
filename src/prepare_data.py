"""Prepare the original fixed QuickDraw split, with portable LF checksums."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CATEGORIES = ["flower", "butterfly", "fish", "bicycle", "cat"]


def prefix(category, count):
    """Return only the fields required to render and identify a drawing."""
    url = f"https://storage.googleapis.com/quickdraw_dataset/full/simplified/{category}.ndjson"
    records = []
    with requests.get(url, stream=True, timeout=45) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line:
                continue
            row = json.loads(line)
            if row.get("recognized") and row.get("drawing"):
                records.append(
                    dict(key_id=row["key_id"], word=category, drawing=row["drawing"])
                )
            if len(records) == count:
                return records
    raise ValueError(f"Truncated stream for {category}")


def encode(rows):
    return "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows).encode()


def prepare(category):
    path = DATA / f"{category}.ndjson"
    blob = (
        path.read_bytes().replace(b"\r\n", b"\n")
        if path.exists()
        else encode(prefix(category, 80))
    )
    rows = [json.loads(line) for line in blob.splitlines()]
    if len(rows) != 80 or any(r["word"] != category for r in rows):
        raise ValueError(f"Expected 80 records for {category}")
    digest = hashlib.sha256(blob).hexdigest()
    manifest = DATA / "manifest.json"
    if manifest.exists():
        previous = json.loads(manifest.read_text())[category + "_sha256"]
        # The initial Windows checkout used CRLF. Only accept a line-ending migration.
        if previous not in (
            digest,
            hashlib.sha256(blob.replace(b"\n", b"\r\n")).hexdigest(),
        ):
            raise ValueError(f"Content mismatch for {category}")
    path.write_bytes(blob)
    return category, rows, digest


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    manifest = dict(
        source="https://github.com/googlecreativelab/quickdraw-dataset",
        license="CC BY 4.0",
        sampling="first recognized records in each category stream, then deterministic SHA256 ordering",
        per_category=80,
        categories=CATEGORIES,
        splits={},
    )
    with ThreadPoolExecutor(max_workers=5) as pool:
        for category, rows, digest in pool.map(prepare, CATEGORIES):
            rows.sort(
                key=lambda r: hashlib.sha256(("split-v1:" + r["key_id"]).encode()).digest()
            )
            for i, row in enumerate(rows):
                manifest["splits"][row["key_id"]] = "dev" if i < 20 else "test"
            manifest[category + "_sha256"] = digest
    if len(manifest["splits"]) != 400:
        raise ValueError("Repeated QuickDraw ID")
    (DATA / "manifest.json").write_bytes(json.dumps(manifest, indent=2).encode())
    print("400 QuickDraw sources checked")
