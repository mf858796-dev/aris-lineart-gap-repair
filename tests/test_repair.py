import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np

from repair import Config, infer


class RepairTests(unittest.TestCase):
    def test_subpixel_crossing(self):
        from repair import segments_intersect

        self.assertTrue(
            segments_intersect(
                np.array([20, 20]),
                np.array([31, 31]),
                np.array([20, 31]),
                np.array([31, 20]),
            )
        )
        self.assertFalse(
            segments_intersect(
                np.array([20, 20]),
                np.array([31, 20]),
                np.array([20, 23]),
                np.array([31, 23]),
            )
        )

    def test_straight_gap(self):
        a = np.zeros((64, 64), bool)
        a[32, 8:29] = 1
        a[32, 35:56] = 1
        out, pairs, ep = infer(a, "conservative", Config(max_distance=12))
        self.assertEqual(len(pairs), 1)
        self.assertTrue(out[32, 29:35].all())
        self.assertTrue(out[a].all())

    def test_parallel_strokes_not_joined(self):
        a = np.zeros((64, 64), bool)
        a[28, 8:56] = 1
        a[34, 8:56] = 1
        out, pairs, _ = infer(a, "conservative", Config(max_distance=12))
        self.assertEqual(len(pairs), 0)
        self.assertTrue(np.array_equal(out, a))

    def test_endpoint_exclusivity(self):
        a = np.zeros((64, 64), bool)
        a[32, 4:25] = 1
        a[30, 31:50] = 1
        a[34, 31:50] = 1
        for method in ("distance", "tangent", "matching", "mutual", "conservative"):
            out, pairs, ep = infer(a, method, Config(max_distance=14))
            ids = [x[k] for x in pairs for k in ("i", "j")]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertTrue(out[a].all())

    def test_metrics_true_and_false_pair(self):
        from benchmark import evaluate

        a = np.zeros((64, 64), bool)
        a[32, 8:29] = 1
        a[32, 35:56] = 1
        out, p, ep = infer(a, "conservative", Config(max_distance=12))
        true = [[ep[p[0]["i"]].tolist(), ep[p[0]["j"]].tolist()]]
        r = evaluate(out, a, true, out, p, ep)
        self.assertEqual((r["tp"], r["fp"], r["fn"]), (1, 0, 0))
        r = evaluate(out, a, [], out, p, ep)
        self.assertEqual((r["tp"], r["fp"], r["fn"]), (0, 1, 0))

    def test_intact_morphology_harm_captured(self):
        from benchmark import evaluate

        a = np.zeros((64, 64), bool)
        a[32, 8:56] = 1
        a[36:56, 32] = 1
        out, p, ep = infer(a, "closing", Config(closing_radius=3))
        r = evaluate(a, a, [], out, p, ep)
        self.assertEqual(r["changed_image"], 1)
        self.assertGreater(r["added_pixels"], 0)
        self.assertGreater(r["cc_error"], 0)

    def test_corruption_does_not_erase_nearby_cycle(self):
        from benchmark import corrupt

        a = np.zeros((256, 256), bool)
        a[128, 20:236] = 1
        cycle = [(131, 128), (132, 127), (132, 129), (133, 128)]
        for p in cycle:
            a[p] = 1
        out, t, c = corrupt(a, 6, 2, "review-loop")
        self.assertTrue(all(out[p] for p in cycle))


if __name__ == "__main__":
    unittest.main()
