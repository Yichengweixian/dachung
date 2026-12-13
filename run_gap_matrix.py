"""Read the twelve accepted fixed schedules, then solve six weekly designs."""
import argparse
from dataclasses import asdict
import re
import subprocess

import pandas as pd
import scipy

from run_week_matrix import RESULTS, BASE, DAYS, OPTIONS, csv, execute, hs, load, readback
from src.gap_matrix import qualify, savings
from src.study_runtime import ROOT, StudyRun, configuration, dump, sha
from src.week_matrix import WEEKS, boundary

PREV=RESULTS/"U17R05-v01"


def fixed(row):
    case=row["case"]
    folder=RESULTS/row["source_run_id"]
    if folder.name=="U17-v01":
        log=(folder/f"{case}_cbc.log").read_text(errors="replace")
        if "Result - Optimal solution found" not in log:
            raise ValueError(case)
        cost=load(folder/"run_manifest.json")["cases"][case]["precision"]["native_objective"]
        elapsed=float(re.search(r"Time \(Wallclock seconds\):\s*([\d.]+)",log)[1])
        b=dict(upper_CNY=cost,lower_CNY=cost,native_relative_gap=0.,elapsed_seconds=elapsed,
               status="Optimal",feasible=True,optimal=True)
        return folder/f"{case}_hourly.csv",b
    if folder.name=="U17R03-v02":
        folder=folder/row["week"]
    if folder==PREV:
        folder=folder/case
    return folder/"hourly.csv",load(folder/"bounds.json")


def main(run_id):
    run=StudyRun("U17R06-gap","optimization",run_id)
    m=run.manifest
    limit=m["freeze"]["mip_rel_gap"]
    upper=m["freeze"]["upper"]
    _,storage,thermal,econ=configuration()
    m.update(options=dict(OPTIONS,mip_rel_gap=limit),highs=hs._Highs().version(),scipy=scipy.__version__,
             outer_seconds=330,thermal=thermal,economics=asdict(econ),storage=storage,
             code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip())
    rows,reports,checks={},{},{}
    case="preflight"
    verdict="invalid"
    try:
        inputs={w:RESULTS/"U17R03-v02"/w/"input.csv" for w in WEEKS}
        designs=csv(ROOT/BASE).set_index("case")
        for week,path in inputs.items():
            if sha(path)!=m["freeze"]["windows"][week]["input_sha256"]:
                raise ValueError(week)
        for row in csv(PREV/"summary.csv").to_dict("records"):
            case=row["case"]
            path,b=fixed(row)
            ref=designs.loc["A_free" if row["design"]=="large" else "B_free"]
            s=dict(storage,energy_capacity_MWh=ref.E_MWh,power_capacity_MW=ref.P_MW)
            resets=DAYS if row["rule"]=="A" else (168,)
            actual,report=readback(csv(path),csv(inputs[row["week"]]),s,thermal,econ,
                                   {"precision":{"native_objective":b["upper_CNY"]}},resets,case)
            if any(abs(row[k]-v)>=1e-6 for k,v in actual.items() if k!="case"):
                raise ValueError(case)
            report.update(source=path.relative_to(ROOT).as_posix(),sha256=sha(path))
            reports[case]=report
            rows[case]=row|qualify(b,limit)
        if len(rows)!=12:
            raise ValueError("Missing fixed rows")
        for week in WEEKS:
            for design in ("small","large"):
                checks[f"{week}_{design}"]=savings(rows[f"{week}_A_{design}"],rows[f"{week}_B_{design}"])
        dump(run.out/"audit.json",reports)
        for week,path in inputs.items():
            data=csv(path)
            for rule in "AB":
                case=f"{week}_{rule}_free"
                out=run.out/case
                resets=DAYS if rule=="A" else (168,)
                row,report,solver=execute(out,case,path,storage.copy(),thermal,econ,resets,upper,limit)
                b=load(out/"bounds.json")
                if load(out/"preflight.json")["options"]!=m["options"] or not report["passed"]:
                    raise ValueError(case)
                row.update(qualify(b,limit))
                row.update(week=week,rule=rule,design="free",source_run_id=run_id,solver=solver,
                           status=b["status"],audit="passed",boundary=boundary(row["E_MWh"],row["P_MW"],upper),
                           renewable_utilization_pct=100*(1-row["curtailment_MWh"]/(data.wind+data.solar).sum()))
                for design in ("large","small"):
                    checks[f"{case}_vs_{design}"]=savings(rows[f"{week}_{rule}_{design}"],row)
                if rule=="B":
                    checks[f"{week}_free"]=savings(rows[f"{week}_A_free"],row)
                rows[case]=row
                reports[case]=report
                dump(run.out/"audit.json",reports)
                dump(run.out/"intervals.json",checks)
                pd.DataFrame(rows.values()).to_csv(run.out/"summary.csv",index=False)
        verdict="supported"
    except Exception as exc:
        dump(run.out/"failure.json",dict(case=case,error=repr(exc)))
        raise
    finally:
        m["formal_solves"]=len(list(run.out.glob("*/preflight.json")))
        m["case_artifacts"]={p.relative_to(run.out).as_posix():sha(p) for p in run.out.glob("*/*") if p.is_file()}
        m["cases"]={k:v["source_run_id"] for k,v in rows.items()}
        run.finish(verdict,dict(rows=len(rows),checks=len(checks)))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run-id",required=True)
    main(parser.parse_args().run_id)

