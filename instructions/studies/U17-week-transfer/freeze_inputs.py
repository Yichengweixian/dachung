"""From repo root: python -m instructions.studies.U17-week-transfer.freeze_inputs"""
import hashlib
from src.study_runtime import ROOT, dump, sha
from src.week_transfer import ANNUAL, BASE, UNIT, csv_bytes, inputs

if __name__ == "__main__":
    candidates, windows, _, bounds = inputs()
    unit = ROOT/"instructions/studies"/UNIT
    paths = [ANNUAL,BASE,"data/raw/U10-master-v01/main/request.json","config/economics.json",
             "config/no_storage.json","config/optimization.json","config/storage.json","src/cbc_full_precision.py",
             "src/joint_capacity_optimization.py","src/week_transfer.py","run_week_joint.py","run_week_storage.py",
             "src/optimization_validation.py",str((unit/"decision-rule.md").relative_to(ROOT).as_posix())]
    dump(unit/"freeze.json",dict(sha256={p:sha(ROOT/p) for p in paths}, windows=windows, upper=bounds,
         candidates_sha256=hashlib.sha256(csv_bytes(candidates)).hexdigest(),budget=18,verdict=None))

