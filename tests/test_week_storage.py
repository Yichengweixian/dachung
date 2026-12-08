import unittest

import numpy as np

from src.data_loader import load_input_data
from src.study_runtime import ROOT, configuration, evaluate_case


class WeeklyBoundaryTest(unittest.TestCase):
    def test_intermediate_and_terminal_energy(self):
        data = load_input_data(ROOT / 'data/input_24h.csv')
        _, s, t, e = configuration()
        q, _, _ = evaluate_case(data, s, t, e, reset_hours=(12,))
        np.testing.assert_allclose(q.energy_MWh.iloc[[11, 23]], q.energy_start_MWh.iloc[0],
                                   atol=1e-6, rtol=0)


    def test_runner_accepts_reset_hours(self):
        from inspect import signature
        from src.study_runtime import StudyRun
        signature(StudyRun.case).bind(None, 'A', None, None, None, None, reset_hours=(24,))
