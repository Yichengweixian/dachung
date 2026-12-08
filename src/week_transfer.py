"""Input-only weekly selection and analytical sizing bounds for U17."""
from itertools import groupby
from math import ceil
import hashlib

import numpy as np
import pandas as pd

from .economic_model import capital_recovery_factor
from .study_runtime import ROOT, configuration

ANNUAL = "results/annual/U11R02-v01/input_8760h.csv"
BASE = "results/optimization/U16-v01/summary.csv"
UNIT = "U17-week-transfer"
METRICS = {"surplus":"surplus_MWh", "lull":"low_run_hours", "peak":"peak_net_MW"}


def csv_bytes(frame):
    return frame.to_csv(index=False, lineterminator="\n").encode("utf-8")


def select_windows(data):
    if len(data) != 8760 or not np.array_equal(data.hour, np.arange(8760)):
        raise ValueError("Expected ordered 2023 UTC archive")
    # Integer centi-MW avoid binary rounding in score ties; source has two decimals.
    mw = data[["wind","solar","load"]].to_numpy() * 100
    if not np.allclose(mw, mw.round(), atol=1e-8, rtol=0):
        raise ValueError("Unexpected archive precision")
    records = []
    for start in range(168, 8760-167, 24):
        wind, solar, load = mw[start:start+168].round().astype(int).T
        net = load-wind-solar
        low = (wind<1000) & (solar<1500)
        length = max((sum(1 for _ in g) for flag,g in groupby(low) if flag), default=0)
        records.append(dict(start_hour=start, surplus_MWh=np.maximum(-net,0).sum()/100,
                            low_run_hours=length, peak_net_MW=net.max()/100))
    candidates = pd.DataFrame(records)
    starts = {}
    for label, metric in METRICS.items():
        eligible = candidates.copy()
        for prev in starts.values():
            eligible = eligible[(eligible.start_hour-prev).abs()>=168]
        starts[label] = int(eligible.sort_values([metric,"start_hour"], ascending=[False,True]).iloc[0].start_hour)
    return candidates, starts


def inputs():
    data = pd.read_csv(ROOT/ANNUAL)
    candidates, starts = select_windows(data)
    _, _, t, e = configuration()
    per_E = 1000*e.storage_energy_capex_CNY_per_kWh*168/e.hours_per_year*(
        capital_recovery_factor(e.discount_rate,e.storage_lifetime_years)+e.storage_fixed_om_fraction_per_year)
    windows, frames = {}, {}
    for name,start in starts.items():
        q = data.iloc[start:start+168].copy()
        q.hour -= start
        frames[name] = q
        thermal = min(q.load.min(), t["thermal_max_MW"])
        if thermal < t["thermal_min_MW"]:
            raise ValueError("Constant thermal certificate infeasible")
        net = q.load-q.wind-q.solar-thermal
        cost = (168*thermal*e.thermal_cost_CNY_per_MWh + net.clip(lower=0).sum()*e.load_shedding_penalty_CNY_per_MWh
                + (-net).clip(lower=0).sum()*e.curtailment_penalty_CNY_per_MWh)
        time = pd.Timestamp("2023-01-01",tz="UTC")+pd.Timedelta(hours=start)
        windows[name] = dict(start_hour=start,start_UTC=time.isoformat(),
            end_exclusive_UTC=(time+pd.Timedelta(hours=168)).isoformat(),
            input_sha256=hashlib.sha256(csv_bytes(q)).hexdigest(),
            score=float(candidates.loc[candidates.start_hour==start,METRICS[name]].iloc[0]),
            certificate_CNY=float(cost), E_certificate_MWh=ceil(cost/per_E),
            P_certificate_MW=ceil(max(q.load.max(),(q.wind+q.solar+t["thermal_max_MW"]).max())))
    bounds = [max(9945,*[w["E_certificate_MWh"] for w in windows.values()]),
              max(215,*[w["P_certificate_MW"] for w in windows.values()])]
    return candidates, windows, frames, bounds

