import unittest
import numpy as np
import pandas as pd

from src.week_transfer import inputs, select_windows


class TransferTests(unittest.TestCase):
    def test_ties_exclude_original_and_prior_windows(self):
        flat = pd.DataFrame(dict(hour=np.arange(8760), load=100.,wind=0.,solar=0.))
        candidates, starts = select_windows(flat)
        self.assertEqual(list(starts.values()), [168,336,504])
        self.assertEqual(len(candidates),352)
        self.assertTrue((candidates.low_run_hours==168).all())

    def test_frames_follow_archive_and_bounds_include_fixed(self):
        from src.week_transfer import ANNUAL, BASE, ROOT
        _, windows, frames, bounds = inputs()
        data = pd.read_csv(ROOT/ANNUAL)
        designs = pd.read_csv(ROOT/BASE).set_index("case").loc[["A_free","B_free"]]
        self.assertTrue((designs.E_MWh < bounds[0]).all() and (designs.P_MW < bounds[1]).all())
        for name,q in frames.items():
            i = windows[name]["start_hour"]
            np.testing.assert_array_equal(q.hour,np.arange(168))
            np.testing.assert_array_equal(q[["wind","solar","load"]],data.iloc[i:i+168][["wind","solar","load"]])


    def test_nested_cost_checks(self):
        from run_week_transfer import verify_order
        rows = {k: {"total_cost_CNY": 10.} for k in ("A_free","B_large","B_small")}
        verify_order(rows,"B","free",10.0000001)
        with self.assertRaises(ValueError):
            verify_order(rows,"B","free",10.1)
        rows["B_small"]["total_cost_CNY"] = 9.
        with self.assertRaises(ValueError):
            verify_order(rows,"B","free",10.)

