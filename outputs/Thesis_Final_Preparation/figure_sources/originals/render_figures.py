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


def canvas(height):
    fig, ax = plt.subplots(figsize=(6.0, height))
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    return fig, ax


def link(ax, start, end, color=GREY):
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=.9,
                                shrinkA=0, shrinkB=0, mutation_scale=9))


def box(ax, row, x, y, width, height, font, stacked=False):
    key = row["role"] == "key"
    ax.add_patch(FancyBboxPatch(
        (x,y), width,height, boxstyle="round,pad=.005,rounding_size=.011",
        edgecolor=BLUE if key else GREY, linewidth=1.15 if key else .8,
        facecolor=PALE if key else "white"))
    if stacked:
        ax.text(x+width/2,y+height/2,row["primary"]+"\n"+row["secondary"].replace("|","\n"),
                ha="center",va="center",linespacing=1.28,fontproperties=font,
                fontsize=9.8,color=BLUE if key else DARK)
    else:
        ax.text(x+width/2,y+height*.68,row["primary"],ha="center",va="center",
                fontproperties=font,fontsize=10.7,color=BLUE if key else DARK)
        ax.text(x+width/2,y+height*.31,row["secondary"],ha="center",va="center",
                fontproperties=font,fontsize=8.8,color=GREY)


def diagram(name, font, feedback=False):
    rows = [r for r in read("method_diagrams.csv") if r["figure"] == name]
    fig, ax = canvas(1.65)
    xs = (.018,.267,.516,.765)
    width, y, height = .217, .45, .42
    for x, row in zip(xs, rows, strict=True):
        box(ax,row,x,y,width,height,font)
    for x, end in zip(xs[:-1],xs[1:],strict=True):
        link(ax,(x+width+.008,.66),(end-.008,.66))
    if feedback:
        first, last = xs[1]+width/2, xs[3]+width/2
        ax.plot([last,last,first],[.442,.235,.235],color=BLUE,lw=.85)
        link(ax,(first,.235),(first,.438),BLUE)
        note = "更新后的拓扑状态与剩余 Token 预算"
        position = (first+last)/2
    else:
        note = "每个标量目标函数评价均计入物理账本"
        position = .5
    ax.text(position,.11,note,ha="center",va="center",
            fontproperties=font,fontsize=9.4,color=GREY)
    export(fig,name)


def system_diagram(font):
    rows = [r for r in read("method_diagrams.csv") if r["figure"] == "system_flow"]
    fig, ax = canvas(2.85)
    top_xs = (.019,.217,.415,.613,.811)
    width = .169
    for x, row in zip(top_xs,rows[:5],strict=True):
        box(ax,row,x,.70,width,.226,font,stacked=True)
    for x, end in zip(top_xs[:-1],top_xs[1:],strict=True):
        link(ax,(x+width+.007,.813),(end-.008,.813))

    p96_x, p96_w = .679, .301
    ax.add_patch(FancyBboxPatch(
        (p96_x,.125), p96_w,.453,boxstyle="round,pad=.005,rounding_size=.011",
        edgecolor=GREY, linewidth=.9, facecolor="white"))
    center = p96_x+p96_w/2
    ax.text(center,.513,rows[5]["primary"],ha="center",va="center",
            fontproperties=font,fontsize=10.8)
    ax.text(center,.433,rows[5]["secondary"],ha="center",va="center",
            fontproperties=font,fontsize=9.15,color=GREY)
    box(ax,rows[6],p96_x+.019,.155,p96_w-.038,.229,font,stacked=True)
    # The SLICES output enters P96 at the right of the top row.
    inlet = top_xs[-1]+width/2
    link(ax,(inlet,.692),(inlet,.587))

    downstream = [(.450,.185),(.220,.185),(.019,.155)]
    for (x, w), row in zip(downstream,rows[7:],strict=True):
        box(ax,row,x,.243,w,.226,font,stacked=True)
    source = p96_x
    for x, w in downstream:
        link(ax,(source-.008,.356),(x+w+.008,.356))
        source=x
    second_note = "同一请求标识贯穿生成、重建与候选选择"
    ax.text(.5,.041,second_note,ha="center",va="center",
            fontproperties=font,fontsize=9.4,color=GREY)
    export(fig,"system_flow")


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
    parser.add_argument("--only-diagrams", action="store_true")
    parser.add_argument("--cjk-font", type=Path, required=True)
    args = parser.parse_args()
    if not args.cjk_font.is_file():
        parser.error("CJK font file is missing")
    cjk = FontProperties(fname=str(args.cjk_font))
    with mpl.rc_context({"svg.fonttype":"path"}):
        system_diagram(cjk)
        diagram("c2_flow",cjk,feedback=True)
        diagram("b3_flow",cjk)
    if args.only_diagrams:
        return
    ext=read("c2_external.csv")
    interval_plot("c2_effect",("All targets (128)","Seen compositions (64)","Unseen compositions (64)"),
       [(r["delta"],r["lo"],r["hi"]) for r in ext],"C2 − C0, reasonable CIF yield (pp)",(-1,34),10)
    b3=[r for r in read("b3_comparison.csv") if r["method"]=="original"]
    interval_plot("b3_effect",("Native stopping","Strict physical budget"),
       [(r["relative"],r["lo"],r["hi"]) for r in b3],"Paired reduction of complete P96 time (%)",(-.5,12),4)
    replay()


if __name__=="__main__":
    main()
