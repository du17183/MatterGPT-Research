"""Plot measured cold-start intervals, with a separate held-out throughput figure."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WAVE=Path(__file__).resolve().parents[1]
BLUE="#365C83"
TEAL="#147D76"
OCHRE="#B27A22"


def save(fig,target,name):
    for ext in ("pdf","png"):
        fig.savefig(target/f"{name}.{ext}",dpi=200,bbox_inches="tight",pad_inches=.14)
    plt.close(fig)


def main():
    output=Path(sys.argv[1]) if len(sys.argv)>1 else WAVE/"reports"
    qa=json.loads((WAVE/"raw/qdiag-audit.json").read_bytes())
    clock=qa["Q_timeline"]
    labels=("Prior cost-aware","Prior shared","Fixed, async","Fixed, sync","Fixed, inline")
    keys=("cost original","shared original","fixed","fixed-sync","fixed-inline")
    fig,ax=plt.subplots(figsize=(6.56,3.12),layout="constrained")
    for i,(name,label) in enumerate(zip(keys,labels,strict=True)):
        r=clock[name]["clock"]
        start=(0,r["start_to_first_s"],r["last_B3_s"])
        width=(r["start_to_first_s"],r["first_to_last_geometry_s"],r["last_D4_s"]-r["last_B3_s"])
        for j,(x,w,c,legend) in enumerate(zip(start,width,(BLUE,TEAL,OCHRE),
                       ("Start to first pool","First pool to final B3","Final B3 to D4"),strict=True)):
            ax.barh(i,w,left=x,color=c,height=.54,label=legend if i==0 else None)
        ax.plot(r["geometry_broker_ready_s"],i,marker="D",ms=3.6,color="#25242A",
                label="Shared B3 ready" if i==0 else None)
        ax.annotate(f"{r['last_D4_s']:.2f}",(r["last_D4_s"],i),xytext=(4,0),textcoords="offset points",va="center",fontsize=8)
    ax.set_xlim(0,36)
    ax.set_yticks(range(len(labels)),labels)
    ax.invert_yaxis()
    ax.set_xlabel("Time since process launch (s)")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,1.18),ncols=2,frameon=False,fontsize=8)
    ax.grid(axis="x",alpha=.20)
    ax.set_axisbelow(True)
    ax.spines[["right","top"]].set_visible(False)
    save(fig,output,"r3_q_timeline")

    d=json.loads((WAVE/"raw/independent-audit.json").read_bytes())
    if not d["complete"]:
        return
    fig,ax=plt.subplots(figsize=(6.56,3.02),layout="constrained")
    labels=[x.upper() for x in d["blocks"]]
    arms=("fenced","shared","fixed")
    width=.24
    for dx,a,color,name in zip((-width,0,width),arms,(OCHRE,BLUE,TEAL),
        ("First-pool trigger","Shared startup","Parallel validation, fixed"),strict=True):
        values=[block["arms"][a]["cifs_min"] for block in d["blocks"].values()]
        ax.bar([i+dx for i in range(len(labels))],values,width=width*.9,label=name,color=color)
    ax.set_xticks(range(len(labels)),labels)
    ax.set_xlabel("Independent block")
    ax.set_ylabel("Reasonable unique CIFs/min")
    ax.grid(axis="y",alpha=.20)
    ax.set_axisbelow(True)
    ax.spines[["right","top"]].set_visible(False)
    ax.legend(loc="upper center",bbox_to_anchor=(.5,1.16),ncols=3,frameon=False,fontsize=8)
    save(fig,output,"r3_confirm")


if __name__=="__main__":
    main()
