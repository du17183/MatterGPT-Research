"""Publish P387–P395 from measured receipts, preserving all gated statuses."""
from collections import Counter,defaultdict
from pathlib import Path
from shutil import copyfile
from statistics import mean,median

from combo387 import OUT, csvrows, key, read, sha, table

S={i:next(OUT.glob(f"P{i}_*")) for i in range(387,396)}


def md(p,title,body):
    p.write_text("# "+title+"\n\n"+body.rstrip()+"\n")


def call_matrix():
    costs=csvrows(S[391]/"P391_Teacher_Cost.csv")
    data=csvrows(S[391]/"P391_Gold_Anchor_Results.csv")
    bins=defaultdict(list)
    grouped=defaultdict(list)
    for r in data:
        bins[r["policy"],r["phase"]].append(r)
        grouped[r["policy"]].append(r)
    lines=[]
    for (policy,phase),a in sorted(bins.items()):
        d=mean(float(r["delta"]) for r in a)
        severe=mean(r["severe_drop"]=="True" for r in a)
        lines.append(dict(policy=policy,phase=phase,n=len(a),mean_gold_delta=d,severe=severe,median_TV=median(
            float(r["tv_to_gold"]) for r in a),phase_gold_pass=d>=-.05 and severe<=.10))
    table(S[391]/"P391_State_Conditional_Results.csv",lines)
    n=median(int(x["logical_rows"]) for x in costs)
    m=max(int(x["logical_rows"]) for x in costs)
    a={p:median(float(r["tv_to_gold"]) for r in arr) for p,arr in grouped.items()}
    passes=[p for p in ("B5_state_anchor","B6_gated") if a[p]>.001 and
            all(r["phase_gold_pass"] for r in lines if r["policy"]==p) and n<=32 and m<=128]
    return data,lines,costs,n,m,a,passes


def receipt_delimiter():
    panel=read(OUT/"manifests/panel.json")
    st=read(OUT/"raw/stocks.json")
    decisions=read(OUT/"raw/repair_decisions.json")
    inv={x["id"]:x for x in st}
    bad=[x for x in st if not x["matching"]]
    assert len(st)==110 and len(panel)==12
    misses=[]
    for x in bad:
        a,b=(x["arm"][arm] for arm in ("B1","B6"))
        repeat=[]
        path=OUT/"raw/limit_check"/key(x["id"])
        for ref,arm in zip((a,b),("B1","B6"),strict=True):
            f=path/arm/"receipt.json"
            if f.is_file():
                r=read(f)
                repeat.append((arm,r["status"]==ref["status"] and r["cif_sha"]==ref["cif_sha"],
                               r["optimizer"][0]["task"] if r["optimizer"] else "NA"))
        misses.append(dict(id=x["id"],split=x["lane"],A=a["optimizer"],B=b["optimizer"],
                           A_cif=a["cif"],B_cif=b["cif"],A_sha=a["cif_sha"],B_sha=b["cif_sha"],
                           A_forces=a["native_forces"],B_forces=b["native_forces"],replication=repeat))
    tab=[]
    for policy in ("fixed","random","clause"):
        examples=[x for x in decisions if x["method"]==policy]
        for x in examples:
            job=inv.get(x.get("id"))
            tab.append(dict(policy=policy,request=x["request"],target=x["target"],native=x["result"],
                            d01=job["arm"]["B1"]["status"] if job else "NOT_RUN",
                            ordered=job["arm"]["B6"]["status"] if job else "NOT_RUN",
                            native_checks=x["options_checked"],seconds=x["search_s"],candidate=x.get("id"),
                            d01_cif=job["arm"]["B1"].get("cif") if job else None))
    table(S[388]/"P388_Repaired_Endpoints_By_Control.csv",tab)
    return panel,st,misses,tab


def main():
    panel,stocks,misses,repair=receipt_delimiter()
    data,phase,costs,n,m,mt,mtp_pass=call_matrix()
    if mtp_pass:
        raise RuntimeError("A new MTP arm passed the frozen prerequisite; handle the training Pilot before finalization.")
    md(S[391]/"P391_MTP_GO_STOP_Decision.md","P391 训练准入",
       f"""STOP 当前配方。{len(phase)//4} 种语义状态共 {len(data)//4} 个独立于旧前缀的 A_train 前缀。状态锚定和门控 TV 中位分别 {mt['B5_state_anchor']:.8f} 与 {mt['B6_gated']:.8f}，低于冻结 .001。教师逻辑行数中位 {n:.1f}，最大 {m}；CPU 物理调用 {sum(int(r['fwd_calls']) for r in costs)} 次。B6 同时保护节点声明。概率门未过，训练和 C0/C2 自由生成未放行。""")
    md(S[391]/"P391_MTP_Combination_Analysis.md","P391 分支信号",
       """边缘质量的关系由相同教师与真实首词路径直接复算。特定状态可保留真实标签质量，但调整权重导致的 TV 中位指标仍很小。K2/P46 与 P83 作为历史等曝光和等时间对照。新 B5/B6 的值属于训练前机制，无法回答结构生成收益。[逐状态表](P391_State_Conditional_Results.csv)""")
    effects=csvrows(OUT/"P395_Paired_Effects.csv")
    factorial=csvrows(S[390]/"P390_8_Arm_Factorial_Results.csv")
    modes={r["mode"] for r in factorial}
    mode="fixed_total_CPU" if "fixed_total_CPU" in modes else "fixed_CPU_after_generation"
    group=defaultdict(dict)
    for r in factorial:
        if r["mode"]==mode:group[r["arm"]][r["target"]]=r
    def avg(a,k):
        return mean(float(r[k]) for r in group[a].values())
    def eff(a,b,k="selected_unique"):
        return next(r for r in effects if (r["mode"],r["method"],r["control"],r["metric"])==(mode,a,b,k))
    def display(a,b):
        v=eff(a,b)
        return f"{float(v['mean_delta']):+.3f} [{float(v['lo95']):+.3f}, {float(v['hi95']):+.3f}]"
    def phase_rows(k):
        return [r for r in effects if r["mode"]==mode and r["metric"]=="selected_unique" and r["contrast"]==k]
    controls={"A4":("A0","A1","A2","C_fixed","C_random","C_sorted"), "A5":("A1","A3","BD_random"),
              "A6":("A0","A2","A3","CD_fixed","CD_random","CD_sorted"),"A7":("A1","A4","A5","A6")}
    quality=read(OUT/"raw/match_and_fingerprint_audit.json")
    q_complete=(OUT/"raw/properties_P0.json").is_file() and (OUT/"raw/properties_ALIGNN.json").is_file()
    eligible=[]
    for a,refs in controls.items():
        if a in {"A4","A5","A7"} and misses:
            continue
        if not q_complete or quality["errors"] or mode!="fixed_total_CPU":
            continue
        entries=[eff(a,c) for c in refs]
        signal=min(float(x["mean_delta"]) for x in entries)>=.25 and min(float(x["lo95"]) for x in entries)>0
        quality_guard=avg(a,"joint")>=max(avg(b,"joint") for b in refs if b in group)-.05
        if signal and quality_guard:
            eligible.append(a)
    if eligible:
        raise RuntimeError(f"P394 independent confirmation required for {eligible}")
    (OUT/"raw/quality_counterexample.json").write_text(__import__("json").dumps(misses,indent=2)+"\n")
    plus=[]
    for x in misses:
        a=x["A"][0]
        b=x["B"][0]
        plus.append(f"{x['id']}：D01 实际目标函数值 {a['materialized_f_values']}，{a['task']}。"
                    f"ordered_c 实际值 {b['materialized_f_values']}，{b['task']}。"
                    f"两臂均输出 CIF，但 CIF 哈希、终态及末态力不同。复跑回执 {x['replication']}。")
    bad=" ".join(plus) if plus else "本开发盘全部无差异。"
    bd=display("A5","A3")
    bc=display("A4","A1")
    cd=display("A6","A3")
    best=max(("A4","A5","A6"),key=lambda a:avg(a,"selected_unique"))
    triple=display("A7",best)
    d4effect=display("A7","A4")
    controls_report=f"""主要口径为 {mode}，每个目标三槽，配对目标 {len(panel)}。
    
| 比较 | 每目标合理唯一 CIF 差值 [95% CI] |
|---|---|
| B+C 相对 B 且完整重抽 | {bc} |
| B+D4 相对 D01+D4 | {bd} |
| C+D4 相对 D01+D4 且完整重抽 | {cd} |
| B+C+D4 相对最强两两组合 {best} | {triple} |
| B+C+D4 相对 B+C | {d4effect} |
"""
    screens=dict(BC="STOP 当前组合。B 有数值边界反例。"+controls_report,
                 BD="ENGINEERING_ONLY。旧 D4 作用已验证，本盘未通过新增前置筛选确认。"+controls_report,
                 CD="INCONCLUSIVE。局部原生支持有实测结构，组合筛选增量未过预注册。"+controls_report,
                 BCD="STOP。三者未通过相对强对照和数值等价的联合门。"+controls_report)
    md(S[388]/"P388_GO_STOP_Decision.md","P388 裁决",screens["BC"]+"\n\n"+bad)
    md(S[389]/"P389_GO_STOP_Decision.md","P389 裁决",screens["BD"]+"\n"+screens["CD"])
    md(S[390]/"P390_GO_STOP_Decision.md","P390 裁决",screens["BCD"]+"\n\n"+bad)
    table(S[389]/"P389_CD_Repair_Priority.csv",
          [r for r in csvrows(OUT/"raw/action_and_cost_ledger.csv") if r["arm"] in ("A6","CD_sorted","CD_random","CD_fixed")
          and r["action"]=="repair"])
    for name,src in (
        ("P389_Quality_Diversity_Results.csv",S[390]/"P390_Quality_Diversity_Analysis.csv"),
        ("P389_Equal_Budget_Results.csv",OUT/"P395_Equal_Budget_Comparison.csv"),
        ("P389_Paired_Effects.csv",OUT/"P395_Paired_Effects.csv"),
        ("P388_Paired_Effects.csv",S[388]/"P388_BC_Paired_Effects.csv")):
        copyfile(src,(S[388] if name.startswith("P388") else S[389])/name)
    table(S[394]/"P394_Independent_Confirmation.csv",[
        dict(candidate=a,status="NOT_RUN",reason="P393 preregistered incremental, quality or parity requirement not met",
            independent_targets=0, independent_natural_failures=0, GPU_h=0) for a in
        ("B+C","B+D4","C+D4","B+C+D4","C2-State-Adaptive-K2/M01","B+S01")])
    md(S[394]/"P394_GO_STOP_Decision.md","P394",
       "NOT_RUN。没有候选同时达到相对最强对照的增量、质量与结构合同。独立目标队列和 P146 Final 保持封存。")
    ranking=[
      dict(rank=1,combination="C+D4",status="INCONCLUSIVE",new_mechanism="选择时可观测的失败价值与剩余预算",
           payoff=cd,control="A3 and repair-order controls",quality="P96 accepted endpoints, D4 and ALIGNN proxy",cost=avg("A6","logical_cpu_s"), independent="NOT_RUN",next="仅在新自然失败队列扩大支持后，与完整重抽+D4 复核"),
      dict(rank=2,combination="B+C",status="STOP_CURRENT",new_mechanism="最大化局部恢复的预估新增合格 CIF/CPU 秒",
           payoff=bc,control="A1 and three repair controls",quality="new solver-evaluation-limit counterexample",cost=avg("A4","logical_cpu_s"),independent="NOT_RUN",next="先保持原生标量 maxfun 停止语义并确认"),
      dict(rank=3,combination="B+D4",status="ENGINEERING_ONLY",new_mechanism="前置轻量候选优先级",
           payoff=bd,control="A3, A1, random and BD_gate",quality="quality guard or B equality not established",cost=avg("A5","logical_cpu_s"),independent="NOT_RUN",next="保留 D4 原贡献与旧有序 B 结果"),
      dict(rank=4,combination="B+C+D4",status="STOP_CURRENT",new_mechanism="三因素动作预算和选择目标联合",
           payoff=triple,control=best,quality="fails B strict receipt and strongest pair gate",cost=avg("A7","logical_cpu_s"),independent="NOT_RUN",next="先证明两模块有价值"),
      dict(rank=5,combination="C2-State-Adaptive-K2/M01",status="STOP_CURRENT",new_mechanism="C2-state reweighted teacher target",
           payoff=mt["B5_state_anchor"],control="frozen gold path, marginal and fixed anchor",quality="branch TV gate fails",cost=None,independent="NOT_RUN",next="新教师分支有可信信号才重开"),
      dict(rank=6,combination="B+S01",status="NOT_RUN",new_mechanism="no newly verified scheduling feature",
           payoff="archived B+S01 vs B+LPT −2.15%",control="archived B+LPT",quality="same historical exact backend",cost=None,
           independent="NOT_RUN",next="保留旧调度结论，不复做"),
    ]
    table(S[393]/"P393_Combination_Ranking.csv",ranking)
    md(S[393]/"P393_GO_STOP_Decision.md","P393 综合裁决","未达 P394 开启条件。"+controls_report)
    md(OUT/"P395_Second_Contribution_Ranking.md","P395 候选排序",
       "\n".join(f"{r['rank']}. **{r['combination']}** · {r['status']}。{r['new_mechanism']}。{r['payoff']}。" for r in ranking)
        +"\n\n"+controls_report)
    md(OUT/"P395_Thesis_Recommendation.md","论文定位",
       """第一创新点保留 C2。D4 保留为同池选材模块。D01 与有序 FP64 的 P370 独立结果仍可写在重建效率章节，正文限定原 64 结构与实际数字。补充披露 P387–P395 的新函数评价边界反例。最接近可研究的是 C+D4 的失败价值排序，现有数据最多证明可恢复部分自然失败。发现其他同类算法不构成停线依据。若要继续，最小补证是在不动 C2 时先收集开放独立目标池的至少 50 种自然失败，同时选固定三槽和成本护栏，真实对照完整重抽+D4。B+C 单另进行原生评价上限等价修复。本轮未确认第二创新点。""")
    rbase=read(OUT/"raw/base/batch_receipt.json")
    rrepair=read(OUT/"raw/repair/batch_receipt.json")
    gen=csvrows(OUT/"raw/generation_cpu_cost.csv") if (OUT/"raw/generation_cpu_cost.csv").is_file() else []
    prop=read(OUT/"raw/properties_P0.json")
    ac=read(OUT/"raw/properties_ALIGNN.json")
    md(OUT/"P395_Compute_Cost_Summary.md","资源账本",f"""CPU 新实测 D01 与 B 候选最多核六路并行。主 192 个任务实际墙钟 {rbase['wall_s']:.2f}s，修复 28 个 {rrepair['wall_s']:.2f}s，两批分别计单独冷启动。保留面板所有自然失败。原始队列的 TOKEN_LIMIT 与自然 EOS/native 失败分列。核成本与计算机进程 CPU 时间在逐臂文件分开。结构耗时、P0 {len(prop)} 结构及 ALIGNN {len(ac)} 结构均有实际日志与每结构秒数。已保存 CPU 同带生成 {sum(r['sha_match']=='True' for r in gen)}/{len(gen)} 条，归因单请求墙钟总和 {sum(float(r['seconds']) for r in gen):.3f}s。策略 CPU 包含的组件见 action_and_cost_ledger。无 GPU、无训练。\n\n固定预算处理采取串行服务墙钟，不把单请求旧批次排队延迟当作新耗时。倍率只代表此面板。""")
    md(OUT/"P395_Claim_Evidence_Matrix.md","证据矩阵",
       """| 可陈述的结论 | 证据 |
|---|---|
| 自然失败局部原生恢复有真实结构，但没有在固定预算下确认最终增量 | P388 修复端点与 P395 配对表 |
| P370 旧 B 提速在原 64 结构成立，新开发盘发现函数评价上限路径差异 | P387 原始收据、P388 等价性表、新反例及复验 |
| P115 D4 同池有效；本轮三因子独立新增未确认 | P387 D4 源审计、P390 八臂及交互 |
| P391 两种新状态锚定未通过概率护栏 | P391 前缀、教师调用、逐状态概率 |
| P392 B+S01 已被旧实验直接测试，本轮新机制未放行 | P392 成本秩与 P386 调度 |
| 新独立收益和硕士第二创新点 | P394 NOT_RUN，P395 未确认 |
""")
    md(OUT/"P395_GO_STOP_Decision.md","P395 定案",
       "**没有第二创新点通过。本轮组合扩验 STOP，C+D4 保留探索证据。**\n\n"+controls_report+"\n"+bad)
    md(OUT/"P395_README.md","P387–P395 档案",
       f"""**第二创新点尚未确认。** P387 源码与历史证据已核查，P388–P390 实际获得 {len(stocks)} 对 P96 回执，严格一致 {len(stocks)-len(misses)}/{len(stocks)}。使用 12 目标的开发盘，8 条自然 EOS/native 失败。P391 独立概率机制 未通过。P392、P394 按门标记 NOT_RUN。GPU 0 GPU·h。
       
{controls_report}

- [最终裁决](P395_GO_STOP_Decision.md) · [候选排序](P395_Second_Contribution_Ranking.md) · [技术边界](P395_Claim_Evidence_Matrix.md)
- [历史组件](P395_Component_Registry.csv) · [固定预算](P395_Equal_Budget_Comparison.csv) · [实验统计](P395_Paired_Effects.csv)
- [完整资源](P395_Compute_Cost_Summary.md) · [论文建议](P395_Thesis_Recommendation.md) · [SHA256](SHA256SUMS)
""")
    table(OUT/"P395_Next_Research_Directions.csv",ranking)
    files={
        "Component_Registry.csv":S[387]/"P387_Component_Registry.csv",
        "Combination_Feasibility.csv":S[387]/"P387_Combination_Feasibility.csv",
        "BC_Results.csv":S[388]/"P388_BC_Comparison.csv",
        "BD_Results.csv":S[389]/"P389_BD_Comparison.csv",
        "CD_Results.csv":S[389]/"P389_CD_Comparison.csv",
        "BCD_Factorial_Results.csv":S[390]/"P390_8_Arm_Factorial_Results.csv",
        "Combination_Interaction.csv":S[390]/"P390_Interaction_Analysis.csv",
        "MTP_Results.csv":S[391]/"P391_State_Conditional_Results.csv",
        "B_S01_Results.csv":S[392]/"P392_Scheduling_Pilot.csv",
        "Quality_Diversity_Results.csv":S[390]/"P390_Quality_Diversity_Analysis.csv",
        "Independent_Confirmation.csv":S[394]/"P394_Independent_Confirmation.csv",
    }
    for rel,path in files.items():copyfile(path,OUT/("P395_"+rel))
    print("STOP",mode,"benchmark pairs",len(stocks)-len(misses),len(stocks),"properly gated P394",len(eligible),
          "GEN",sum(r["sha_match"]=="True" for r in gen),len(gen), "ARM C+D4",cd,"ABC+D4",triple)


if __name__=="__main__":
    main()
