"""Render the original thesis diagrams and the frozen-effect figures."""
import argparse
import csv
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import MultipleLocator

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"evidence/data"
DEST = ROOT/"manuscript/figures"
BLUE = "#145184"
TEAL = "#216c64"
DARK = "#202934"
GREY = "#596677"
PALE = "#edf3f9"

mpl.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans", "Arial"], "font.size": 10.0,
    "pdf.fonttype": 42, "svg.fonttype": "none",
    "axes.spines.right": False, "axes.spines.top": False, "axes.linewidth": 0.8,
    "axes.labelcolor": DARK, "text.color": DARK, "xtick.color": DARK, "ytick.color": DARK,
    "savefig.dpi": 300, "legend.frameon": False,
})


def read(file):
    with (DATA / file).open(newline="") as stream:
        return list(csv.DictReader(stream))


def export(fig, name):
    fig.savefig(DEST / f"{name}.pdf", facecolor="white")
    fig.savefig(DEST / f"{name}.svg", facecolor="white")
    fig.savefig(DEST / f"{name}.png", dpi=300, facecolor="white")
    plt.close(fig)


def diagram(name, bottom, feedback=False, chinese_font=None):
    items = [r for r in read("method_diagrams.csv") if r["figure"] == name]
    fig, ax = plt.subplots(figsize=(6.0, 2.22))
    fig.subplots_adjust(left=0.0,right=1.0,bottom=0.0,top=1.0)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    xs = (.025, .273, .521, .769)
    for i, (x, row) in enumerate(zip(xs, items, strict=True)):
        highlight = row["role"]=="constraint"
        lw = 1.25 if highlight else .85
        ax.add_patch(FancyBboxPatch((x, .43), .207, .35, boxstyle="round,pad=0.008,rounding_size=0.025",
                                   linewidth=lw, edgecolor=BLUE if highlight else GREY,
                                   facecolor=PALE if highlight else "white"))
        primary = row["zh_primary"] if chinese_font and row["zh_primary"] else row["primary"]
        ax.text(x+.1035, .66, primary, fontsize=8.05, weight="bold",
                fontproperties=chinese_font, ha="center", va="center", color=BLUE if highlight else DARK)
        words = row["secondary"].split(" ")
        best = min(range(1,len(words)), key=lambda k:abs(len(" ".join(words[:k]))-len(" ".join(words[k:]))))
        ax.text(x+.1035, .532, " ".join(words[:best])+"\n"+" ".join(words[best:]), fontsize=7.4, color=GREY,
                ha="center", va="center", linespacing=1.25)
        if i+1 < len(xs):
            ax.annotate("", xy=(xs[i+1]-.012,.604), xytext=(x+.218,.604),
                        arrowprops=dict(arrowstyle="-|>", color=GREY, lw=.85, shrinkA=0, shrinkB=0))
    middle = .5
    if feedback:
        x_left = xs[1]+.1035
        x_right = xs[3]+.1035
        ax.plot([x_right,x_right,x_left],[.425,.298,.298],lw=.85,color=BLUE)
        ax.annotate("",xy=(x_left,.422),xytext=(x_left,.296),
                    arrowprops=dict(arrowstyle="-|>",color=BLUE,lw=.85,shrinkB=0))
        middle = (x_left+x_right)/2
    ax.text(middle,.18,bottom,ha="center",va="center",fontsize=8.6,color=GREY,fontproperties=chinese_font)
    export(fig,name)


def interval_plot(name, labels, values, label, limit, step, scale=100):
    fig, ax = plt.subplots(figsize=(6, 2.6))
    fig.subplots_adjust(left=.34,right=.955,bottom=.25,top=.92)
    y = list(range(len(labels)))[::-1]
    ax.axvline(0,color=GREY,lw=.9,linestyle="--")
    points = [float(v[0])*scale for v in values]
    lo = [p-float(r[1])*scale for p,r in zip(points,values,strict=True)]
    hi = [float(r[2])*scale-p for p,r in zip(points,values,strict=True)]
    ax.errorbar(points,y,xerr=(lo,hi),fmt="o",color=BLUE,ms=5.5,lw=1.65,capsize=3,zorder=3)
    ax.set_yticks(y,labels)
    ax.tick_params(axis="y",length=0,pad=7)
    ax.set_ylim(-.52,len(labels)-.48)
    ax.set_xlim(*limit)
    ax.xaxis.set_major_locator(MultipleLocator(step))
    ax.set_xlabel(label,labelpad=8)
    ax.grid(axis="x",color="#e8edf2",zorder=0)
    export(fig,name)


def replay():
    data = read("system_replay.csv")
    scripts = {"A0":(GREY,"o","--","C0 + D01"),
               "A1":(TEAL,"s","--","C2 + D01"),
               "A2":(DARK,"^","-","C0 + B3"),
               "A3":(BLUE,"D","-","C2 + B3")}
    fig,ax=plt.subplots(figsize=(6.0,3.25))
    fig.subplots_adjust(left=.14,right=.96,bottom=.18,top=.76)
    for a,(color,marker,style,label) in scripts.items():
        arms = sorted((r for r in data if r["arm"]==a),key=lambda r:float(r["budget_s"]))
        ax.plot([float(r["budget_s"]) for r in arms],[int(r["reasonable_unique"]) for r in arms],
                color=color,marker=marker,linestyle=style,lw=1.55,ms=5,label=label,zorder=3)
    ax.set_xticks([76,114,152])
    ax.set(xlim=(70,158),ylim=(0,205),xlabel="Replay budget (s)",ylabel="Reasonable unique CIFs")
    ax.xaxis.labelpad=7
    ax.yaxis.labelpad=8
    ax.yaxis.set_major_locator(MultipleLocator(40))
    ax.grid(axis="y",color="#e8edf2")
    ax.legend(loc="lower left",bbox_to_anchor=(0,1.06),ncol=2,fontsize=8.65, borderaxespad=0)
    export(fig,"system_replay")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only-system", action="store_true")
    parser.add_argument("--cjk-font", type=Path)
    args = parser.parse_args()
    if args.cjk_font and not args.cjk_font.is_file():
        parser.error("CJK font file is missing")
    cjk = FontProperties(fname=str(args.cjk_font)) if args.cjk_font else None
    annotation = ("同一请求标识串联重建、评价与候选选择" if cjk
                  else "A request ID connects reconstruction, evidence and selection")
    diagram("system_flow", annotation, chinese_font=cjk)
    if args.only_system:
        return
    diagram("c2_flow","Updated topology state and remaining token budget",feedback=True)
    diagram("b3_flow","The physical ledger charges every scalar objective point")
    ext=read("c2_external.csv")
    interval_plot("c2_effect",("All targets (128)","Seen compositions (64)","Unseen compositions (64)"),
       [(r["delta"],r["lo"],r["hi"]) for r in ext],"C2 − C0, reasonable CIF yield (pp)",(-1,34),10)
    b3=[r for r in read("b3_comparison.csv") if r["method"]=="original"]
    interval_plot("b3_effect",("Native stopping","Strict physical budget"),
       [(r["relative"],r["lo"],r["hi"]) for r in b3],"Paired reduction of complete P96 time (%)",(-.5,12),4)
    replay()


if __name__=="__main__":
    main()
