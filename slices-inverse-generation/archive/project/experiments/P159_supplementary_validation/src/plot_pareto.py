"""Draw compression versus held-out quality, H20 latency and cold throughput."""
from collections import defaultdict
from pathlib import Path
import csv
import sys

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter, MaxNLocator
import numpy as np

SKILL = Path("@LOCAL_PATH@/.codex/skills/nature-figure/scripts")
sys.path.insert(0, str(SKILL))
from audit_panel_alignment import require_matplotlib_panel_alignment

ROOT = Path(__file__).resolve().parents[1]
S2 = ROOT / "S2_compression_matched_bpe"
S4 = ROOT / "S4_h20_inference"
S7 = ROOT / "S7_final_decision"
OUT = S2 / "figures"
ARMS = ("E1C", "BWC", "E2")
LABELS = ("Ordinary BPE", "Nearest BPE", "Periodic events")
COLORS = ("#525C6D", "#A65A24", "#166E69")
MARKERS = ("o", "s", "D")

def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def ci_groups(values, groups):
    rng = np.random.default_rng(15920261203)
    sample = np.concatenate([rng.choice(ii, (20000,len(ii)), replace=True) for ii in groups], axis=1)
    return np.quantile(values[sample].mean(axis=1), [.025,.975])

def quality():
    by_arm = defaultdict(list)
    for r in rows(S7/"Per_Target_Quality.csv"):
        if r.get("scope") == "screen159501" and r["selection"] == "RAW" and r["arm"] in ARMS:
            by_arm[r["arm"]].append(r)
    if not by_arm:
        return
    import json
    targets = {r["target_id"]: r for r in json.loads((ROOT/"manifests/fresh_screen.json").read_text())}
    for a, r in by_arm.items():
        if r:
            r.sort(key=lambda x: x["target"])
            labels = [(targets[x["target"]]["size_stratum"],targets[x["target"]]["property_stratum"]) for x in r]
            strata = [np.flatnonzero([label==y for label in labels]) for y in sorted(set(labels))]
            arr=np.array([float(x["valid"]) for x in r])
            lo,hi=ci_groups(arr,strata)
            yield a, (arr.mean(),lo,hi,len(arr))

def latency():
    path=S4/"S4_Support_Cache_Sensitivity.csv"
    if not path.is_file():
        return
    rs=rows(path)
    for a in ARMS:
        v=defaultdict(list)
        for r in rs:
            if r["arm"]==a and r["support_state"]=="hot_exact_support":
                v[r["trial"]].append(float(r["wall_s"]))
        if len(v)==5 and all(len(x)==8 for x in v.values()):
            med=np.asarray([np.median(u) for u in v.values()])
            yield a, (np.median(med),med.min(),med.max(),5)

def throughput():
    rs=rows(ROOT/"P159S_End_to_End_Timing.csv")
    rng=np.random.default_rng(15920261203)
    for a in ARMS:
        r=[x for x in rs if x.get("arm")==a and x["mode"]=="cold_independent_batch"]
        if len(r)!=5:
            continue
        v=np.array([float(x["qualified"]) for x in r])
        t=np.array([float(x["wall"]) for x in r])
        ix=rng.integers(0,len(r),(20000,len(r)))
        q=np.quantile(60*v[ix].sum(1)/t[ix].sum(1),[.025,.975])
        yield a, (60*v.sum()/t.sum(),q[0],q[1],len(r))

def main():
    mpl.rcParams.update({
        "font.family":"sans-serif","font.sans-serif":["Arial","Helvetica","DejaVu Sans"],"font.size":7,
        "pdf.fonttype":42,"svg.fonttype":"none","axes.spines.right":False,"axes.spines.top":False,
        "axes.linewidth":.75,"xtick.major.size":3,"ytick.major.size":3,"xtick.major.width":.7,"ytick.major.width":.7,
        "legend.frameon":False,"axes.unicode_minus":False,
    })
    metadata={r["arm"]:r for r in rows(S2/"P159S2_Compression_Quality_Pareto.csv")}
    charts=(dict(quality()),dict(latency()),dict(throughput()))
    fig,axes=plt.subplots(1,3,figsize=(7.20472,2.83465),gridspec_kw={"wspace":.45})
    fig.subplots_adjust(left=.090,right=.98,top=.89,bottom=.31)
    plot_data=[]
    for i,(ax,series,title,ylabel) in enumerate(zip(axes,charts,("Independent quality","H20 decode, hot support","Cold end-to-end"),
                ("Reasonable CIFs / requests","P50 per batch-8 group (s)","Qualified unique CIFs / min"),strict=True)):
        ax.set_title(title,loc="left",fontweight="bold",fontsize=8.3,pad=6)
        ax.text(-.20,1.045,"abc"[i],transform=ax.transAxes,fontsize=9,fontweight="bold",va="bottom",ha="left")
        ax.set_ylabel(ylabel)
        ax.set_xlabel("Encoded units / raw tokens")
        ax.spines["left"].set_color("#343B43")
        ax.spines["bottom"].set_color("#343B43")
        ax.grid(axis="y",color="#E9EBEF",linewidth=.5,zorder=0)
        ax.yaxis.set_major_locator(MaxNLocator(4))
        xs=[float(metadata[a]["compression"]) for a in ARMS]
        ax.set_xlim(min(xs)-.028,max(xs)+.038)
        ax.xaxis.set_major_locator(MaxNLocator(4))
        if i==0:
            ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
        if not series:
            ax.text(.50,.50,"No complete paired data",ha="center",va="center",transform=ax.transAxes,color="#525C6D")
            ax.set_yticks([])
            continue
        for a,c,m in zip(ARMS,COLORS,MARKERS,strict=True):
            if a not in series:
                continue
            p,lo,hi,nn=series[a]
            x=float(metadata[a]["compression"])
            assert lo<=p<=hi or i==2
            ax.errorbar(x,p,yerr=[[max(0,p-lo)],[max(0,hi-p)]],
                        color=c,marker=m,markersize=5,linewidth=1.1,capsize=2.4,linestyle="none",zorder=3)
            plot_data.append(dict(panel=i+1,arm=a,compression=x,center=p,lower=lo,upper=hi,observations=nn))
    handles=[Line2D([0],[0],color=c,marker=m,linestyle="none",markersize=5,label=s)
             for c,m,s in zip(COLORS,MARKERS,LABELS,strict=True)]
    fig.legend(handles=handles,loc="lower center",ncol=3,bbox_to_anchor=(.5,.034),columnspacing=2.5)
    name=OUT/"P159S2_Compression_Tradeoffs"
    fig.canvas.draw()
    require_matplotlib_panel_alignment(fig,json_out=name.with_suffix(".alignment.json"),
        require_panel_labels=True,strict=True,tolerance_pt=1.5,gutter_tolerance_pt=1.5)
    fig.savefig(name.with_suffix(".pdf"))
    fig.savefig(name.with_suffix(".svg"))
    fig.savefig(name.with_suffix(".png"),dpi=600)
    fig.savefig(name.with_suffix(".tiff"),dpi=600)
    with (OUT/"Figure_Source.csv").open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=("panel","arm","compression","center","lower","upper","observations"))
        w.writeheader()
        w.writerows(plot_data)

if __name__=="__main__":
    main()
