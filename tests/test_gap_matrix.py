import unittest
from src.gap_matrix import qualify,savings


class GapTests(unittest.TestCase):
    def test_cutoff(self):
        b=dict(status="Optimal",optimal=True,feasible=True,upper_CNY=10000,lower_CNY=9998,
               elapsed_seconds=1,native_relative_gap=.0002)
        self.assertEqual(qualify(b,.0002)["quality"],"within_gap")
        self.assertEqual(qualify(dict(b,lower_CNY=10000,native_relative_gap=0),.0002)["quality"],"zero_gap")
        for change in (dict(lower_CNY=9997),dict(status="Time limit reached"),dict(native_relative_gap=.00021)):
            with self.assertRaises(ValueError):
                qualify(b|change,.0002)

    def test_overlap(self):
        a=dict(lower_CNY=12,upper_CNY=14)
        self.assertEqual(savings(a,a)["comparison"],"overlap_or_tie")
        self.assertEqual(savings(a,dict(lower_CNY=9,upper_CNY=10))["savings_min_CNY"],2)
        with self.assertRaises(ValueError):
            savings(a,dict(lower_CNY=15,upper_CNY=16))

