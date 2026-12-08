"""Reproduce the preregistered U15 comparison using a fresh run ID."""
import argparse
from dataclasses import asdict
import re
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.data_loader import load_input_data
from src.optimization_validation import audit_dispatch
from src.study_runtime import ROOT, StudyRun, configuration, dump, sha

DAYS = tuple(range(24, 169, 24))


def audit_costs(q, row, s, e, objective):
    capex = 1000 * (s["energy_capacity_MWh"] * e.storage_energy_capex_CNY_per_kWh
                    + s["power_capacity_MW"] * e.storage_power_capex_CNY_per_kW)
    fraction = len(q) / e.hours_per_year
    crf = e.discount_rate / (1 - (1 + e.discount_rate) ** -e.storage_lifetime_years)
    parts = dict(thermal_cost_CNY=q.thermal.sum() * e.thermal_cost_CNY_per_MWh,
                 curtailment_cost_CNY=(q.wind_curt + q.solar_curt).sum() * e.curtailment_penalty_CNY_per_MWh,
                 load_shedding_cost_CNY=q.unserved.sum() * e.load_shedding_penalty_CNY_per_MWh,
                 storage_variable_om_CNY=q.discharge.sum() * e.storage_variable_om_CNY_per_MWh_discharged)
    residuals = {"objective": abs(sum(parts.values()) - objective)}
    parts.update(storage_investment_allocated_CNY=capex * fraction * crf,
                 storage_fixed_om_CNY=capex * fraction * e.storage_fixed_om_fraction_per_year)
    parts["total_cost_CNY"] = sum(parts.values())
    residuals.update({k: abs(v - row[k]) for k, v in parts.items()})
    if not all(v < 1e-6 for v in residuals.values()):
        raise ValueError(residuals)
    return parts, residuals


def main(run_id):
    run = StudyRun("U15-week-storage", "optimization", run_id)
    _, s, t, e = configuration()
    s.update(energy_capacity_MWh=70, power_capacity_MW=25)
    data = load_input_data(ROOT / "data/processed/U10-master-v01/input_168h.csv", num_steps=168)
    run.manifest.update(code_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                        economics=asdict(e), formal_solves=0)
    rows, ends, audits, curves = {}, [], {}, {}
    try:
        for group, intermediate in (("A", DAYS[:-1]), ("B", ())):
            run.manifest["formal_solves"] += 1
            q, row = run.case(group, data, s, t, e, reset_hours=intermediate)
            info = run.manifest["cases"][group]
            log = (run.out / f"{group}_cbc.log").read_text(encoding="utf-8")
            info.update(reset_hours=list(intermediate) + [168],
                        cbc_version=re.search(r"Version:\s*([\d.]+)", log).group(1))
            # Shared constraints including weekly closure are exactly the B feasible set.
            a = audit_dispatch(q, data, s, t)
            a["B_feasible"] = a["passed"]
            reset = q.energy_MWh.iloc[np.array(info["reset_hours"]) - 1]
            a["reset_max_MWh"] = float(abs(reset - 35).max())
            a["midnight_ramps_MW"] = q.thermal.diff().iloc[list(DAYS[:-1])].tolist()
            if not a["passed"] or a["reset_max_MWh"] >= 1e-6:
                raise ValueError(a)
            parts, a["cost_residuals_CNY"] = audit_costs(q, row, s, e, info["precision"]["native_objective"])
            rows[group] = dict(**parts, **{k: row[k] for k in
                               ("curtailment_MWh", "unserved_MWh", "charge_MWh", "discharge_MWh")})
            audits[group] = a
            curves[group] = np.r_[s["soc_initial"], q.soc]
            for h in DAYS:
                ends.append(dict(group=group, end_hour=h, energy_MWh=q.energy_MWh.iloc[h-1], soc=q.soc.iloc[h-1]))
        table = pd.DataFrame(rows)
        table["B_minus_A"] = table.B - table.A
        if table.at["total_cost_CNY", "B_minus_A"] > 1e-6:
            raise ValueError("Optimal objective ordering failed")
        table.rename_axis("metric_unit").to_csv(run.out / "summary.csv")
        pd.DataFrame(ends).to_csv(run.out / "daily_ends.csv", index=False)
        dump(run.out / "audit.json", audits)
        fig, ax = plt.subplots(figsize=(10, 4))
        for group, curve in curves.items():
            ax.plot(curve, label={"A":"A daily reset", "B":"B weekly reset"}[group],
                    linestyle="--" if group == "B" else "-")
        ax.set(xticks=[0, *DAYS], xlabel="Elapsed hours", ylabel="State of charge (fraction)")
        ax.grid(axis="x")
        ax.legend()
        run.fig.mkdir(parents=True, exist_ok=False)
        path = run.fig / "soc.png"
        fig.savefig(path, bbox_inches="tight", dpi=160)
        plt.close(fig)
        run.finish("supported", {"figure":path.relative_to(ROOT).as_posix(), "figure_sha256":sha(path)})
    except Exception as exc:
        if hasattr(exc, "log"):
            (run.out / "failure_cbc.log").write_text(exc.log, encoding="utf-8")
        run.manifest.update(status="blocked", verdict="invalid", error=repr(exc))
        dump(run.out / "run_manifest.json", run.manifest)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    main(parser.parse_args().run_id)

