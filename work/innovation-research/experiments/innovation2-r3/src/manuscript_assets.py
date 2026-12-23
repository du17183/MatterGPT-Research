"""Build paper tables and evidence files from accepted experiments."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from shutil import copy2
from statistics import mean, median
import sys
from prepare_r3 import acceptance

wave=Path(__file__).resolve().parents[1]
FACTORS={"t":"语法表固化","v":"并行原生校验","a":"就绪感知调度"}


def write_table(dst,zh,en,label,spec,heads,rows):
    ending=" \\\\\n"
    body="".join(" & ".join(row)+ending for row in rows)
    text=(r"\begin{table}[htbp]"+"\n"+r"\centering"+"\n"+
          rf"\bicaption{{{zh}}}{{{en}}}"+"\n"+rf"\label{{{label}}}"+"\n"+
          r"\renewcommand{\arraystretch}{1.18}"+"\n"+
          rf"\begin{{tabularx}}{{\linewidth}}{{{spec}}}"+"\n"+
          r"\toprule"+"\n"+" & ".join(heads)+ending+r"\midrule"+"\n"+
          body+r"\bottomrule"+"\n"+r"\end{tabularx}"+"\n"+r"\end{table}"+"\n")
    dst.write_text(text)


def f(x):
    return f"{x:.2f}"


def pct(x):
    return f"{x:+.2f}\\%"


def load(name):
    return json.loads((wave/"raw"/f"{name}-audit.json").read_bytes())


def plot_layout(man,accepted,ablation,arms):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False,
                         "pdf.fonttype":42,"savefig.bbox":"tight","savefig.pad_inches":.08})
    blue="#264967"; teal="#007D7B"; sand="#D39436"; mist="#DFE8EF"; ink="#132F43"

    def save(fig,key):
        for ext in ("pdf","png"):
            fig.savefig(man/"figures"/f"{key}.{ext}",dpi=200 if ext=="png" else None)
        plt.close(fig)

    fig,ax=plt.subplots(figsize=(6.55,2.75))
    labels=list(accepted["blocks"])
    positions=list(range(len(labels)))
    width=.23
    for shift,name,mark,color in zip((-width,0,width),arms,
            ("First-pool trigger","Shared cold start","Proposed"),(mist,blue,teal),strict=True):
        values=[accepted["blocks"][i]["arms"][name]["cifs_min"] for i in labels]
        ax.bar([j+shift for j in positions],values,width=width*.91,label=mark,color=color)
    ax.set_xticks(positions,[s.upper() for s in labels])
    ax.set_xlabel("Independent block")
    ax.set_ylabel("Reasonable unique CIFs per min")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,1.22),ncols=3,frameon=False,columnspacing=1)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y",alpha=.2)
    ax.set_axisbelow(True)
    save(fig,"r3_confirmation")

    fig,ax=plt.subplots(figsize=(5.75,2.45))
    labels=["Static C2 table","Parallel native check","Readiness scheduling"]
    values=[ablation["pooled_attribution"]["factors"][x]["shapley_s"]/len(ablation["blocks"]) for x in FACTORS]
    ax.barh(labels,values,color=(blue,teal,sand),height=.5)
    ax.invert_yaxis()
    ax.axvline(0,color=ink,linewidth=.8)
    ax.set_xlabel("Attributed wall-time reduction per block (s)")
    ax.grid(axis="x",alpha=.2)
    ax.set_axisbelow(True)
    ax.margins(x=.23)
    for i,v in enumerate(values):
        ax.annotate(f"{v:+.2f}",(v,i),xytext=(5 if v>=0 else -5,0),textcoords="offset points",
                    va="center",ha="left" if v>=0 else "right",color=ink)
    save(fig,"r3_attribution")

    fig,ax=plt.subplots(figsize=(7.2,2.65))
    ax.set_xlim(0,10.6); ax.set_ylim(0,4.26); ax.axis("off")
    def box(x,y,w,h,label,background):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.06,rounding_size=0.12",
                    facecolor=background,edgecolor=blue,linewidth=.8))
        ax.text(x+w/2,y+h/2,label,ha="center",va="center",color=ink,fontsize=8.5)
    def arrow(x,y,to_x,to_y):
        ax.add_patch(FancyArrowPatch((x,y),(to_x,to_y),arrowstyle="-|>",mutation_scale=11,color=blue,
                                     linewidth=1,shrinkA=2,shrinkB=3))
    box(.16,2.91,1.75,.60,"Static C2 table",mist)
    box(2.18,2.91,2.0,.60,"GPU graph decoding","#CFE7E7")
    box(.16,1.73,1.75,.60,"Native parser boot","#F6E8CF")
    box(4.59,2.05,1.74,.61,"Validated pool",mist)
    box(6.69,2.05,1.62,.61,"P96 with B3","#CFE7E7")
    box(8.67,2.05,1.66,.61,"Proxies and D4","#F6E8CF")
    box(5.77,.57,3.25,.60,"Readiness and queue events",mist)
    arrow(1.91,3.21,2.18,3.21)
    arrow(4.18,3.21,4.76,2.69)
    arrow(1.91,2.03,4.57,2.22)
    arrow(6.33,2.36,6.69,2.36)
    arrow(8.31,2.36,8.67,2.36)
    arrow(7.48,1.17,7.48,2.02)
    arrow(8.96,.92,9.44,2.02)
    ax.text(.18,3.9,"Cold process start",color=ink,fontsize=9,weight="bold")
    ax.text(10.36,3.9,"Final D4 delivery",color=ink,fontsize=9,ha="right",weight="bold")
    save(fig,"r3_runtime")


def append_records(path, records, primary):
    with path.open() as source:
        read=csv.DictReader(source)
        headers=read.fieldnames
        rows=list(read)
    known={row[primary] for row in rows}
    with path.open("a",newline="") as target:
        writer=csv.DictWriter(target,fieldnames=headers)
        writer.writerows(row for row in records if row[primary] not in known)


def evidence_index(dest, confirmation, factorial, n_targets, n_requests, totals, effects, count):
    ev=dest/"evidence"
    p=ev/"r3"
    records=(
        ("R3-236-1","5.2","独立组成冷启动到 D4 的双基线比较",confirmation,
         f"{n_targets} 个组成，{n_requests} 条请求/臂",
         f"较首池触发 {effects['fenced']['pooled_pct']:+.2f}%，较共享 {effects['shared']['pooled_pct']:+.2f}%",
         "成对区组 bootstrap，见审计 JSON"),
        ("R3-236-2","5.3","语法表、并行校验、调度的 2×2×2 归因与同步对照",factorial,
         f"{count} 个组成，{3*count} 条请求/臂","Shapley 全臂及单项移除","各区组效果见审计 JSON"),
        ("R3-236-3","5.2","C2 生成输出、B3 数值轨迹和 D4 一致性",confirmation,
         f"{n_requests} 条请求/臂",f"{totals} 个合理唯一 CIF","配对完整性核验"),
    )
    claims=[]
    experiments=[]
    for label,section,claim,phase,n,value,ci in records:
        file=f"{phase}-audit.json"
        record=f"evidence/r3/{file}"
        digest=sha256((p/file).read_bytes()).hexdigest()
        claims.append(dict(claim_id=label,section=section,claim=claim,experiment=phase,
            report="evidence/r3/decision.md",source_csv_or_evidence=record,analysis_script="evidence/r3/audit.py",
            sample_units=n,statistic=value,confidence_interval=ci,sha256=digest,public_status="R3包内",
            reproducibility_scope="RTX 4090 单机在线实验",denominator=n))
        experiments.append(dict(id=label,design=claim,sample=n,checkpoints="9301;9302;9303",
            scope="RTX 4090 冷启动到D4",primary_file=record,sha256=digest,public="R3包内"))
    append_records(ev/"Thesis_Claim_Evidence_Matrix.csv",claims,"claim_id")
    append_records(ev/"Thesis_Experiment_Index.csv",experiments,"id")


def main():
    dest=Path(sys.argv[1]).resolve()
    man=dest/"manuscript"
    evidence=dest/"evidence/r3"
    evidence.mkdir(parents=True,exist_ok=True)
    final_phase,final_ablation=acceptance()
    candidate="cost" if final_phase=="cost" else "readiness"
    arms=("fenced","shared",candidate)
    initial,accepted,ablation=map(load,("confirm",final_phase,final_ablation))
    if not (initial["complete"] and accepted["passes"] and ablation["passes"]):
        raise RuntimeError("Do not create R3 results until the independent gate and exact ablation both pass")
    for name in dict.fromkeys(("confirm","refined","pilot","ablation",final_phase,final_ablation)):
        copy2(wave/"raw"/f"{name}-audit.json",evidence/f"{name}-audit.json")
    for name in ("confirmation","confirmation-refined","ablation","roster-seal"):
        copy2(wave/"config"/f"{name}.json",evidence/f"{name}.json")
    if final_phase=="cost":
        for name in ("cost-confirmation", "cost-ablation", "external-seal"):
            copy2(wave/"config"/f"{name}.json",evidence/f"{name}.json")
        for name in (*accepted["blocks"], *ablation["blocks"]):
            copy2(wave/"config"/f"roster-{name}.json",evidence/f"roster-{name}.json")
    for name in ("decision", "protocol", "reproduction", "cost-method"):
        copy2(wave/"reports"/f"{name}.md",evidence/f"{name}.md")
    copy2(wave/"src/audit.py",evidence/"audit.py")
    all_blocks=accepted["blocks"]
    plus=accepted["effects"]
    totals=accepted["totals"]
    count=sum(len(x["arms"][candidate]["pools"]) for x in all_blocks.values())
    requests=count*3
    output=totals[candidate]["reasonable_unique"]
    selected=totals[candidate]["d4_selected_unique"]
    a0=ablation["pooled_attribution"]
    abl_n=len(ablation["blocks"])
    macro=dict(RthreeTargets=str(count),RthreeRequests=str(requests),RthreeUnique=str(output),
        RthreeSelected=str(selected),RthreeArmsCifs=f(totals[candidate]["cifs_min"]),
        RthreeFencedCifs=f(totals["fenced"]["cifs_min"]),RthreeSharedCifs=f(totals["shared"]["cifs_min"]),
        RthreeFencedGain=pct(plus["fenced"]["pooled_pct"]),RthreeSharedGain=pct(plus["shared"]["pooled_pct"]),
        RthreeMinShared=pct(plus["shared"]["min_pct"]),RthreeMaxShared=pct(plus["shared"]["max_pct"]),
        RthreeMinFenced=pct(plus["fenced"]["min_pct"]),RthreeMaxFenced=pct(plus["fenced"]["max_pct"]),
        RthreeCIShared="--".join(f(v) for v in plus["shared"]["block_bootstrap_ci_pct"]),
        RthreeCIFenced="--".join(f(v) for v in plus["fenced"]["block_bootstrap_ci_pct"]),
        RthreePreliminaryWorst=pct(initial["effects"]["shared"]["min_pct"]),
        RthreePreliminaryOverall=pct(initial["effects"]["shared"]["pooled_pct"]),
        RthreeAblationSeconds=f(a0["total_s"]/abl_n),
        RthreeTableSeconds=f(a0["factors"]["t"]["shapley_s"]/abl_n),
        RthreeValidationSeconds=f(a0["factors"]["v"]["shapley_s"]/abl_n),
        RthreeScheduleSeconds=f(a0["factors"]["a"]["shapley_s"]/abl_n),
        RthreeStreamSeconds=f(a0["streaming_only_s"]/abl_n),
        RthreeStreamGain=pct(a0["streaming_only_pct"]))
    for arm,tag in zip(arms,("Fenced","Shared","Proposed"),strict=True):
        median_first=median(z["arms"][arm]["timeline"]["first_publication_s"] for z in all_blocks.values())
        macro[f"RthreeFirst{tag}"]=f(median_first)
    commands=[r"\newcommand{"+chr(92)+k+"}{"+v+"}" for k,v in macro.items()]
    (man/"tables/r3_macros.tex").write_text("\n".join(commands)+"\n")
    rows=[]
    cfg="cost-confirmation" if final_phase=="cost" else "confirmation-refined"
    cc=json.loads((wave/"config"/f"{cfg}.json").read_bytes())["cohorts"]
    for block,z in all_blocks.items():
        rows.append((block.upper(),str(cc[block]["weights"]),*(f(z["arms"][a]["total_s"]) for a in arms),
                     str(z["arms"][candidate]["reasonable_unique"]),*(pct(z["changes_pct"][a]) for a in arms[:2])))
    write_table(man/"tables/r3_confirm.tex","独立扩大验证的冷启动交付实测","Cold-start delivery in the enlarged independent confirmation",
        "tab:r3-confirm","@{}lXrrrrrr@{}",("区组","权重","首池版/s","共享版/s","本文/s","唯一数","较首池版","较共享版"),rows)
    rows=[]
    for k in (f"t{t}v{v}a{a}" for t in (0,1) for v in (0,1) for a in (0,1)):
        values=[z["arms"][k]["total_s"] for z in ablation["blocks"].values()]
        rows.append(tuple(k[i] for i in (1,3,5))+tuple(f(z) for z in values)+(f(mean(values)),))
    write_table(man/"tables/r3_ablation.tex","三因素组合的完整交付时长","End-to-end delivery time for the factorial configurations",
        "tab:r3-ablation","@{}XXXrrrr@{}",("语法表","并行校验","调度",*(block.upper()+"/s" for block in ablation["blocks"]),"均值/s"),rows)
    rows=[]
    for k,zh in FACTORS.items():
        z=a0["factors"][k]
        per=[p["attribution"]["factors"][k]["shapley_s"] for p in ablation["blocks"].values()]
        rows.append((zh,f(z["shapley_s"]/abl_n),f(z["removal_s"]/abl_n),
                     pct(z["removal_relative_throughput_pct"]),f(min(per))+"--"+f(max(per))))
    write_table(man/"tables/r3_attribution.tex","完整交付降时的三因素归因","Factor attribution for end-to-end delivery time reduction",
        "tab:r3-attribution","@{}Xrrrr@{}",("因素","归因/s","单项移除/s","较移除增益","分块范围/s"),rows)
    with (evidence/"paired-confirmation.csv").open("w",newline="") as file:
        out=csv.writer(file)
        out.writerow(("block","weight","arm","wall_s","requests","reasonable_unique","d4_selected_unique","cifs_min"))
        for group,z in all_blocks.items():
            for arm in arms:
                s=z["arms"][arm]
                out.writerow((group,cc[group]["weights"],arm,s["total_s"],s["timeline"]["logical_requests"],
                              s["reasonable_unique"],s["d4_selected_unique"],s["cifs_min"]))
    (evidence/"manuscript-values.json").write_text(json.dumps(macro,ensure_ascii=False,indent=2)+"\n")
    evidence_index(dest, final_phase, final_ablation, count, requests, output, plus,
        sum(len(b["arms"]["t1v1a1"]["pools"]) for b in ablation["blocks"].values()))
    plot_layout(man,accepted,ablation,arms)


if __name__=="__main__":
    main()
