"""Plot paired throughput against each strong control for the two candidate policies."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PRIMARY=Path(__file__).resolve().parents[1]
AXIS=PRIMARY.parent/"innovation2-periodic-quotient-routing"


def load(experiment):
    path=experiment/"raw/independent-audit.json"
    if not path.exists():
        return None
    a=json.loads(path.read_bytes())
    return a if a["complete"] else None


def main():
    trials=[(t,h) for t,n in (("Indexed edges",PRIMARY),("Normalized periodic graph",AXIS))
            if (h:=load(n))]
    if not trials:
        return
    fig,axs=plt.subplots(2,1,figsize=(8,5),layout="constrained",sharex=True)
    controls=(("shared","Shared cold start"),("fixed","Fixed scheduler + parallel parser"))
    colors=("#356482","#007B6B")
    for ax,(arm,title) in zip(axs,controls,strict=True):
        offset=0
        ticks=[]
        labels=[]
        for color, (name,trial) in zip(colors,trials,strict=False):
            blocks=trial["blocks"]
            values=[b["throughput_gain_pct"][arm] for b in blocks.values()]
            x=list(range(offset,offset+len(values)))
            ticks+=x
            labels += [s.upper() for s in blocks]
            ax.bar(x,values,width=.66,color=color)
            y=max(max(values)+6,16)
            ax.text((x[0]+x[-1])/2,y,name,ha="center",color=color,fontsize=10)
            offset=x[-1]+2
        ax.set_xticks(ticks,labels)
        ax.axhline(10,color="#222",linewidth=1,linestyle=(0,(4,3)))
        ax.axhline(0,color="#777",linewidth=.55)
        ax.set_ylim(top=ax.get_ylim()[1]+12)
        ax.grid(axis="y",alpha=.2)
        ax.set_axisbelow(True)
        ax.spines[["right","top"]].set_visible(False)
        ax.set_ylabel("Throughput gain (%)")
        ax.set_title(title,loc="left")
    axs[-1].set_xlabel("Independent cohort")
    fig.savefig(PRIMARY/"reports/cold-throughput.png",dpi=185)


if __name__=="__main__":
    main()
