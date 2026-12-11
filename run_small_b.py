"""Solve the three frozen U17 windows with the archived U16 small design."""
import argparse
from dataclasses import asdict
from pathlib import Path
import subprocess
import sys

import pandas as pd
import scipy

from run_surplus_diagnostic import export_model
from run_surplus_highs import OPTIONS, audit, hs, load, worker
from src.study_runtime import ROOT, StudyRun, configuration, dump, sha
from src.week_transfer import BASE, csv_bytes, inputs

RESULTS = ROOT/"results/optimization"
WEEKS = ("surplus", "lull", "peak")


def run_all(run_id):
    run = StudyRun("U17R03-small-b", "optimization", run_id)
    m = run.manifest
    m.update(code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
             scipy=scipy.__version__, highs=hs._Highs().version(), options=OPTIONS, outer_timeout=330)
    rows = []
    try:
        _, windows, frames, _ = inputs()
        if windows != load(RESULTS/"U17-v01/windows.json") or windows != m["freeze"]["windows"]:
            raise ValueError("Window selection or UTC dates changed")
        ref = pd.read_csv(ROOT/BASE,float_precision="round_trip").set_index("case").loc["B_free"]
        _, storage, thermal, economics = configuration()
        storage.update(energy_capacity_MWh=ref.E_MWh,power_capacity_MW=ref.P_MW)
        a = load(RESULTS/"U17R02-v01/audit.json")
        if not a["passed"] or not load(RESULTS/"U17R02-v01/bounds.json")["optimal"]:
            raise ValueError("Invalid archived comparison")
        for week in WEEKS:
            out = run.out/week
            out.mkdir()
            path = out/"input.csv"
            path.write_bytes(csv_bytes(frames[week]))
            if sha(path)!=windows[week]["input_sha256"]:
                raise ValueError(f"Frozen input differs for {week}")
        for week in WEEKS:
            out = run.out/week
            data = pd.read_csv(out/"input.csv",float_precision="round_trip")
            export_model(data,storage,thermal,economics,out,reset_steps=())
            meta = dict(storage=storage,thermal=thermal,economics=asdict(economics),reset_steps=[168],
                        model_sha256=sha(out/"model.mps"),artifacts={"columns.json":sha(out/"columns.json")})
            dump(out/"case.json",meta)
            with (out/"process.log").open("wb") as log:
                subprocess.run([sys.executable,__file__,"--worker",str(out)],timeout=330,check=True,
                               stdout=log,stderr=subprocess.STDOUT)
            bounds = load(out/"bounds.json")
            if not bounds["optimal"] or not bounds["feasible"]:
                raise ValueError(f"{week}: {bounds}")
            audit(out,meta,out/"input.csv",resets=(168,),case=f"{week}_B_small")
            report = load(out/"audit.json")
            row = report["metrics"]
            if not report["passed"]:
                raise ValueError(f"{week} readback failed")
            if week=="surplus":
                diff = {k:row[k]-a["metrics"][k] for k in ("total_cost_CNY","curtailment_MWh","unserved_MWh",
                                                          "unserved_hours","max_unserved_MW")}
                if diff["total_cost_CNY"]>1e-6:
                    raise ValueError("B cost exceeds A")
                dump(run.out/"surplus_comparison.json",dict(A=a["metrics"],B=row,B_minus_A=diff))
            rows.append(dict(start_UTC=windows[week]["start_UTC"],**row))
            pd.DataFrame(rows).to_csv(run.out/"summary.csv",index=False)
            m["cases"][week]=bounds
    except Exception as exc:
        dump(run.out/"failure.json",dict(error=repr(exc)))
        raise
    finally:
        m["formal_solves"]=sum((run.out/w/"preflight.json").exists() for w in WEEKS)
        m["case_artifacts"]={p.relative_to(run.out).as_posix():sha(p) for p in run.out.glob("*/*") if p.is_file()}
        run.finish("supported" if len(rows)==3 else "invalid",dict(accepted_cases=len(rows)))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--run-id")
    group.add_argument("--worker",type=Path)
    args=parser.parse_args()
    if args.worker:
        out=args.worker
        worker(out,out,load(out/"case.json"),expected_rows=2522)
    else:
        run_all(args.run_id)

