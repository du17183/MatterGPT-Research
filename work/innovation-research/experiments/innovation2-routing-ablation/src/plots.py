"""Plot observed factor attribution and paired independent gains."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXP=Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((EXP/"raw"/f"{name}-audit.json").read_bytes())


def main():
    a,d=load("ablation"),load("independent")
    if not a["complete"] or not d["complete"]:
        return
    blue,green,ochre="#356482","#027D70","#B47729"
    fig,axes=plt.subplots(1,2,figsize=(9.6,4.1),layout="constrained",
                          gridspec_kw={"width_ratios":(1,1.5)})
    ax=axes[0]
    names=("Prefix stratification","Select 3 from 6","Periodic-graph dedup")
    values=[a["decomposition"]["cifs_min"][x] for x in "SRG"]
    ax.barh(range(3),values,color=(blue,green,ochre),height=.56)
    ax.set_yticks(range(3),names)
    ax.invert_yaxis()
    ax.axvline(0,color="#333333",lw=.65)
    ax.set_xlabel("Reasonable unique CIFs/min")
    ax.set_title("Ablation contribution",loc="left",fontsize=11)
    ax.margins(x=.30)
    for row,x in enumerate(values):
        ax.annotate(f"{x:+.2f}",(x,row),xytext=(5 if x>=0 else -5,0),
                    textcoords="offset points",fontsize=9,ha="left" if x>=0 else "right",va="center")
    ax=axes[1]
    labels=[x.upper() for x in d["blocks"]]
    for dx, arm, color, label in zip((-.23,0,.23),("s1n3","s1n6g1","latency"),(blue,green,ochre),
              ("Prefix only","Original method","B3 cost ranking"),strict=True):
        heights=[row["throughput_gain_pct"][arm] for row in d["blocks"].values()]
        ax.bar([i+dx for i in range(len(labels))],heights,width=.21,color=color,label=label)
    ax.axhline(10,color="#292929",linestyle=(0,(4,3)),linewidth=1.0)
    ax.axhline(0,color="#555555",linewidth=.65)
    ax.set_xticks(range(len(labels)),labels)
    ax.set_xlabel("Independent cohort")
    ax.set_ylabel("Throughput gain (%)")
    ax.set_title("Against fixed shared baseline",loc="left",fontsize=11)
    ax.legend(loc="upper right",frameon=False,fontsize=8)
    for ax,axis in zip(axes,("x","y"),strict=True):
        ax.grid(axis=axis,alpha=.2)
        ax.set_axisbelow(True)
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(EXP/"reports/paired-effects.png",dpi=190,bbox_inches="tight",pad_inches=.14)


if __name__=="__main__":
    main()
