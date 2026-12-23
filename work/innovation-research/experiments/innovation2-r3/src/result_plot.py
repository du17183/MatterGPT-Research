"""Render the independent throughput comparisons and the locked acceptance line."""
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WAVE=Path(__file__).resolve().parents[1]


def main():
    phases=(("confirm","Original"),("refined","Readiness-aware"),("cost","Cost-aware"))
    summaries=[]
    for phase,label in phases:
        path=WAVE/"raw"/f"{phase}-audit.json"
        if path.exists():
            result=json.loads(path.read_bytes())
            if result["complete"]:
                summaries.append((label,result["blocks"]))
    fig,axes=plt.subplots(2,1,figsize=(8.3,4.9),sharex=True,layout="constrained")
    colors=("#375A7F","#007C77","#995A20")
    for ax,baseline,title in zip(axes,("shared","fenced"),
                                  ("vs. shared cold start","vs. first-pool trigger"),strict=True):
        positions=[]
        labels=[]
        for i,(label,blocks) in enumerate(summaries):
            start=len(positions)+i
            x=list(range(start,start+len(blocks)))
            values=[v["changes_pct"][baseline] for v in blocks.values()]
            ax.bar(x,values,.67,color=colors[i])
            positions+=x
            labels+=list(block.upper() for block in blocks)
            y=max(max(v for v in values if v is not None)+4,8)
            ax.text(mean(x),y,label,color=colors[i],fontsize=9,ha="center")
        ax.axhline(10,color="#222222",linestyle=(0,(4,3)),linewidth=1)
        ax.set_ylabel("Throughput gain (%)")
        ax.set_title(title,loc="left",fontsize=10)
        ax.set_ylim(top=ax.get_ylim()[1]+8)
        ax.grid(axis="y",alpha=.19)
        ax.set_axisbelow(True)
        ax.spines[["top","right"]].set_visible(False)
        ax.set_xticks(positions,labels)
    axes[1].set_xlabel("Independent block")
    fig.savefig(WAVE/"reports/cold-delivery-throughput.png",dpi=190)


if __name__=="__main__":
    main()
