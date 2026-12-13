"""Solve the archived U17 MPS once using the native HiGHS bindings in SciPy."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np
import pandas as pd
import scipy
from scipy.optimize._highspy import _core as hs

from run_week_joint import DAYS, readback
from src.economic_model import EconomicParameters, capital_recovery_factor
from src.study_runtime import ROOT, StudyRun, dump, sha

OLD = ROOT/"results/optimization/U17R01-v01"
FIELDS = ("thermal","wind_used","solar_used","wind_curt","solar_curt","charge","discharge","unserved")
OPTIONS = dict(time_limit=300., mip_rel_gap=0., mip_abs_gap=0., mip_feasibility_tolerance=1e-9,
               primal_feasibility_tolerance=1e-9, threads=1)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(lp, names, manifest, expected_rows=2528):
    expected = {f"{f}_{i:04d}" for f in (*FIELDS,"charge_mode") for i in range(168)}
    expected.update(f"energy_{i:04d}" for i in range(169))
    expected.update(("energy_capacity_MWh","power_capacity_MW"))
    if (names != sorted(expected) or lp.col_names_ != [f"X{i:07d}" for i in range(len(names))]
            or lp.sense_!=hs.ObjSense.kMinimize or lp.offset_!=0 or lp.num_row_!=expected_rows):
        raise ValueError("MPS schema or objective mismatch")
    e=EconomicParameters(**manifest["economics"])
    rate=1000*168/e.hours_per_year*(capital_recovery_factor(e.discount_rate,e.storage_lifetime_years)
                                   +e.storage_fixed_om_fraction_per_year)
    coeff=dict(thermal=e.thermal_cost_CNY_per_MWh,wind_curt=e.curtailment_penalty_CNY_per_MWh,
               solar_curt=e.curtailment_penalty_CNY_per_MWh,unserved=e.load_shedding_penalty_CNY_per_MWh,
               discharge=e.storage_variable_om_CNY_per_MWh_discharged,
               energy_capacity_MWh=rate*e.storage_energy_capex_CNY_per_kWh,
               power_capacity_MW=rate*e.storage_power_capex_CNY_per_kW)
    for i,name in enumerate(names):
        binary=name.startswith("charge_mode_")
        if (lp.integrality_[i]==hs.HighsVarType.kInteger)!=binary:
            raise ValueError(name)
        if binary and (lp.col_lower_[i],lp.col_upper_[i])!=(0.,1.):
            raise ValueError(name)
        if name in ("energy_capacity_MWh","power_capacity_MW"):
            target = manifest["storage"][name]
            low, high = manifest.get("design_bounds", {}).get(name, (target, target))
            if max(abs(lp.col_lower_[i]-low), abs(lp.col_upper_[i]-high)) >= 1e-6:
                raise ValueError(name)
        key=name if name in coeff else name.rsplit("_",1)[0]
        if not math.isclose(lp.col_cost_[i],coeff.get(key,0.),abs_tol=1e-8,rel_tol=0):
            raise ValueError("Cost coefficient "+name)
    return {k:coeff[k] for k in ("energy_capacity_MWh","power_capacity_MW")}


def worker(out, model_dir=OLD, manifest=None, expected_rows=2528):
    native=hs._Highs()
    old=manifest if manifest is not None else load(OLD/"run_manifest.json")
    names=load(model_dir/"columns.json")
    if native.version()!="1.12.0" or sha(model_dir/"model.mps")!=old["model_sha256"] or sha(model_dir/"columns.json")!=old["artifacts"]["columns.json"]:
        raise ValueError("Archive/version mismatch")
    options = dict(OPTIONS, mip_rel_gap=old.get("relative_gap", 0.))
    for key,val in dict(**options,log_file=str(out/"highs.log")).items():
        if native.setOptionValue(key,val)!=hs.HighsStatus.kOk:
            raise ValueError(key)
    if native.readModel(str(model_dir/"model.mps"))!=hs.HighsStatus.kOk:
        raise ValueError("MPS read failed")
    coefficients=verify(native.getLp(),names,old,expected_rows)
    dump(out/"preflight.json",dict(mps_sha256=sha(model_dir/"model.mps"),columns_sha256=sha(model_dir/"columns.json"),
         rows=expected_rows,columns=len(names),binary=168,objective="minimize",offset=0,
         weekly_capacity_coefficients=coefficients,options=options,formal_invocations=1))
    start=perf_counter()
    rc=native.run()
    info=native.getInfo()
    status=native.getModelStatus()
    feasible=info.primal_solution_status==int(hs.kSolutionStatusFeasible) and native.getSolution().value_valid
    def finite(x):
        return x if math.isfinite(x) else None
    dump(out/"bounds.json",dict(status=native.modelStatusToString(status),run_status=str(rc),
         optimal=status==hs.HighsModelStatus.kOptimal,feasible=feasible,elapsed_seconds=perf_counter()-start,
         upper_CNY=finite(info.objective_function_value) if feasible else None,lower_CNY=finite(info.mip_dual_bound),
         native_relative_gap=finite(info.mip_gap),nodes=info.mip_node_count))
    if feasible:
        native.writeSolution(str(out/"highs.sol"),0)
        dump(out/"primal.json",dict(zip(names,native.getSolution().col_value)))


def audit(out, manifest=None, input_path=ROOT/"results/optimization/U17-v01/surplus_input.csv",
          resets=DAYS, case="surplus_A_small", cost_reference=None):
    old=manifest if manifest is not None else load(OLD/"run_manifest.json")
    v=load(out/"primal.json")
    data=pd.read_csv(input_path,float_precision="round_trip")
    q=data.rename(columns=dict(wind="wind_available",solar="solar_available")).copy()
    for f in (*FIELDS,"charge_mode"):
        q[f]=[v[f"{f}_{i:04d}"] for i in range(168)]
    state=np.array([v[f"energy_{i:04d}"] for i in range(169)])
    q["energy_start_MWh"],q["energy_MWh"]=state[:-1],state[1:]
    q["soc"]=q.energy_MWh/old["storage"]["energy_capacity_MWh"]
    q.to_csv(out/"hourly.csv",index=False,float_format="%.17g")
    saved=pd.read_csv(out/"hourly.csv",float_precision="round_trip")
    mode=saved.charge_mode
    err=float(np.minimum(abs(mode),abs(mode-1)).max())
    power=old["storage"]["power_capacity_MW"]
    if max(err,(saved.charge-power*mode).max(),(saved.discharge-power*(1-mode)).max())>=1e-6:
        raise ValueError("Integer mode audit failed")
    row,report=readback(saved,data,old["storage"],old["thermal"],EconomicParameters(**old["economics"]),
                        {"precision":{"native_objective":load(out/"bounds.json")["upper_CNY"] if cost_reference is None else cost_reference}},resets,case)
    dump(out/"audit.json",dict(**report,integer_error=err,metrics=row))


def main(run_id):
    run=StudyRun("U17R02-surplus-highs","optimization",run_id)
    run.manifest.update(options=OPTIONS,scipy=scipy.__version__,highs=hs._Highs().version(),outer_timeout=330,
                        code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip())
    try:
        with (run.out/"process.log").open("wb") as log:
            subprocess.run([sys.executable,__file__,"--worker",str(run.out)],stdout=log,stderr=subprocess.STDOUT,
                           check=True,timeout=330)
        b=load(run.out/"bounds.json")
        if b["feasible"]:
            audit(run.out)
        run.manifest["formal_solves"]=1
        run.finish("supported" if b["optimal"] and b["feasible"] else "inconclusive",b)
    except Exception as exc:
        run.manifest.update(formal_solves=int((run.out/"preflight.json").exists()),error=repr(exc))
        dump(run.out/"failure.json",{"error":repr(exc)})
        run.finish("invalid",{"error":repr(exc)})
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run-id")
    action.add_argument("--worker",type=Path)
    args=parser.parse_args()
    worker(args.worker) if args.worker else main(args.run_id)

