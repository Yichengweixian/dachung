import unittest
from dataclasses import asdict

import numpy as np
import pandas as pd

from src.joint_capacity_optimization import solve_joint_capacity_dispatch
from src.study_runtime import configuration


class WeeklyJointTests(unittest.TestCase):
    def test_scaled_intermediate_return_and_zero_storage(self):
        data = pd.DataFrame(dict(hour=[0, 1, 2, 3], wind=[100, 0, 0, 0],
                                 solar=[0]*4, load=[0, 30, 40, 40]))
        _, s, t, e = configuration()
        for upper in (0, 100):
            q, info = solve_joint_capacity_dispatch(
                data, s, dict(t, thermal_min_MW=0), asdict(e), reset_steps=(2,),
                energy_capacity_upper_MWh=upper, power_capacity_upper_MW=50)
            energy = info["energy_capacity_MWh"]
            np.testing.assert_allclose(q.energy_MWh.iloc[[1, 3]], .5*energy, atol=1e-6)
            if upper:
                self.assertGreater(energy, 0)
            else:
                self.assertEqual(info["power_capacity_MW"], 0)

