import unittest
from run_surplus_highs import OLD, hs, load, verify


class ArchiveTest(unittest.TestCase):
    def test_mapping_and_objective(self):
        native=hs._Highs()
        self.assertEqual(native.readModel(str(OLD/"model.mps")),hs.HighsStatus.kOk)
        names=load(OLD/"columns.json")
        manifest=load(OLD/"run_manifest.json")
        verify(native.getLp(),names,manifest)
        with self.assertRaises(ValueError):
            verify(native.getLp(),names[::-1],manifest)

