"""Single CBC invocation on the frozen U17 model, retaining native evidence."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import re
import struct
import subprocess
from time import perf_counter
from unittest.mock import patch

import numpy as np
import pandas as pd
import pulp

from run_week_joint import DAYS, readback
from src import joint_capacity_optimization as joint
from src.study_runtime import ROOT, StudyRun, configuration, dump, sha
from src.week_transfer import BASE


class ModelReady(Exception):
    """Intercept the solve boundary to use the unchanged, registered U17 algebra."""


def export_model(data, storage, thermal, econ, out, reset_steps=DAYS[:-1], capacity_bounds=None):
    def export(lp, solver):
        variables, *_ = lp.writeMPS(str(out/"model.mps"), rename=1)
        dump(out/"columns.json",[v.name for v in variables])
        raise ModelReady

    E, P = storage["energy_capacity_MWh"], storage["power_capacity_MW"]
    el, eu, pl, pu = capacity_bounds if capacity_bounds is not None else (E, E, P, P)
    with patch.object(pulp.LpProblem,"solve",export):
        try:
            joint.solve_joint_capacity_dispatch(data,storage,thermal,asdict(econ),
                energy_capacity_lower_MWh=el,energy_capacity_upper_MWh=eu,
                power_capacity_lower_MW=pl,power_capacity_upper_MW=pu,reset_steps=reset_steps)
        except ModelReady:
            return
    raise RuntimeError("Missing MPS export")


def bounds(log):
    def number(label):
        m=re.search(r"^"+label+r":\s+([-+.\deE]+)",log,re.M)
        return float(m[1]) if m else None

    result=re.findall(r"^Result - (.+)$",log,re.M)
    status=result[-1].strip() if result else "no final native status"
    upper,lower=number("Objective value"),number("Lower bound")
    source={"upper":"final","lower":"final"}
    if upper is not None and abs(upper)>=1e49:
        upper=None  # CBC may print its infinity sentinel after a time stop.
    partial=re.findall(r"Partial search - best objective ([-+.\deE]+) \(best possible ([-+.\deE]+)\).*?\(([\d.]+) seconds\)",log)
    if partial:
        u,l,t=partial[-1]
        if upper is None and abs(float(u))<1e49:
            upper=float(u)
            source["upper"]=f"partial search at {t} CBC seconds (printed precision)"
        if lower is None:
            lower=float(l)
            source["lower"]=f"partial search at {t} CBC seconds"
    progress=re.findall(r"([-+.\deE]+) best solution, best possible ([-+.\deE]+) \(([\d.]+) seconds\)",log)
    if status=="Optimal solution found" and upper is not None:
        lower=upper
        source["lower"]="native optimality proof"
    for side,val in (("upper",upper),("lower",lower)):
        if val is None:
            source[side]="unavailable"
            if progress:
                u,l,t=progress[-1]
                if side=="upper" and abs(float(u))<1e49:
                    upper=float(u)
                elif side=="lower":
                    lower=float(l)
                else:
                    continue
                source[side]=f"last visible node record at {t} CBC seconds"
    gap=upper-lower if None not in (lower,upper) else None
    return dict(native_status=status,upper_CNY=upper,lower_CNY=lower,absolute_gap_CNY=gap,
                relative_gap=gap/abs(upper) if gap is not None and upper else None,source=source)


def audit_solution(out,data,s,t,e):
    names=json.loads((out/"columns.json").read_text(encoding="utf-8"))
    raw=(out/"solution.bin").read_bytes()
    rows,cols,objective=struct.unpack_from("=iid",raw)
    if cols!=len(names) or len(raw)!=16+16*(rows+cols):
        raise ValueError("Unexpected native solution layout")
    values=dict(zip(names,struct.unpack_from(f"={cols}d",raw,16+16*rows)))
    q=data.rename(columns={"wind":"wind_available","solar":"solar_available"}).copy()
    for field in ("thermal","wind_used","solar_used","wind_curt","solar_curt","charge","discharge","unserved"):
        q[field]=[values[f"{field}_{i:04d}"] for i in range(168)]
    for k in ("energy_capacity_MWh","power_capacity_MW"):
        if abs(values[k]-s[k])>=1e-6:
            raise ValueError("Fixed design mismatch")
    state=np.array([values[f"energy_{i:04d}"] for i in range(169)])
    q["energy_start_MWh"],q["energy_MWh"]=state[:-1],state[1:]
    q["soc"]=q.energy_MWh/s["energy_capacity_MWh"]
    q.to_csv(out/"hourly.csv",index=False,float_format="%.17g")
    saved=pd.read_csv(out/"hourly.csv",float_precision="round_trip")
    from src.optimization_validation import audit_dispatch
    audit=audit_dispatch(saved,data,s,t)
    audit.update(saved_native_objective=objective,
                 reset_error_MWh=float(abs(saved.energy_MWh.iloc[np.array(DAYS)-1]-s["soc_initial"]*s["energy_capacity_MWh"]).max()),
                 midnight_ramps_MW=saved.thermal.diff().iloc[list(DAYS[:-1])].tolist())
    if not audit["passed"] or audit["reset_error_MWh"]>=1e-6:
        audit.update(passed=False,classification="saved vector failed physical audit")
        return None,audit
    return readback(saved,data,s,t,e,{"precision":{"native_objective":objective}},DAYS,"surplus_A_small")


def main(run_id):
    run=StudyRun("U17R01-surplus-time-limit","optimization",run_id)
    out,m=run.out,run.manifest
    case="surplus_A_small"
    try:
        path=ROOT/"results/optimization/U17-v01/surplus_input.csv"
        original=json.loads((ROOT/"instructions/studies/U17-week-transfer/freeze.json").read_text(encoding="utf-8"))
        if sha(path)!=original["windows"]["surplus"]["input_sha256"]:
            raise ValueError("U17 input hash mismatch")
        data=pd.read_csv(path,float_precision="round_trip")
        ref=pd.read_csv(ROOT/BASE,float_precision="round_trip").set_index("case").loc["B_free"]
        _,s,t,e=configuration()
        s.update(energy_capacity_MWh=ref.E_MWh,power_capacity_MW=ref.P_MW)
        export_model(data,s,t,e,out)
        exe=Path(pulp.PULP_CBC_CMD().path).resolve()
        argv=[str(exe),"model.mps","-primalTolerance","1e-9","-integerTolerance","1e-9","-ratioGap","0",
              "-allowableGap","0","-threads","0","-seconds","300","-branch","-printingOptions","all",
              "-solution","solution.txt","-saveSolution","solution.bin","-quit"]
        m.update(case=case,command=argv,cwd=str(out),formal_solves=1,outer_timeout_seconds=330,
                 model_sha256=sha(out/"model.mps"),cbc_sha256=sha(exe),storage=s,thermal=t,economics=asdict(e),
                 code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip())
        dump(out/"run_manifest.json",m)
        start=perf_counter()
        with (out/"cbc.log").open("wb") as log:
            try:
                p=subprocess.run(argv,cwd=out,stdout=log,stderr=subprocess.STDOUT,timeout=330)
                m["returncode"]=p.returncode
            except subprocess.TimeoutExpired:
                m["outer_timeout"]=True
            finally:
                m["elapsed_wall_seconds"]=perf_counter()-start
        log=(out/"cbc.log").read_text(errors="replace")
        report=bounds(log)
        dump(out/"bounds.json",report)
        m.update(cbc_version=re.search(r"Version:\s*([\d.]+)",log)[1],exit_reason=report["native_status"])
        optimal=report["native_status"]=="Optimal solution found" and m.get("returncode")==0
        audit={"passed":False,"classification":"no saved feasible solution"}
        if (out/"solution.bin").exists() and report["upper_CNY"] is not None:
            row,audit=audit_solution(out,data,s,t,e)
            if audit["passed"]:
                audit.update(metrics=row,classification="optimal" if optimal else "feasible, optimality unproven")
        dump(out/"audit.json",audit)
        if optimal and not audit["passed"]:
            raise ValueError("Optimal status without feasible audited solution")
        run.finish("supported" if optimal else "inconclusive",dict(optimal=optimal,**report))
    except Exception as exc:
        m.update(error=repr(exc),status="blocked",verdict="invalid")
        dump(out/"run_manifest.json",m)
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run-id",required=True)
    main(parser.parse_args().run_id)

