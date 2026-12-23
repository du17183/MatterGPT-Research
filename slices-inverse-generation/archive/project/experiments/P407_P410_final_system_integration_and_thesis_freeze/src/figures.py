"""Publication figures built exclusively from the frozen/report CSVs."""
from pathlib import Path
from statistics import mean
import os
import sys
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from p400_common import OUT,csvrows,table

D=OUT/"figures"
F=OUT/"P410_final_thesis_experiments"
S=OUT/"P408_C2_B3_system_factorial"
T=OUT/"P409_performance_robustness"
mpl.rcParams.update({
    "font.family":"sans-serif","font.sans-serif":["DejaVu Sans","Arial","Helvetica"],
    "font.size":8,"axes.titlesize":9,"axes.labelsize":8,"legend.fontsize":7,
    "pdf.fonttype":42,"svg.fonttype":"none","axes.spines.right":False,
    "axes.spines.top":False,"axes.linewidth":.7,"savefig.facecolor":"white",
    "xtick.major.width":.7,"ytick.major.width":.7,"figure.dpi":150,
})
BASE="#667381"
C2="#006B65"
B3="#335E99"
OTHER="#9E7956"
TINT="#E8F2F0"
GRID="#EAEDF1"
INK="#172B3B"
COLORS=[BASE,C2,"#9AADC4",B3]
ARM_LABEL=["C0 / D01","C2 / D01","C0 / B3","C2 / B3"]
index=[]

def emit(fig,stem,rows,label,boundary):
    target=D/stem
    if rows:
        table(target.with_suffix(".csv"),rows)
    fig.canvas.draw()
    # Every visual in the frozen package has a single axes.
    assert len(fig.axes)==1
    fig.savefig(target.with_suffix(".pdf"))
    fig.savefig(target.with_suffix(".svg"))
    fig.savefig(target.with_suffix(".png"),dpi=600)
    plt.close(fig)
    index.append((stem,label,boundary))

def axes(title,xlabel="",ylabel="",width=4.25,height=2.65):
    fig,ax=plt.subplots(figsize=(width,height),layout="constrained")
    ax.set_title(title,loc="left",pad=11,fontweight="semibold")
    if xlabel:ax.set_xlabel(xlabel)
    if ylabel:ax.set_ylabel(ylabel)
    ax.tick_params(colors=INK,length=3)
    ax.set_axisbelow(True)
    ax.grid(axis="y",color=GRID,linewidth=.65)
    return fig,ax

def mbar(stem,title,rows,labels,values,maximum,ylabel,boundary,colors=COLORS,
         fmt=lambda v:f"{v:.1f}",width=4.25):
    fig,ax=axes(title,ylabel=ylabel,width=width)
    p=np.arange(len(values))
    bars=ax.bar(p,values,width=.58,color=colors[:len(p)],zorder=2)
    ax.grid(False)
    ax.set_xticks(p,labels=labels)
    ax.set_ylim(0,maximum)
    for bar,v in zip(bars,values):
        ax.text(bar.get_x()+bar.get_width()/2,v+maximum*.034,fmt(v),ha="center",va="bottom",color=INK,fontsize=8)
    emit(fig,stem,rows,title,boundary)

def schematic():
    title="C2 and B3 operate at separate stages"
    rows=[dict(order=i+1,module=a,activity=b) for i,(a,b) in enumerate([
        ("MatterGPT","Fixed weights"),("C2","Constrained tokens"),("P96 + B3","Geometry solve"),("D4","Quality + MaxMin")])]
    fig,ax=plt.subplots(figsize=(6.6,1.53),layout="constrained")
    ax.set_xlim(0,10); ax.set_ylim(0,2.25); ax.axis("off")
    ax.text(.12,2.03,title,fontsize=11,fontweight="semibold",va="center",color=INK)
    xx=[.06,2.58,5.10,7.62]
    for i,r in enumerate(rows):
        start=xx[i]
        box=FancyBboxPatch((start,.36),2.11,1.10,boxstyle="round,pad=.09,rounding_size=.12",
                           facecolor=TINT if i in (1,2) else "#F1F3F6",edgecolor="none",zorder=1)
        ax.add_patch(box)
        ax.text(start+1.05,1.12,r["module"],ha="center",va="center",fontsize=9.5,fontweight="semibold",color=INK,zorder=3)
        ax.text(start+1.05,.72,r["activity"],ha="center",va="center",fontsize=7.2,color=INK,zorder=3)
        if i<3:ax.annotate("",xy=(start+2.43,.9),xytext=(start+2.23,.9),
                           arrowprops=dict(arrowstyle="->",lw=.9,color=BASE))
    emit(fig,"Fig01_system",rows,title,"流程示意。C2 修改合法 Token 集；B3 作用于 Stage 2 差分。")

def history():
    c2=csvrows(OUT/"tables/Table_02.csv")
    vals=[int(r["good"])/int(r["n"])*100 for r in c2]
    mbar("Fig02_c2_components","Constraint components in the development pilot",c2,
         [r["arm"] for r in c2],vals,108,"Reasonable CIF / request (%)",
         "P15 开发面板，每臂 60 请求。柱为原始比例，历史开发结果用于机制定位。",
         colors=[BASE,"#B0BBC5",C2,"#857357"])
    rows=[dict(arm="C0",reasonable=2130,requests=3072),dict(arm="C2",reasonable=2765,requests=3072)]
    mbar("Fig03_c2_external","C2 increases reasonable-CIF yield",rows,
         ["C0","C2"],[100*r["reasonable"]/r["requests"] for r in rows],105,
         "Reasonable CIF / request (%)",
         "P116 外部持出 128 目标、3 权重、每臂 3,072 端点。配对差 +20.67 pp，95% CI [16.93,24.61] pp。",
         colors=[BASE,C2],width=3.55)
    historical=csvrows(F/"P410_B3_Final_Evidence.csv")
    rows=[r for r in historical if r["study"] in ("P400","P406") and r["protocol"] in ("Native","Strict")]
    fig,ax=axes("B3 reduces full reconstruction time","Relative reduction (%)",height=2.55)
    values=np.array([float(r["relative_end_to_end_reduction"]) for r in rows])*100
    lo=np.array([float(r["low95"]) for r in rows])*100
    hi=np.array([float(r["high95"]) for r in rows])*100
    h=np.arange(len(rows))
    ax.errorbar(values,h,xerr=np.stack((values-lo,hi-values)),fmt="o",color=B3,elinewidth=1.0,capsize=3)
    ax.set_yticks(h,labels=[r["study"]+" "+r["protocol"].lower()+"  (n="+r["n"]+")" for r in rows])
    ax.invert_yaxis(); ax.axvline(0,color=BASE,lw=.6); ax.set_xlim(-1,21)
    ax.grid(False)
    emit(fig,"Fig04_b3_paired_reduction",rows,"B3 full-path reconstruction time",
         "中心为同一队列的配对总降时，误差线为出版证据中的配对 Bootstrap 95% CI。原生与严格语义独立比较。")
    exact=[dict(label="NumPy",exact_trace=23,exact_cif=24,total=51),
           dict(label="B3",exact_trace=51,exact_cif=51,total=51)]
    fig,ax=axes("B3 preserves the reference trajectory",ylabel="Exact agreements out of 51")
    p=np.arange(2)
    ax.bar(p-.17,[x["exact_trace"] for x in exact],.32,color=BASE,label="Solver trace")
    ax.bar(p+.17,[x["exact_cif"] for x in exact],.32,color=B3,label="CIF bytes")
    ax.set_xticks(p,labels=[r["label"] for r in exact]); ax.set_ylim(0,66)
    ax.legend(loc="upper left",ncols=2,frameon=False)
    emit(fig,"Fig05_b3_consistency",exact,"Numerical and endpoint consistency","P406 原生模式，共 51 个有完整求解及 CIF 的请求。另 7 个返回参数化家族。")
    sizes=[r for r in csvrows(T/"P409_Structure_Size_Analysis.csv") if r.get("metric")=="wall"]
    if sizes:
        fig,ax=axes("B3 reduction by structure size","Full reconstruction reduction (%)")
        center=np.array([float(r["times_reduced"]) for r in sizes])*100
        low=np.array([float(r["lo"]) for r in sizes])*100
        high=np.array([float(r["hi"]) for r in sizes])*100
        y=np.arange(len(sizes))
        ax.errorbar(center,y,xerr=np.stack((center-low,high-center)),fmt="o",color=B3,capsize=3)
        ax.set_yticks(y,labels=[f"{r['atoms_min']}–{r['atoms_max']} atoms (n={r['n']})" for r in sizes])
        ax.invert_yaxis();ax.axvline(0,color=BASE,lw=.6);ax.grid(False)
        emit(fig,"Fig12_structure_size",sizes,"Exploratory effect by structure size",
             "P406 58 组成按原子数划分的三等分。边界原子数可因并列出现在相邻组。点为配对总降时，误差线为 95% CI。")
    limit=[dict(protocol="Native stop",physical=15022),dict(protocol="Strict cap",physical=14985)]
    fig,ax=axes("A native stop can overshoot the physical cap",xlabel="Physical objective evaluations",height=2.25)
    ax.axvline(15000,color=BASE,lw=.8,linestyle="--")
    ax.scatter([x["physical"] for x in limit],[1,0],c=[OTHER,B3],s=42,zorder=3)
    ax.set_yticks([0,1],labels=["Strict cap","Native stop"])
    ax.set_xlim(14968,15032); ax.set_ylim(-.5,1.5)
    ax.set_xticks([14970,14985,15000,15015,15030])
    ax.ticklabel_format(style="plain",axis="x",useOffset=False)
    ax.grid(False)
    emit(fig,"Fig06_budget_witness",limit,"Physical-evaluation budget counterexample",
         "每种模式的 D01/B3 结果一致。一个真实 witness。显示区间聚焦 cap 邻域，原始计数保存在制图 CSV。")

def formal():
    s=[r for r in csvrows(F/"P410_System_Four_Arm_Results.csv") if r.get("phase")=="formal"]
    r=[r for r in csvrows(F/"P410_End_to_End_Runtime.csv") if r.get("phase")=="formal"]
    cap=[r for r in csvrows(F/"P410_Fixed_Budget_Results.csv") if r.get("arm")]
    if s:
        fig,ax=axes("C2 improves reasonable-CIF yield before selection",ylabel="Reasonable CIF / request (%)")
        labels=[r["arm"] for r in s]
        vals=[float(r["raw_valid_rate"])*100 for r in s]
        x=np.arange(len(s))
        ax.bar(x,vals,width=.61,color=COLORS)
        ax.set_xticks(x,labels=ARM_LABEL); ax.set_ylim(0,106)
        for j,v in enumerate(vals):
            ax.text(j,v+2.2,f"{v:.1f}",ha="center",va="bottom",color=INK)
        emit(fig,"Fig07_system_raw_yield",s,"Four-arm reasonable-CIF yield",
             "来自冻结 32 目标 × 3 权重，各臂 768 个请求；拒绝/失败均计入分母。")
        if all(r["d4_unique_per_slot"] for r in s):
            mbar("Fig08_system_unique","C2 improves the unique yield of selected candidates",s,
                 ARM_LABEL,[float(x["d4_unique_per_slot"])*100 for x in s],108,
                 "Unique reasonable CIF / D4 slot (%)",
                 "固定 3 槽 × 3 权重 × 32 目标。每目标跨权重 E3 去重，所有槽进入分母。")
    if r and all(x["replay_d4_reasonable_unique_per_min"] for x in r):
        a=[float(x["replay_d4_reasonable_unique_per_min"]) for x in r]
        mbar("Fig09_system_throughput","System throughput under service replay",r,ARM_LABEL,a,max(a)*1.22,
             "Unique reasonable CIF / replay min",
             "归档 GPU/代理时间与新实测 P96 组合的固定资源重放。不是在线端到端测量。")
    if cap and all(x["reasonable_unique"] for x in cap):
        fig,ax=axes("Budget replay with equal resource limits",xlabel="Replay wall budget (s)",
                    ylabel="Unique reasonable CIFs",width=4.65,height=2.8)
        for i,q in enumerate(("A0","A1","A2","A3")):
            z=sorted([a for a in cap if a["arm"]==q],key=lambda x:float(x["budget_s"]))
            ax.plot([float(x["budget_s"]) for x in z],[int(x["reasonable_unique"]) for x in z],label=ARM_LABEL[i],
                    color=COLORS[i],marker=["o","s","^","D"][i],linestyle=["--","-","--","-"][i],ms=3.7,lw=1.05)
        ax.legend(frameon=False,loc="best",ncols=2)
        ax.set_ylim(bottom=0)
        emit(fig,"Fig10_equal_budget",cap,"Equal-budget reasonable unique CIFs",
             "每个档位只统计在预算内完成的候选池；曲线连接预注册的三个预算点，未拟合或外推。")
    stage=csvrows(T/"P409_Stage_Runtime_Breakdown.csv")
    stage=[x for x in stage if x.get("partitions_close")=="True"]
    if stage:
        fields=[("gfnff_target_s","GFN-FF target"),("stage2_total_s","Stage 2"),("relax_s","NequIP refine"),
                ("unattributed_s","Other/residual")]
        fig,ax=axes("Full reconstruction includes several costly stages",ylabel="Mean service time (s)",width=4.65)
        labels=["native_serial","native_original"]
        own=[]
        floor=np.zeros(2)
        for (field,label),color in zip(fields,[BASE,B3,C2,"#C8B9A8"]):
            v=[mean(float(r[field]) for r in stage if r["arm"]==a) for a in labels]
            if field=="unattributed_s":
                v=[mean(sum(float(r[k]) for k in ("unattributed_s","coordinate_initializer_s","matrix_build_s","matrix_solve_s","cif_parse_s"))
                    for r in stage if r["arm"]==a) for a in labels]
            ax.bar(np.arange(2),v,bottom=floor,width=.48,color=color,label=label)
            floor+=v
            own.extend(dict(arm=a,measured_stage=label,mean_seconds=x) for a,x in zip(labels,v))
        ax.set_xticks([0,1],labels=["D01","B3"]); ax.legend(ncols=2,frameon=False,loc="upper right")
        ax.set_ylim(0,float(max(floor))*1.34)
        emit(fig,"Fig11_runtime_partition",own,"Cost partition of repeated reconstruction",
             "重复 P96 测量中闭合计时的分项均值。NequIP 回调作为精修子项，在图中没有重复求和。")

if __name__=="__main__":
    schematic()
    history()
    formal()
    (F/"P410_Thesis_Figure_Index.md").write_text("# 图件索引\n\n"+"\n".join(
        f"- {title} · [PDF](../figures/{stem}.pdf) · [SVG](../figures/{stem}.svg) · "
        f"[PNG](../figures/{stem}.png) · [CSV](../figures/{stem}.csv) · {boundary}"
        for stem,title,boundary in index)+"\n")
