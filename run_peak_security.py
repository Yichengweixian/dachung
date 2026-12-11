"""Peak-week adequacy diagnostics using the archived U17 weekly model."""
import argparse
import math
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np
import pandas as pd

from run_surplus_diagnostic import export_model
from run_surplus_highs import OPTIONS, audit, hs, load
from src.economic_model import EconomicParameters
from src.study_runtime import ROOT, StudyRun, dump, sha

BASE = ROOT/"results/optimization/U17R03-v02/peak"
UNIT = "U17R04-peak-security"


def envelope(data, thermal_max, power):
    deficit = data.load-data.wind-data.solar-thermal_max
    return dict(required_power_MW=max(0.,float(deficit.max())),
                unavoidable_MWh=float((deficit-power).clip(lower=0).sum()),
                sufficient_cap_MW=float(max(data.load.max(),(data.wind+data.solar+thermal_max).max())))


def ok(status):
    if status != hs.HighsStatus.kOk:
        raise RuntimeError(str(status))


def solve(out):
    stage = out.name
    native = hs._Highs()
    if native.version() != "1.12.0":
        raise ValueError("Unexpected HiGHS version")
    for key,value in dict(**OPTIONS,log_file=str(out/"highs.log")).items():
        ok(native.setOptionValue(key,value))
    ok(native.readModel(str(out/"model.mps")))
    lp = native.getLp()
    names = load(out/"columns.json")
    if lp.col_names_ != [f"X{i:07d}" for i in range(len(names))] or lp.num_row_!=2522:
        raise ValueError("Unexpected weekly model schema")
    weekly_cost = np.array(lp.col_cost_)
    indices = np.arange(len(names),dtype=np.int32)
    shed = np.array([names.index(f"unserved_{i:04d}") for i in range(168)],dtype=np.int32)
    if stage!="min_shed":
        ok(native.changeColsBounds(len(shed),shed,np.zeros(168),np.zeros(168)))
    if stage!="joint":
        coeff = np.zeros(len(names))
        if stage=="min_shed":
            coeff[shed]=1.
        else:
            coeff[names.index("power_capacity_MW")]=1.
        ok(native.changeColsCost(len(names),indices,coeff))
    ok(native.writeModel(str(out/"diagnostic.mps")))
    dump(out/"start.json",dict(stage=stage,options=OPTIONS,version=native.version()))
    start=perf_counter()
    rc=native.run()
    status=native.getModelStatus()
    info=native.getInfo()
    feasible=info.primal_solution_status==int(hs.kSolutionStatusFeasible) and native.getSolution().value_valid
    report=dict(status=native.modelStatusToString(status),return_status=str(rc),elapsed_seconds=perf_counter()-start,
                feasible=feasible,objective=info.objective_function_value if feasible else None,
                unit={"min_shed":"MWh","min_power":"MW","joint":"CNY"}[stage],
                lower_bound=info.mip_dual_bound if math.isfinite(info.mip_dual_bound) else None)
    if feasible:
        values=native.getSolution().col_value
        ok(native.writeSolution(str(out/"highs.sol"),0))
        dump(out/"primal.json",dict(zip(names,values)))
        report["weekly_cost_reference"]=float(weekly_cost@values+lp.offset_)
    dump(out/"status.json",report)


def main(run_id):
    run=StudyRun(UNIT,"optimization",run_id)
    data=pd.read_csv(BASE/"input.csv",float_precision="round_trip")
    base=load(BASE/"case.json")
    baseline=load(BASE/"audit.json")["metrics"]
    original=pd.read_csv(BASE/"hourly.csv",float_precision="round_trip")
    E,P=base["storage"]["energy_capacity_MWh"],base["storage"]["power_capacity_MW"]
    bound=envelope(data,base["thermal"]["thermal_max_MW"],P)
    cap=run.manifest["freeze"]["P_cap"]
    rows=[dict(baseline,case="archived_cost_optimum")]
    run.manifest.update(options=OPTIONS,highs=hs._Highs().version(),outer_seconds=330,analytic_bounds=bound,
                        code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip())
    verdict="invalid"
    try:
        if bound["sufficient_cap_MW"]>cap or abs(original.unserved.sum()-baseline["unserved_MWh"])>=1e-6:
            raise ValueError("Bounds or baseline check failed")
        for stage in ("min_shed","min_power","joint"):
            out=run.out/stage
            out.mkdir()
            bounds=(E,E,P,P) if stage=="min_shed" else (E,E,0,cap)
            if stage=="joint":
                bounds=(0,run.manifest["freeze"]["E_cap"],0,cap)
            export_model(data,base["storage"],base["thermal"],EconomicParameters(**base["economics"]),
                         out,reset_steps=(),capacity_bounds=bounds)
            if sha(out/"columns.json")!=sha(BASE/"columns.json") or (stage=="min_shed" and sha(out/"model.mps")!=sha(BASE/"model.mps")):
                raise ValueError("Weekly model identity mismatch")
            with (out/"process.log").open("wb") as log:
                subprocess.run([sys.executable,__file__,"--worker",str(out)],stdout=log,stderr=subprocess.STDOUT,
                               timeout=330,check=True)
            status=load(out/"status.json")
            run.manifest["cases"][stage]=status
            if stage=="min_power" and status["status"]=="Infeasible":
                rows.append(dict(case=stage,status="Infeasible"))
                continue
            if status["status"]!="Optimal":
                verdict="inconclusive"
                break
            v=load(out/"primal.json")
            energy,power=v["energy_capacity_MWh"],v["power_capacity_MW"]
            if not(bounds[0]-1e-6<=energy<=bounds[1]+1e-6 and bounds[2]-1e-6<=power<=bounds[3]+1e-6):
                raise ValueError("Design outside bounds")
            actual=dict(base,storage=dict(base["storage"],energy_capacity_MWh=energy,power_capacity_MW=power))
            audit(out,actual,BASE/"input.csv",(168,),stage,cost_reference=status["weekly_cost_reference"])
            report=load(out/"audit.json")
            row=report["metrics"]
            actual_obj=row[{"min_shed":"unserved_MWh","min_power":"P_MW","joint":"total_cost_CNY"}[stage]]
            error=abs(actual_obj-status["objective"])
            if error>=1e-6 or (stage!="min_shed" and abs(row["unserved_MWh"])>=1e-6):
                raise ValueError("Stage objective or zero-shedding check failed")
            if stage=="min_shed" and row["unserved_MWh"]<bound["unavoidable_MWh"]-1e-6:
                raise ValueError("Below physical lower bound")
            if stage=="min_power" and power<bound["required_power_MW"]-1e-6:
                raise ValueError("Below necessary power")
            report["stage_objective_error"]=error
            dump(out/"audit.json",report)
            rows.append(dict(row,status="Optimal"))
            if stage in ("min_power","joint"):
                verdict="supported"
                break
    except subprocess.TimeoutExpired as exc:
        verdict="inconclusive"
        dump(run.out/"timeout.json",dict(error=str(exc)))
    except Exception as exc:
        dump(run.out/"failure.json",dict(error=repr(exc)))
        raise
    finally:
        pd.DataFrame(rows).to_csv(run.out/"summary.csv",index=False)
        run.manifest["formal_solves"]=len(list(run.out.glob("*/start.json")))
        run.manifest["case_artifacts"]={p.relative_to(run.out).as_posix():sha(p) for p in run.out.glob("*/*") if p.is_file()}
        run.finish(verdict,dict(analytic_bounds=bound))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--worker",type=Path)
    group.add_argument("--run-id")
    args=parser.parse_args()
    solve(args.worker) if args.worker else main(args.run_id)

