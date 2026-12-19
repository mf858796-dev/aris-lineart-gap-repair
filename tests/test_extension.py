import json
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gating import cutoff, filter_bridges
from lineart import process
from repair import Config, export_svg, infer


class CalibrationTests(unittest.TestCase):
    def test_small_sample_and_tied_cutoffs(self):
        self.assertEqual(cutoff([0.1] * 18, 0.05), 1)
        self.assertEqual(cutoff([0.1] * 18 + [0.8], 0.05), 0.8)
        self.assertEqual(cutoff([i / 200 for i in range(200)], 0.05), 0.95)
        for mode in ("pair", "image"):
            self.assertFalse(filter_bridges([{"score": 0.8}], mode, 0.8))

    def test_same_trigger_different_edits(self):
        links = [{"score": 0.75}, {"score": 0.4}]
        self.assertEqual(filter_bridges(links, "pair", 0.6), links[:1])
        self.assertEqual(filter_bridges(links, "image", 0.6), links)
        for t in (0, 0.4, 0.55, 0.75, 1):
            self.assertEqual(
                bool(filter_bridges(links, "pair", t)),
                bool(filter_bridges(links, "image", t)),
            )

    def test_ambiguous_equal_scores(self):
        a = np.zeros((55, 80), bool)
        a[26, 2:25] = 1
        a[23, 33:56] = 1
        a[29, 33:56] = 1
        self.assertEqual(len(infer(a, "tangent")[1]), 1)
        self.assertFalse(infer(a)[1])
        with self.assertRaises(ValueError):
            infer(a, "misspelled")
        with self.assertRaises(ValueError):
            Config(max_distance=float("inf"))


class ImageTests(unittest.TestCase):
    def test_transparent_ink_and_coordinate_order(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            rgba = np.zeros((60, 90, 4), np.uint8)
            rgba[18, 3:27, 3] = 255
            rgba[18, 32:72, 3] = 255
            source = root / "input.png"
            Image.fromarray(rgba).save(source)
            out = root / "out"
            report = process(source, out, mode="pair")
            self.assertEqual(report["bridges"][0]["start_xy"], [26, 18])
            self.assertEqual(report["added_pixels"], 5)
            self.assertEqual(report["vertices_after"], 2)
            self.assertEqual(report["vertices_before"], 69)
            self.assertEqual(json.loads((out / "bridges.json").read_text()), report)
            with Image.open(out / "repaired.png") as im:
                self.assertTrue((np.array(im)[18, 3:72] == 0).all())
            with self.assertRaises(ValueError):
                process(out / "repaired.png", out)

    def test_light_ink_without_repair(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            raster = np.zeros((25, 54), np.uint8)
            raster[8:12, 5:20] = 255
            raster[8:12, 26:51] = 255
            Image.fromarray(raster).save(root / "sample.png")
            report = process(root / "sample.png", root, mode="none", light_ink=True)
            self.assertEqual(report["endpoints"], 4)
            self.assertEqual(report["added_pixels"], 0)
            self.assertEqual(report["polylines"], 2)

    def test_svg_loop_isolate_and_border(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "test.svg"
            a = np.zeros((12, 16), bool)
            a[0, 0] = 1
            a[(2, 3, 4, 3), (5, 4, 5, 6)] = 1
            export_svg(a, target)
            svg = ET.parse(target).getroot()
            self.assertEqual(svg.find(".//{*}circle").get("cx"), "0.5")
            points = svg.find(".//{*}polyline").get("points").split()
            self.assertEqual(len(points), 5)
            self.assertEqual(points[0], points[-1])


if __name__ == "__main__":
    unittest.main()
