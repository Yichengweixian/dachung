"""Run the U16 fixed replication gates before either continuous sizing solve."""
import argparse
from dataclasses import asdict
import re
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from run_week_storage import DAYS, audit_costs
from src.data_loader import load_input_data
from src.economic_model import evaluate_system_costs
from src.joint_capacity_optimization import solve_joint_capacity_dispatch
from src.optimization_validation import audit_dispatch, summarize_dispatch
from src.study_runtime import ROOT, StudyRun, configuration, dump, sha

TOL = 1e-6


def readback(q, data, storage, thermal, econ, info, resets, case):
    audit = audit_dispatch(q, data, storage, thermal)
    target = storage["soc_initial"] * storage["energy_capacity_MWh"]
    audit["reset_error_MWh"] = float(abs(q.energy_MWh.iloc[np.array(resets)-1] - target).max())
    audit["midnight_ramps_MW"] = q.thermal.diff().iloc[list(DAYS[:-1])].tolist()
    if not audit["passed"] or audit["reset_error_MWh"] >= TOL:
        raise ValueError(audit)
    totals = summarize_dispatch(q, asdict(econ)).iloc[0].to_dict()
    E, P = storage["energy_capacity_MWh"], storage["power_capacity_MW"]
    basis = dict(**totals, scenario=case, energy_capacity_MWh=E, power_capacity_MW=P,
                 num_steps=len(q), time_step_hours=1., initial_inventory_supply_MWh=0.,
                 storage_discharge_MWh=totals["discharge_MWh"], load_shedding_MWh=totals["unserved_MWh"])
    costs = evaluate_system_costs(pd.DataFrame([basis]), econ).iloc[0]
    objective = info["precision"]["native_objective"]
    parts, audit["cost_residuals_CNY"] = audit_costs(
        q, costs, storage, econ, objective-costs.storage_fixed_om_CNY-costs.storage_investment_allocated_CNY)
    audit["objective_error_CNY"] = abs(parts["total_cost_CNY"]-objective)
    if audit["objective_error_CNY"] >= TOL:
        raise ValueError(audit)
    return dict(case=case, E_MWh=E, P_MW=P, **parts, curtailment_MWh=totals["curtailment_MWh"],
                unserved_MWh=totals["unserved_MWh"], unserved_hours=int((q.unserved>TOL).sum()),
                max_unserved_MW=float(q.unserved.max())), audit


def main(run_id):
    run = StudyRun("U16-week-joint", "optimization", run_id)
    freeze = run.manifest["freeze"]
    _, s, t, e = configuration()
    data = load_input_data(ROOT/"data/processed/U10-master-v01/input_168h.csv", num_steps=168)
    ref = pd.read_csv(ROOT/"results/optimization/U15-v02/summary.csv", index_col=0)
    rows, audits, curves = {}, {}, {}
    run.manifest.update(code_commit=subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT,text=True).strip(),
                        storage=s, thermal=t, economics=asdict(e), formal_solves=0, timestep_hours=1)
    try:
        for case in ("A_fixed", "B_fixed", "A_free", "B_free"):
            group, design = case.split("_")
            resets = DAYS if group == "A" else (168,)
            E, P = freeze["fixed"]
            el, eu = (E,E) if design=="fixed" else freeze["E_range"]
            pl, pu = (P,P) if design=="fixed" else freeze["P_range"]
            run.manifest["formal_solves"] += 1
            dump(run.out/"run_manifest.json", run.manifest)
            q, info = solve_joint_capacity_dispatch(data,s,t,asdict(e),energy_capacity_lower_MWh=el,
                energy_capacity_upper_MWh=eu,power_capacity_lower_MW=pl,power_capacity_upper_MW=pu,
                reset_steps=resets[:-1])
            log = info.pop("cbc_log")
            (run.out/f"{case}_cbc.log").write_text(log,encoding="utf-8")
            info.update(reset_steps=resets,cbc_version=re.search(r"Version:\s*([\d.]+)",log).group(1))
            run.manifest["cases"][case] = info
            path = run.out/f"{case}_hourly.csv"
            q.to_csv(path,index=False,float_format="%.17g")
            saved = pd.read_csv(path,float_precision="round_trip")
            E,P = info["energy_capacity_MWh"],info["power_capacity_MW"]
            if not (el-TOL<=E<=eu+TOL and pl-TOL<=P<=pu+TOL):
                raise ValueError("Selected design outside case bounds")
            selected = dict(s,energy_capacity_MWh=E,power_capacity_MW=P)
            row,audit = readback(saved,data,selected,t,e,info,resets,case)
            rows[case], audits[case] = row,audit
            curves[case] = np.r_[s["soc_initial"] if E else np.nan,saved.soc]
            row["search_boundary"] = ",".join(label for label,x,b in (
                ("E_lower",E,0),("E_upper",E,freeze["E_range"][1]),
                ("P_lower",P,0),("P_upper",P,freeze["P_range"][1])) if abs(x-b)<=TOL) or "none"
            cost = row["total_cost_CNY"]
            if design=="fixed":
                audit["U15_cost_difference_CNY"] = cost-ref.at["total_cost_CNY",group]
                if abs(audit["U15_cost_difference_CNY"]) >= TOL:
                    raise ValueError("U15 replication failed")
            elif cost > rows[group+"_fixed"]["total_cost_CNY"]+TOL or (
                    group=="B" and cost>rows["A_free"]["total_cost_CNY"]+TOL):
                raise ValueError("Feasible set cost ordering failed")
            dump(run.out/"audit.json",audits)
        pd.DataFrame(rows.values()).to_csv(run.out/"summary.csv",index=False)
        fig,axes = plt.subplots(2,1,sharex=True,figsize=(11,6))
        for ax,design in zip(axes,("fixed","free")):
            for group,style in (("A","-"),("B","--")):
                case = group+"_"+design
                ax.plot(curves[case],style,label=case)
            ax.set(ylabel="SOC (fraction)",xticks=[0,*DAYS])
            ax.grid(axis="x")
            ax.legend(loc="upper right")
        axes[-1].set_xlabel("Elapsed hours (UTC day boundaries)")
        run.fig.mkdir(parents=True,exist_ok=False)
        path = run.fig/"soc.png"
        fig.savefig(path,dpi=160,bbox_inches="tight")
        plt.close(fig)
        run.finish("supported",{"figure":path.relative_to(ROOT).as_posix(),"figure_sha256":sha(path)})
    except Exception as exc:
        if getattr(exc,"log",None):
            (run.out/f"{case}_failure.log").write_text(exc.log,encoding="utf-8")
        run.manifest.update(status="blocked",verdict="invalid",error=repr(exc),failure_case=case)
        dump(run.out/"run_manifest.json",run.manifest)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id",required=True)
    main(parser.parse_args().run_id)

