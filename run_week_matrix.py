"""Complete U17 with six read-only references and twelve new solves."""
import argparse
from dataclasses import asdict
from pathlib import Path
import subprocess
import sys

import pandas as pd
import scipy

from run_surplus_diagnostic import export_model
from run_surplus_highs import OPTIONS, audit, hs, load, worker
from run_week_joint import DAYS, readback
from src.study_runtime import ROOT, StudyRun, configuration, dump, sha
from src.week_matrix import WEEKS, boundary, comparisons
from src.week_transfer import BASE

RESULTS = ROOT/"results/optimization"
REFERENCE = {"surplus_A_large":"U17-v01","surplus_B_large":"U17-v01",
             "surplus_A_small":"U17R02-v01", **{w+"_B_small":"U17R03-v02" for w in WEEKS}}
NEW = [f"{w}_{kind}" for w in WEEKS[1:] for kind in ("A_large","B_large","A_small")]
NEW += [f"{w}_{r}_free" for w in WEEKS for r in "AB"]


def csv(path):
    return pd.read_csv(path,float_precision="round_trip")


def archived(case, data, storage, thermal, econ, resets):
    rid=REFERENCE[case]
    folder=RESULTS/rid
    if rid=="U17-v01":
        info=load(folder/"run_manifest.json")["cases"][case]
        if info["solver_status"]!="Optimal" or not load(folder/"audit.json")[case]["passed"]:
            raise ValueError(case)
        path=folder/f"{case}_hourly.csv"
        solver="CBC "+info["cbc_version"]
    else:
        if rid=="U17R03-v02":
            folder=folder/case.split("_")[0]
        bounds=load(folder/"bounds.json")
        if not bounds["optimal"] or not load(folder/"audit.json")["passed"]:
            raise ValueError(case)
        info={"precision":{"native_objective":bounds["upper_CNY"]}}
        path=folder/"hourly.csv"
        solver="HiGHS 1.12.0"
    row,report=readback(csv(path),data,storage,thermal,econ,info,resets,case)
    report.update(source=rid,hourly=path.relative_to(ROOT).as_posix(),sha256=sha(path))
    return row,report,solver


def execute(out,case,path,storage,thermal,econ,resets,upper, relative_gap=0.):
    out.mkdir()
    E,P=storage["energy_capacity_MWh"],storage["power_capacity_MW"]
    limits=(0,upper[0],0,upper[1]) if case.endswith("free") else (E,E,P,P)
    export_model(csv(path),storage,thermal,econ,out,reset_steps=resets[:-1],capacity_bounds=limits)
    meta=dict(storage=storage,thermal=thermal,economics=asdict(econ),reset_steps=resets,
              design_bounds=dict(energy_capacity_MWh=limits[:2],power_capacity_MW=limits[2:]),
              model_sha256=sha(out/"model.mps"),artifacts={"columns.json":sha(out/"columns.json")})
    meta["relative_gap"] = relative_gap
    dump(out/"case.json",meta)
    with (out/"process.log").open("wb") as log:
        subprocess.run([sys.executable,__file__,"--worker",str(out)],stdout=log,stderr=subprocess.STDOUT,
                       timeout=330,check=True)
    bounds=load(out/"bounds.json")
    if not bounds["optimal"] or not bounds["feasible"]:
        raise ValueError(bounds)
    primal=load(out/"primal.json")
    for key,(lo,hi) in meta["design_bounds"].items():
        if not lo-1e-6<=primal[key]<=hi+1e-6:
            raise ValueError(key)
        storage[key]=primal[key]
    audit(out,meta,path,resets,case)
    report=load(out/"audit.json")
    return report["metrics"],report,"HiGHS 1.12.0"


def main(run_id):
    run=StudyRun("U17R05-matrix","optimization",run_id)
    m=run.manifest
    _,s,t,e=configuration()
    designs=csv(ROOT/BASE).set_index("case")
    upper=m["freeze"]["upper"]
    m.update(options=OPTIONS,outer_timeout=330,highs=hs._Highs().version(),scipy=scipy.__version__,
             thermal=t,economics=asdict(e),storage_parameters=s,
             code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip())
    rows,reports={},{}
    case="input"
    try:
        for week in WEEKS:
            if sha(RESULTS/"U17R03-v02"/week/"input.csv")!=m["freeze"]["windows"][week]["input_sha256"]:
                raise ValueError(week)
        for case in [*REFERENCE,*NEW]:
            week,rule,design=case.split("_")
            path=RESULTS/"U17R03-v02"/week/"input.csv"
            data=csv(path)
            resets=DAYS if rule=="A" else (168,)
            ref=designs.loc["A_free" if design=="large" else "B_free"]
            storage=dict(s,energy_capacity_MWh=ref.E_MWh,power_capacity_MW=ref.P_MW)
            if case in REFERENCE:
                row,report,solver=archived(case,data,storage,t,e,resets)
            else:
                row,report,solver=execute(run.out/case,case,path,storage,t,e,resets,upper)
            if not report["passed"]:
                raise ValueError(case)
            row.update(week=week,rule=rule,design=design,source_run_id=REFERENCE.get(case,run_id),
                       solver=solver,status="Optimal",audit="passed",
                       renewable_utilization_pct=100*(1-row["curtailment_MWh"]/(data.wind+data.solar).sum()),
                       boundary=boundary(row["E_MWh"],row["P_MW"],upper))
            rows[case]=row
            reports[case]=report
            dump(run.out/"audit.json",reports)
            pd.DataFrame(rows.values()).to_csv(run.out/"summary.csv",index=False)
            m["cases"][case]=dict(source=row["source_run_id"],solver=solver,objective_error=report["objective_error_CNY"])
            checks=comparisons(rows)
            dump(run.out/"cost_checks.json",checks)
        if len(checks)!=21 or len(rows)!=18:
            raise ValueError("Incomplete matrix")
    except Exception as exc:
        dump(run.out/"failure.json",dict(case=case,error=repr(exc)))
        raise
    finally:
        m["formal_solves"]=len(list(run.out.glob("*/preflight.json")))
        m["case_artifacts"]={p.relative_to(run.out).as_posix():sha(p) for p in run.out.glob("*/*") if p.is_file()}
        run.finish("invalid" if (run.out/"failure.json").exists() else "supported",dict(rows=len(rows)))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--run-id")
    group.add_argument("--worker",type=Path)
    args=parser.parse_args()
    if args.worker:
        meta=load(args.worker/"case.json")
        worker(args.worker,args.worker,meta,2521+len(meta["reset_steps"]))
    else:
        main(args.run_id)

