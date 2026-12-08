import unittest
from run_surplus_diagnostic import bounds


class NativeStatusTest(unittest.TestCase):
    def test_timeout_is_not_optimal(self):
        r=bounds("Result - Stopped on time limit\nObjective value: 100\nLower bound: 99.5\nGap: 0.00\n")
        self.assertEqual(r["relative_gap"],.005)
        self.assertEqual(r["native_status"],"Stopped on time limit")

    def test_proof_and_incomplete_log(self):
        self.assertEqual(bounds("Result - Optimal solution found\nObjective value: 10\n")["absolute_gap_CNY"],0.)
        r=bounds("Cbc0010I After 100 nodes, 7 on tree, 30 best solution, best possible 28 (2.15 seconds)")
        self.assertEqual(r["absolute_gap_CNY"],2.)
        self.assertIn("2.15",r["source"]["lower"])


    def test_final_infinity_uses_partial_search_incumbent(self):
        r=bounds("Cbc0005I Partial search - best objective 109.7 (best possible 100.1), took 400 nodes (300.50 seconds)\nResult - Stopped on time limit\nObjective value: 1e50\nLower bound: 100.101\n")
        self.assertEqual(r["upper_CNY"],109.7)
        self.assertEqual(r["lower_CNY"],100.101)
        self.assertIn("300.50",r["source"]["upper"])

