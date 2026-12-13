"""Bound arithmetic for U17R06. Costs use the entire weekly objective."""
import math


def qualify(info,limit):
    upper,lower=info["upper_CNY"],info["lower_CNY"]
    if info["status"]!="Optimal" or not info["optimal"] or not info["feasible"]:
        raise ValueError("Missing accepted native status")
    if not (math.isfinite(upper) and upper>0 and math.isfinite(lower)):
        raise ValueError("Invalid weekly bounds")
    gap=(upper-lower)/abs(upper)
    if not (0<=gap<=limit and 0<=info["native_relative_gap"]<=limit):
        raise ValueError(info)
    return dict(upper_CNY=upper,lower_CNY=lower,relative_gap=gap,
                native_relative_gap=info["native_relative_gap"],elapsed_seconds=info["elapsed_seconds"],
                quality="zero_gap" if upper==lower else "within_gap")


def savings(a,b):
    low=a["lower_CNY"]-b["upper_CNY"]
    high=a["upper_CNY"]-b["lower_CNY"]
    if high < -1e-6:
        raise ValueError("Nested feasible sets contradict cost intervals")
    return dict(savings_min_CNY=low,savings_max_CNY=high,
                comparison="clear" if low>1e-6 else "overlap_or_tie")

