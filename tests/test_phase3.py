"""Small tests without downloads or model refitting."""
import unittest
from pathlib import Path
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from phase3_features import FULL, SLOW, clock, make_features, split_masks
from phase3_evaluate import blocks
from phase3_run import metrics


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        self.y = np.arange(504*2).reshape(504, 2)
        self.x = make_features(self.y)

    def test_calendar_and_previous_slot(self):
        self.assertAlmostEqual(self.x["weekly_mean"][336, 0], 168.)
        self.assertEqual(self.x["previous_slot_mean"][336, 0], self.y[167, 0])
        self.assertEqual(self.x["lag_1h"][168, 1], self.y[167, 1])
        self.assertEqual(self.x["lag_24h"][168, 0], self.y[144, 0])

    def test_no_history_fallback(self):
        self.assertEqual(self.x["weekly_mean"][0, 0], 0)
        self.assertEqual(self.x["weekly_mean"][12, 1], self.y[:12, 1].mean())
        self.assertEqual(make_features(np.zeros((169, 1)))["weekly_mean"][168, 0], 0)

    def test_local_clock_gap_and_overlap(self):
        t = clock(8784)
        counts = np.ones((len(t), 1))
        for date in ("2024-03-10 02:00", "2024-11-03 01:00"):
            counts[t.get_loc(date)] = 100000
        x = make_features(counts)
        for k in ("mean_24h", "mean_168h", "weekly_mean", "lag_1h", "lag_24h", "lag_168h"):
            np.testing.assert_array_equal(x[k][168:], 1.)

    def test_future_and_zone_isolation(self):
        self.y[335:, 0] += 999
        alt = make_features(self.y)
        for k in FULL:
            np.testing.assert_array_equal(self.x[k][:336], alt[k][:336])
            np.testing.assert_array_equal(self.x[k][:, 1], alt[k][:, 1])
        self.assertEqual(alt["lag_1h"][336, 0]-self.x["lag_1h"][336, 0], 999)

    def test_control(self):
        self.assertEqual(len(SLOW), 7)
        self.assertTrue(set(SLOW) < set(FULL))
        self.assertEqual(set(SLOW) & {"lag_1h", "lag_24h", "zone_mean", "lag_168h"}, set())

    def test_partition(self):
        t = clock(8784)
        masks = split_masks(t)
        self.assertEqual([int(i.sum()) for i in masks], [7151, 719, 744])
        self.assertEqual(t[masks[2]][0], pd.Timestamp("2024-12-01 00:00"))
        self.assertTrue(np.all(np.sum(masks, axis=0) <= 1))

    def test_nonlinear_metrics_and_flat_series(self):
        raw = np.array([0., 1., 2.])
        m = metrics(raw, np.array([0., 1., 4.]))
        self.assertAlmostEqual(m["MAE"], 2/3)
        self.assertAlmostEqual(m["RMSLE"], np.log(5/3)/np.sqrt(3))
        self.assertAlmostEqual(m["R2"], -1.)
        zeros = metrics(np.zeros(4), np.ones(4))
        self.assertIsNone(zeros["volume_bias_pct"])
        self.assertIsNone(zeros["R2"])

    def test_contiguous_resampling(self):
        ix = blocks(31, 3)
        self.assertEqual(ix.shape, (5000, 31))
        np.testing.assert_array_equal(ix, blocks(31, 3))
        self.assertTrue(np.all(np.diff(ix[:, :30].reshape(-1, 3), axis=1) % 31 == 1))


if __name__ == "__main__":
    unittest.main()
