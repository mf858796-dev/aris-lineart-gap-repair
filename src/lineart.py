"""Convert high-contrast line art to a repaired centerline PNG and editable SVG."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from skimage.morphology import skeletonize

from gating import filter_bridges, paint
from repair import Config, infer
from vectorize import compact_svg

ROOT = Path(__file__).resolve().parents[1]


def load_skeleton(path, light_ink=False, threshold=None, already_thin=False):
    """Composite transparency onto paper, orient pixels, then extract the foreground."""
    with Image.open(path) as original:
        rgba = ImageOps.exif_transpose(original).convert("RGBA")
    background = "black" if light_ink else "white"
    gray = np.array(
        Image.alpha_composite(Image.new("RGBA", rgba.size, background), rgba).convert("L")
    )
    if light_ink:
        gray = 255 - gray
    if threshold is None:
        threshold = (
            127
            if gray.min() == gray.max()
            else int(cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[0])
        )
    if not 0 <= threshold <= 254:
        raise ValueError("Ink threshold must be between 0 and 254")
    ink = gray <= threshold
    if ink.all():
        raise ValueError("All pixels are foreground. Check --light-ink or --threshold.")
    return (ink if already_thin else skeletonize(ink)), threshold


def process(
    source,
    destination,
    *,
    mode="cer",
    level=5,
    threshold=None,
    light_ink=False,
    already_thin=False,
):
    source, destination = Path(source), Path(destination)
    if mode not in ("none", "cer", "pair", "image"):
        raise ValueError(f"Unsupported mode {mode}")
    if level not in (1, 5, 10):
        raise ValueError("Choose a level of 1, 5 or 10")
    names = ("skeleton.png", "repaired.png", "changes.png", "drawing.svg", "bridges.json")
    if any((destination / name).resolve() == source.resolve() for name in names):
        raise ValueError("Choose an output folder that will not replace the input")
    skeleton, value = load_skeleton(source, light_ink, threshold, already_thin)
    cfg = Config()
    repaired, links, ep = infer(skeleton, "none" if mode == "none" else "conservative", cfg)
    cutoff = None
    if mode in ("pair", "image"):
        gate = json.loads((ROOT / "results/extension/calibration.json").read_text())
        if gate["config"] != asdict(cfg):
            raise ValueError("Calibration does not match the current repair settings")
        cutoff = gate["levels_percent"][str(level)]
        links = filter_bridges(links, mode, cutoff)
        repaired = paint(skeleton, links, ep)
    destination.mkdir(parents=True, exist_ok=True)
    for name, mask in (("skeleton", skeleton), ("repaired", repaired)):
        Image.fromarray((~mask).astype(np.uint8) * 255).save(destination / (name + ".png"))
    changes = np.full((*skeleton.shape, 3), 255, dtype=np.uint8)
    changes[skeleton] = (40, 52, 66)
    changes[repaired & ~skeleton] = (208, 67, 12)
    Image.fromarray(changes).save(destination / "changes.png")
    stats = compact_svg(repaired, destination / "drawing.svg")
    report = {
        "input": source.name,
        "width": skeleton.shape[1],
        "height": skeleton.shape[0],
        "light_ink": light_ink,
        "threshold": value,
        "already_thin": already_thin,
        "mode": mode,
        "level_percent": level if cutoff is not None else None,
        "strict_cutoff": cutoff,
        "config": asdict(cfg),
        "endpoints": len(ep),
        "added_pixels": int((repaired & ~skeleton).sum()),
        **stats,
        "bridges": [
            {
                "start_xy": ep[b["i"]][::-1].tolist(),
                "end_xy": ep[b["j"]][::-1].tolist(),
                "score": b["score"],
            }
            for b in links
        ],
    }
    (destination / "bridges.json").write_bytes(json.dumps(report, indent=2).encode())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, help="Input raster, dark lines on white by default"
    )
    parser.add_argument(
        "destination", type=Path, help="Folder for the PNG, SVG and JSON files"
    )
    parser.add_argument(
        "--mode",
        choices=("none", "cer", "pair", "image"),
        default="cer",
        help="Trace only, ungated repair, or one of the two calibrated gates",
    )
    parser.add_argument(
        "--level",
        type=int,
        choices=(1, 5, 10),
        help="Nominal level for pair/image (default 5), calibrated on 256 px sketches",
    )
    parser.add_argument(
        "--light-ink", action="store_true", help="For pale marks on dark paper"
    )
    parser.add_argument(
        "--threshold",
        type=int,
        help="Foreground upper bound after polarity correction, 0–254 (default Otsu)",
    )
    parser.add_argument(
        "--already-thin", action="store_true", help="Skip thinning for one-pixel input"
    )
    args = parser.parse_args()
    if args.level is not None and args.mode not in ("pair", "image"):
        parser.error("--level applies only to --mode pair or image")
    args.level = args.level or 5
    try:
        result = process(**vars(args))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(
        f"{len(result['bridges'])} bridges, {result['added_pixels']} added pixels. Saved to {args.destination}"
    )


if __name__ == "__main__":
    main()
