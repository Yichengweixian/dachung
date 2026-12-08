"""Run U17's 18 pre-registered weekly comparisons."""
import argparse
from dataclasses import asdict
import re
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from run_week_joint import DAYS, TOL, readback
from src.joint_capacity_optimization import solve_joint_capacity_dispatch
from src.study_runtime import ROOT, StudyRun, configuration, dump, sha
from src.week_transfer import BASE, UNIT, csv_bytes, inputs


def verify_order(rows, group, design, cost):
    if group == "B" and cost > rows["A_"+design]["total_cost_CNY"]+TOL:
        raise ValueError("Weekly closure cost exceeds daily closure")
    if design == "free" and any(cost > rows[group+"_"+d]["total_cost_CNY"]+TOL for d in ("large","small")):
        raise ValueError("Free optimum exceeds a feasible fixed design")


def figure(run, summary):
    free = summary[summary.design=="free"]
    fig, axes = plt.subplots(1,3,figsize=(12,4))
    for ax, col, title, scale in zip(axes,["E_MWh","P_MW","total_cost_CNY"],
                                    ["Energy (MWh)","Power (MW)","Weekly cost (million CNY)"],[1,1,1e6]):
        (free.pivot(index="week",columns="rule",values=col)/scale).plot.bar(ax=ax,rot=0)
        ax.set(xlabel="",title=title)
        ax.legend(title="Reset rule")
    fig.tight_layout()
    run.fig.mkdir(parents=True,exist_ok=False)
    path = run.fig/"free_designs.png"
    fig.savefig(path,dpi=160)
    plt.close(fig)
    return path


def main(run_id):
    run = StudyRun(UNIT,"optimization",run_id)
    m = run.manifest
    freeze = m["freeze"]
    _, s,t,e = configuration()
    c,windows,frames,upper = inputs()
    ref = pd.read_csv(ROOT/BASE,float_precision="round_trip").set_index("case")
    m.update(formal_solves=0, fixed_solves=0, free_solves=0, thermal=t, economics=asdict(e), storage=s,
             time_step_hours=1,code_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip())
    case = "preflight"
    summary, audits = [], {}
    try:
        (run.out/"candidates.csv").write_bytes(csv_bytes(c))
        if (sha(run.out/"candidates.csv")!=freeze["candidates_sha256"] or
                windows!=freeze["windows"] or upper!=freeze["upper"]):
            raise ValueError("Preflight differs from frozen selection")
        dump(run.out/"windows.json",windows)
        for week,frame in frames.items():
            path = run.out/f"{week}_input.csv"
            path.write_bytes(csv_bytes(frame))
            if sha(path)!=windows[week]["input_sha256"]:
                raise ValueError("Window hash mismatch")
            data = pd.read_csv(path,float_precision="round_trip")
            rows = {}
            for design, source in (("large","A_free"),("small","B_free"),("free",None)):
                for group in ("A","B"):
                    case = f"{week}_{group}_{design}"
                    el,pl = 0.,0.
                    eu,pu = upper
                    if source:
                        el=eu=float(ref.at[source,"E_MWh"])
                        pl=pu=float(ref.at[source,"P_MW"])
                    resets = DAYS if group=="A" else (168,)
                    m["formal_solves"]+=1
                    m["fixed_solves" if source else "free_solves"]+=1
                    dump(run.out/"run_manifest.json",m)
                    q,info = solve_joint_capacity_dispatch(data,s,t,asdict(e),energy_capacity_lower_MWh=el,
                        energy_capacity_upper_MWh=eu,power_capacity_lower_MW=pl,power_capacity_upper_MW=pu,
                        reset_steps=resets[:-1])
                    log=info.pop("cbc_log")
                    (run.out/f"{case}_cbc.log").write_text(log,encoding="utf-8")
                    info.update(reset_steps=resets,cbc_version=re.search(r"Version:\s*([\d.]+)",log).group(1))
                    m["cases"][case]=info
                    path=run.out/f"{case}_hourly.csv"
                    q.to_csv(path,index=False,float_format="%.17g")
                    E,P=info["energy_capacity_MWh"],info["power_capacity_MW"]
                    if not (el-TOL<=E<=eu+TOL and pl-TOL<=P<=pu+TOL):
                        raise ValueError("Design outside bounds")
                    row,audit=readback(pd.read_csv(path,float_precision="round_trip"),data,
                        dict(s,energy_capacity_MWh=E,power_capacity_MW=P),t,e,info,resets,case)
                    row.update(week=week,rule=group,design=design,
                               boundary=",".join(k for k,v in (("E_min",E),("E_max",upper[0]-E),
                               ("P_min",P),("P_max",upper[1]-P)) if abs(v)<=TOL) or "none")
                    rows[group+"_"+design]=row
                    summary.append(row)
                    audits[case]=audit
                    dump(run.out/"audit.json",audits)
                    pd.DataFrame(summary).to_csv(run.out/"summary.csv",index=False)
                    verify_order(rows,group,design,row["total_cost_CNY"])
        path=figure(run,pd.DataFrame(summary))
        run.finish("supported",dict(order_checks="passed",figure=path.relative_to(ROOT).as_posix(),figure_sha256=sha(path)))
    except Exception as exc:
        for attr in ("log","stdout","stderr"):
            msg=getattr(exc,attr,None)
            if msg:
                (run.out/f"{case}_failure_{attr}.log").write_bytes(msg if isinstance(msg,bytes) else msg.encode())
        m.update(status="blocked",verdict="invalid",failure_case=case,error=repr(exc))
        m["artifacts"]={p.name:sha(p) for p in run.out.iterdir() if p.name!="run_manifest.json"}
        dump(run.out/"run_manifest.json",m)
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run-id",required=True)
    main(parser.parse_args().run_id)

