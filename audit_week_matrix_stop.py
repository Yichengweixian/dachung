"""Offline U17R05-v01 readback and accounting after the time stop."""
import subprocess
import pandas as pd
from run_week_matrix import RESULTS, csv, load, audit, DAYS, ROOT, sha, dump, NEW
from src.week_matrix import WEEKS, comparisons

out=RESULTS/"U17R05-v01"
m=load(out/"run_manifest.json")
for name,digest in (m["artifacts"]|m["case_artifacts"]).items():
    if sha(out/name)!=digest:
        raise ValueError(name)
table=csv(out/"summary.csv").set_index("case")
assert len(comparisons(table.to_dict("index")))==6 and len(table)==12
folder=out/"surplus_A_free"
status=load(folder/"bounds.json")
assert status["feasible"] and not status["optimal"]
values=load(folder/"primal.json")
meta=load(folder/"case.json")
for key,(lo,hi) in meta["design_bounds"].items():
    if not lo<=values[key]<=hi:
        raise ValueError(key)
    meta["storage"][key]=values[key]
audit(folder,meta,RESULTS/"U17R03-v02/surplus/input.csv",DAYS,"surplus_A_free_candidate")
report=load(folder/"audit.json")
report["classification"]="feasible, optimality unproven"
dump(folder/"audit.json",report)
metrics=["total_cost_CNY","curtailment_MWh","unserved_MWh","unserved_hours","max_unserved_MW","renewable_utilization_pct"]
for week in WEEKS:
    pairs=[]
    for design in ("large","small"):
        delta=table.loc[f"{week}_B_{design}",metrics]-table.loc[f"{week}_A_{design}",metrics]
        pairs.append(dict(design=design,**delta.to_dict()))
    pd.DataFrame(pairs).to_csv(out/f"{week}_B_minus_A.csv",index=False)
diffs=[]
for week in WEEKS:
    for rule in "AB":
        delta=table.loc[f"{week}_{rule}_large",metrics]-table.loc[f"{week}_{rule}_small",metrics]
        diffs.append(dict(week=week,rule=rule,**delta.to_dict()))
pd.DataFrame(diffs).to_csv(out/"large_minus_small.csv",index=False)
for case in NEW[6:]:
    week,rule,design=case.split("_")
    table.loc[case,["week","rule","design","status"]]=[week,rule,design,"not run"]
table.loc[folder.name,["status","audit","solver","source_run_id"]]=[status["status"],"feasible only","HiGHS 1.12.0",out.name]
table.to_csv(out/"matrix_status.csv")
m.update(status="blocked",failure_case=folder.name,unrun=5)
m["case_artifacts"].update({p.relative_to(out).as_posix():sha(p) for p in folder.iterdir()})
m["artifacts"].update({p.name:sha(p) for p in out.glob("*.csv")})
m["report_commit"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
dump(out/"run_manifest.json",m)
