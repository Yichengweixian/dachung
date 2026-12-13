"""Publish tables and figures from the completed matrix without solving."""
import argparse
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from run_week_matrix import RESULTS, csv, load
from src.study_runtime import ROOT, dump, sha
from src.week_matrix import WEEKS, DESIGNS, pattern, comparisons

LABELS = ["Surplus · Jul 6–12", "Low wind & solar · Dec 12–18", "Peak · Jan 12–18"]
COLORS = ["#24669b","#dc731e"]
METRICS = ["E_MWh","P_MW","total_cost_CNY","curtailment_MWh","unserved_MWh",
           "renewable_utilization_pct","unserved_hours","max_unserved_MW"]


def publish(run_id):
    out=RESULTS/run_id
    m=load(out/"run_manifest.json")
    table=csv(out/"summary.csv").set_index("case")
    intervals = load(out/"intervals.json") if (out/"intervals.json").exists() else {}
    checks = intervals or comparisons(table.to_dict("index"))
    if m["verdict"]!="supported" or len(checks)!=21:
        raise ValueError("Requires a completed matrix")
    for name,digest in (m["artifacts"]|m["case_artifacts"]).items():
        if sha(out/name)!=digest:
            raise ValueError(name)
    figdir=ROOT/"figures/optimization"/run_id
    figdir.mkdir(parents=True,exist_ok=True)
    for week in WEEKS:
        pairs=[]
        for design in DESIGNS:
            a,b=[table.loc[f"{week}_{rule}_{design}"] for rule in "AB"]
            diff={k:b[k]-a[k] for k in METRICS}
            pairs.append(dict(design=design,**diff,**intervals.get(f"{week}_{design}",{}),**(pattern(a,b) if design=="free" else {})))
        pd.DataFrame(pairs).to_csv(out/f"{week}_B_minus_A.csv",index=False)
    diffs=[]
    for week in WEEKS:
        for rule in "AB":
            large,small=[table.loc[f"{week}_{rule}_{d}"] for d in DESIGNS[:2]]
            diffs.append(dict(week=week,rule=rule,**{k:large[k]-small[k] for k in METRICS}))
    pd.DataFrame(diffs).to_csv(out/"large_minus_small.csv",index=False)

    def save(fig,name):
        fig.savefig(figdir/name,dpi=170,bbox_inches="tight")
        plt.close(fig)

    for name,fields in (("sizing.png",[("E_MWh","Capacity (MWh)",1),("P_MW","Power (MW)",1)]),
                        ("outcomes.png",[("total_cost_CNY","Cost (million CNY)",1e6),
                                         ("curtailment_MWh","Curtailment (MWh)",1),
                                         ("unserved_MWh","Unserved (MWh)",1)])):
        fig,axes=plt.subplots(len(fields),3,figsize=(13,3.1*len(fields)),layout="constrained")
        for j,week in enumerate(WEEKS):
            for i,(key,label,scale) in enumerate(fields):
                ax=axes[i,j]
                if i==0:
                    ax.set_title(LABELS[j],pad=12)
                for k,rule in enumerate("AB"):
                    values=[table.loc[f"{week}_{rule}_{d}",key]/scale for d in DESIGNS]
                    bars=ax.bar(np.arange(3)+(k-.5)*.4,values,width=.38,color=COLORS[k])
                    ax.bar_label(bars,labels=[f"{x:.2f}" if x else "0" for x in values],fontsize=7,padding=3)
                ax.set_xticks(range(3),["Large","Small","Free"])
                ax.set_ylabel(label)
                ax.set_ylim(0,max(.1,ax.get_ylim()[1]*1.2))
                ax.spines[["right","top"]].set_visible(False)
        fig.legend([plt.Rectangle((0,0),1,1,color=c) for c in COLORS],
                   ["A · daily reset","B · weekly reset"],loc="outside upper center",ncol=2)
        save(fig,name)
    fig,axes=plt.subplots(3,1,figsize=(12,8),layout="constrained")
    for week,label,ax in zip(WEEKS,LABELS,axes):
        for rule,color in zip("AB",COLORS):
            q=csv(out/f"{week}_{rule}_free"/"hourly.csv")
            ax.plot(np.r_[50,100*q.soc],color=color,label=rule,lw=1.6,ls="-" if rule=="A" else "--")
        ax.set(xticks=range(0,169,24),ylabel="SOC (%)",title=label,xlim=(0,168),ylim=(0,100))
        ax.grid(axis="x")
        ax.legend(ncol=2)
    axes[-1].set_xlabel("Elapsed hours from 00:00 UTC")
    fig.suptitle("Free sizing  |  A daily reset vs B weekly reset")
    save(fig,"free_soc.png")
    m["figures"]={p.relative_to(ROOT).as_posix():sha(p) for p in figdir.glob("*.png")}
    m["artifacts"].update({p.name:sha(p) for p in out.glob("*.csv")})
    m["report_commit"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    dump(out/"run_manifest.json",m)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run-id",required=True)
    publish(parser.parse_args().run_id)

