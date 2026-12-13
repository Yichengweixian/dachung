"""U17 comparison gates, evaluated as soon as both rows are available."""
from itertools import product

WEEKS = ("surplus", "lull", "peak")
DESIGNS = ("large", "small", "free")
TOL = 1e-6


def comparisons(rows):
    checks = {}
    for week in WEEKS:
        pairs = [(f"B_{d}", f"A_{d}") for d in DESIGNS]
        pairs += [(f"{r}_free", f"{r}_{d}") for r,d in product("AB",DESIGNS[:2])]
        for left,right in pairs:
            a,b = f"{week}_{left}", f"{week}_{right}"
            if a in rows and b in rows:
                delta = rows[a]["total_cost_CNY"]-rows[b]["total_cost_CNY"]
                if not delta <= TOL:
                    raise ValueError((a,b,delta))
                checks[f"{a} minus {b}"] = delta
    return checks


def pattern(a,b):
    energy_drop = 100*(1-b["E_MWh"]/a["E_MWh"])
    power_drop = 100*(1-b["P_MW"]/a["P_MW"])
    return dict(energy_drop_pct=energy_drop,power_drop_pct=power_drop,
                reproduced=bool(energy_drop>=20 and abs(power_drop)<=energy_drop/2))


def boundary(energy,power,upper):
    hits = []
    for name,value,cap in zip(("E","P"),(energy,power),upper):
        if not -TOL <= value <= cap+TOL:
            raise ValueError("Outside frozen design range")
        if abs(value)<=TOL or abs(value-cap)<=TOL:
            hits.append(name)
    return ",".join(hits) or "none"

