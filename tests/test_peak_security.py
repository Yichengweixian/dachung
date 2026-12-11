import unittest
import pandas as pd
from run_peak_security import envelope


class EnvelopeTest(unittest.TestCase):
    def test_hourly_bounds(self):
        q=pd.DataFrame(dict(load=[171,170,90],wind=[0,0,50],solar=[0,0,80]))
        self.assertEqual(envelope(q,120,49),dict(required_power_MW=51,unavoidable_MWh=3,sufficient_cap_MW=250))

