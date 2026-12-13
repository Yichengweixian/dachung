import unittest
from src.week_matrix import boundary, comparisons, pattern


class MatrixTests(unittest.TestCase):
    def test_cost_order(self):
        rows = {"peak_A_small":{"total_cost_CNY":9},"peak_A_free":{"total_cost_CNY":10}}
        with self.assertRaises(ValueError):
            comparisons(rows)
        rows["peak_A_free"]["total_cost_CNY"]=9.0000001
        self.assertEqual(len(comparisons(rows)),1)

    def test_reproduction(self):
        a=dict(E_MWh=100,P_MW=50)
        self.assertTrue(pattern(a,dict(E_MWh=60,P_MW=49))["reproduced"])
        self.assertFalse(pattern(a,dict(E_MWh=60,P_MW=65))["reproduced"])

    def test_boundary(self):
        self.assertEqual(boundary(12,326,[29869,326]),"P")
        with self.assertRaises(ValueError):
            boundary(-1,50,[29869,326])

