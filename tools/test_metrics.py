"""离线检查测量规则和标准批次。运行 python tools/test_metrics.py。"""
import csv
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from metrics import measure, read_evidence, summarize

ROOT = Path(__file__).resolve().parents[1] / "experiments" / "figures"


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class MetricsTest(unittest.TestCase):
    def test_fixed_mask_and_opacity(self):
        mask = np.array([[True, False, False, False]])
        alpha = np.array([[255, 255, 128, 0]], dtype=np.uint8)
        sample = (np.zeros_like(mask), 2, alpha)
        data = measure(sample, (mask, 4, None))
        self.assertEqual(data["retention"], 0.5)
        self.assertEqual(data["offTargetPixels"], 2)
        self.assertAlmostEqual(data["offTargetWeighted"], 1 + 128 / 255, places=4)

    def test_empty_baseline(self):
        empty = (np.zeros((1, 1), bool), 0, np.zeros((1, 1), np.uint8))
        data = measure(empty, empty)
        self.assertIsNone(data["retention"])
        self.assertIsNone(summarize([dict(mode="outline", pane="full", **data)])[0]["meanRetention"])

    def test_standard_archive(self):
        params = rows("params.csv")
        metrics = rows("metrics.csv")
        self.assertEqual((len(params), len(metrics)), (36, 45))
        self.assertEqual(len({r["imageId"] for r in params}), 36)
        expected = {(r["imageId"], side) for r in params
                    for side in (["left", "right"] if r["mode"] == "compare" else ["full"])}
        self.assertEqual(expected, {(r["imageId"], r["pane"]) for r in metrics})
        self.assertEqual(len(list((ROOT / "masks").glob("*.png"))), 18)
        for row in metrics:
            side = row["pane"]
            width = 1600 if side == "full" else 800
            mask, count, alpha = read_evidence(ROOT, row["imageId"], side, (width, 1000))
            self.assertEqual(count, int(row["targetVisibleEdges"]))
            self.assertGreater(count, 0)
            self.assertGreater(int(row["uniformEdges"]), 0)
            self.assertFalse(row["clickAccuracy"] or row["clickTimeMs"])
            framing = "full" if side == "full" else "pane"
            name = "_".join([row["model"], row["view"], framing, row["selectedPart"]])
            with Image.open(ROOT / "masks" / (name + ".png")) as img:
                fixed = np.array(img, dtype=bool)
            if row["mode"] != "outline":
                np.testing.assert_array_equal(mask, fixed)
                self.assertEqual(float(row["retention"]), 1)
            self.assertEqual(np.count_nonzero(alpha[~fixed]), int(row["offTargetPixels"]))
            self.assertAlmostEqual(float(alpha[~fixed].sum()) / 255, float(row["offTargetWeighted"]), places=4)


if __name__ == "__main__":
    unittest.main()
