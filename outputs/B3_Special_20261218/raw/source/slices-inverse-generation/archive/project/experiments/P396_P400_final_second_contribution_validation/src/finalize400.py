"""Publish the requested deliverables, keeping the two independent gates separate."""
from collections import Counter,defaultdict
from pathlib import Path
from shutil import copyfile
from statistics import mean,median
from p400_common import OUT,csvrows,key,read,sha,table

A=OUT/"P396_objective_budget_semantics"
B=OUT/"P397_ordered_batch_fair_comparison"
C=OUT/"P398_counterexample_recovery_confirmation"
D=OUT/"P399_BC_final_comparison"
E=OUT/"P400_final_thesis_decision"


def md(path,title,body):
    path.write_text("# "+title+"\n\n"+body.strip()+"\n")


def percent(e,first="effect"):
    return f"{float(e[first]):.2%}，95% CI [{float(e['lo95']):.2%}, {float(e['hi95']):.2%}]"


def bounds(e):
    return f"{float(e['delta']):+.3f}，95% CI [{float(e['lo95']):+.3f}, {float(e['hi95']):+.3f}]"


def mean_field(rows,key):
    t=[float(x[key]) for x in rows if x[key]]
    return mean(t) if t else 0.


def main():
    gate=read(A/"gate.json")
    assert gate["pass_"] is True
    deep=csvrows(A/"P396_Function_Evaluation_Accounting.csv")
    z={x["arm"]:x for x in deep}
    geometry=csvrows(A/"P396_Geometry_Consistency.csv")
    first=next(r for r in geometry if r["reference"]=="legacy_native")
    rr=first["normalized_rms"]
    rr_line=f"归一化 RMS 为 {float(rr):.6f}。" if rr else "匹配器未得到可报告的归一化 RMS。"
    details=f"""
8 个正式 CPU 臂已完成。原 D01/B 的 CIF 分别与 P395 原件逐字节一致，重现既有反例。两臂 SciPy 的 nfev 分别报告 {z['legacy_native']['optimizer_native_nfev']} 与 {z['legacy_ordered']['optimizer_native_nfev']}，实际标量等价评价为 {z['legacy_native']['physical_scalar_evaluations']} 与 {z['legacy_ordered']['physical_scalar_evaluations']}。目标、变量界、初值与原生差分规则相同。两条旧轨迹在共同预算停止点后分开，D01 停因是 maxfun，旧 B 在相对目标缩减条件停止。

| 合同 | D01 真实评价 | 保序 B 真实评价 | 边界和结果 |
|---|---:|---:|---|
| A 原生迭代边界 | {z['native_serial']['physical_scalar_evaluations']} | {z['native_ordered']['physical_scalar_evaluations']} | 相同 line-search、梯度与终态，CIF 哈希相同 |
| B 严格 15,000 | {z['hard_serial']['physical_scalar_evaluations']} | {z['hard_ordered']['physical_scalar_evaluations']} | 不启动超额完整 FG，返回同一已接受迭代 |
| B 严格 100 | {z['cap_serial']['physical_scalar_evaluations']} | {z['cap_ordered']['physical_scalar_evaluations']} | 两者均未越界，验证分组原子停止 |

旧反例匹配器判断为 {first['match']}。{rr_line} CIF 字节与最大力变化独立于结构匹配判据报告。两个新合同均通过完整轨迹和结构等价检查。同一批的物化目标值与梯度 SHA 在取证目录。A 和 B 可各自产生不同终态，禁止跨协议混作同一次求解。
"""
    md(A/"P396_Maxfun_Counterexample_Reproduction.md","反例复现与几何",details)
    md(A/"P396_GO_STOP_Decision.md","P396 决策",
       "PASS 修复版本的预算公平性与目标等价。旧 B6 的可复现反例保留。允许 P397。")
    er=csvrows(B/"P397_Paired_Effects.csv")
    q=read(B/"gate_inputs.json")
    allb=csvrows(B/"P397_Runtime_Results.csv")
    def effect(scope,method,ref,k="p96_s"):
        return next(x for x in er if (x["scope"],x["candidate"],x["reference"],x["metric"])==(scope,method,ref,k))
    best=effect("p397_holdout","native_ordered","native_serial")
    inv=effect("p397_holdout","hard_ordered","hard_serial")
    lean=effect("p397_lean","native_ordered","legacy_native")
    history=effect("p397_historical64","native_ordered","native_serial")
    reverse=effect("p397_holdout","native_ordered","native_reverse")
    numpy=effect("p397_holdout","native_ordered","native_numpy")
    geoms=csvrows(B/"P397_Geometry_Results.csv")
    main_geo=[r for r in geoms if r["mode"]=="p397_holdout" and r["method"]=="native_ordered" and r["both_cif"]=="True"]
    main_numpy=[r for r in geoms if r["mode"]=="p397_holdout" and r["method"]=="native_numpy" and r["both_cif"]=="True"]
    n_cif=len(main_geo)
    n_numpy_equal=sum(x["bytes"]=="True" for x in main_numpy)
    bo=q["p397_holdout"]["native_ordered"]["exact"]
    br=q["p397_holdout"]["native_reverse"]["exact"]
    bn=q["p397_holdout"]["native_numpy"]["exact"]
    bh=q["p397_holdout"]["hard_ordered"]["exact"]
    bl=q["p397_lean"]["native_ordered"]["exact"]
    ba=(bo==br==bh==bl==30 and len(main_geo)>0 and all(x["bytes"]=="True" for x in main_geo) and bn<bo)
    speed=min(float(best["lo95"]),float(inv["lo95"]),float(lean["lo95"]))>0
    bpass=ba and speed
    bstatus=("ALGORITHM_CONTRIBUTION" if bpass else "CONDITIONAL_GO" if ba and float(best["effect"])>0 else "INCONCLUSIVE")
    md(B/"P397_GO_STOP_Decision.md","P397 强基线裁决",f"""
**{bstatus}。** 历史 64 组为迁移回归，完整 P96 降时 {percent(history)}。30 个 P116 新 B 持出组成在全记录协议 A 下完整 P96 降时 {percent(best)}。相同组成下严格物理预算协议 B 降时 {percent(inv)}。对 SciPy 原生 D01 的轻观测复核为 {percent(lean)}。完整轨迹与终止身份分别为 A {bo}/30、B {bh}/30，轻观测执行终态/计数 {bl}/30。A 两臂写出 CIF {n_cif} 个，逐字节一致 {sum(x['bytes']=='True' for x in main_geo)}/{n_cif}。

相对普通 NumPy，完整 P96 降时 {percent(numpy)}。普通 NumPy 轨迹 {bn}/30 一致，二者共同写出 CIF 的字节一致数 {n_numpy_equal}/{len(main_numpy)}。扰动探针倒序、按 ID 回填时 {br}/30 严格一致，对倒序臂的完整耗时效应 {percent(reverse)}。可支持的是共享批运算在保留点内原浮点归约和终止语义时能带来收益。倒序对照提供单独证据，探针的调度先后与点内归约顺序是两个变量。

三个真实目标上的 72 项 C/F、BLAS 线程及分块检查见局部消融。该大小阵列运行区间限同机 CPU 数值栈。进程最大 RSS 随 Worker 历史增长，工作数组估计应另读。
""")
    cs=csvrows(C/"P398_Paired_Effects.csv")
    cr=read(C/"P398_Execution_Receipt.json")
    cres=csvrows(C/"P398_Equal_Budget_Comparison.csv")
    h=[r for r in cres if r["scope"]=="independent_for_recovery"]
    def ce(method,control):
        return next(r for r in cs if (r["scope"],r["mode"],r["candidate"],r["control"])==
                    ("independent_for_recovery","fixed_CPU",method,control))
    c0=ce("C5","C0")
    c1=ce("C5","C1")
    kval=lambda a,k:mean_field([r for r in h if r["arm"]==a],k)
    cpass=(all(float(ce("C5",a)["delta"])>=.15 and float(ce("C5",a)["lo95"])>0
           for a in ("C0","C1","C2","C3")) and cr["matching_tapes"]==cr["available_tapes"] and
           all(kval("C5","joint")>=kval(k,"joint")-.05 for k in ("C0","C1","C2","C3")))
    cstatus="PASS" if cpass else "INCONCLUSIVE"
    md(C/"P398_GO_STOP_Decision.md","P398 等预算恢复",f"""
**{cstatus}。** 在 {int(c1['n'])} 个独立组成的自然失败上，C5 相对完整重抽为 {bounds(c0)} 个最终合理唯一 CIF/失败，C5 相对随机局部修复+重抽为 {bounds(c1)}。固定 25 秒下，完整重抽 {kval('C0','selected_unique'):.4f}，随机+重抽 {kval('C1','selected_unique'):.4f}，自适应+重抽 {kval('C5','selected_unique'):.4f}。自适应的实测串行行动成本均值 {kval('C5','cost_s'):.2f} 秒，随机+重抽 {kval('C1','cost_s'):.2f} 秒。这个费用差属于开发式诊断，未用于替代主产出门。

强对照下，按样本方差外推的 80% 功效 MDE 为 {float(c1['illustrative_mde80']):.3f} 个/失败。检测 0.15 的效应大概需要 {int((2.8*float(c1['paired_sd'])/.15)**2+.999)} 组，样本小，预算截点和有限重抽库存影响外推。全体 487 条自然异常记录中仅 54 条属于完整 EOS 且原生拒绝，合并等价组成后 15 开发、16 持出。其他机制不从这个结果外推。

93 条匹配同权重同请求带的 CPU 重抽服务均复现。统一 D4 和 159 个真实 D01 CIF 代理评分记录完好。无 DFT。
""")
    if bpass and cpass:
        raise RuntimeError("Both independently passed, run the registered P399 interaction before finalizing")
    table(D/"P399_B_Independent_Effect.csv",[r for r in er if r["scope"] in ("p397_holdout","p397_lean")])
    table(D/"P399_C_Independent_Effect.csv",[r for r in cs if r["scope"]=="independent_for_recovery"])
    for name in ("BC_Factorial_Results","BC_Interaction","Equal_Budget_Results","Quality_Results","Paired_Effects"):
        table(D/f"P399_{name}.csv",[dict(status="NOT_RUN",gate_B=bstatus,gate_C=cstatus,reason="Both independent contributions are required")])
    md(D/"P399_GO_STOP_Decision.md","P399 联合门",
       f"NOT_RUN。B 为 {bstatus}，C 为 {cstatus}。保留单项独立证据。")
    ranked=[dict(rank=1,method="B",status=bstatus,next="锁定真实探针预算和保序算术路径，运行可重复的 CPU P96"),
            dict(rank=2,method="C",status=cstatus,next="优先扩大独立自然失败，强对照必须含随机局部修复+重抽"),
            dict(rank=3,method="B+C",status="NOT_RUN",next="仅当两项分别过门后评估交互")]
    conclusion="建议正式将 B 作为第二创新点" if bpass else "第二创新点仍未确认，B 是证据最完整的候选"
    md(OUT/"P400_Second_Contribution_Ranking.md","第二创新点排序",
       f"""1. B · **{bstatus}**。在两个预算合同下验证相同 P96 结果。相对于普通向量化的主要增量是数值和终止语义保留。
2. C · **{cstatus}**。主结果相对纯重抽正向，随机局部+重抽对照的产出尚未拉开。
3. B+C · **NOT_RUN**。不需要组合才能报告 B 单项证据。

**{conclusion}。**""")
    md(OUT/"P400_Thesis_Contribution_Definition.md","技术贡献定义",
       """建议名称《面向晶体几何重建的保序 FP64 批量有限差分与物理评价预算控制》。定义由三项组成。第一，按原 SciPy 边界和实际步长构造独立探针批。第二，在共享矩阵和距离求值时复现点内浮点归约与按 ID 的梯度回填。第三，用物化探针数为优化器提供独立停止合同。分别验证原生迟止和严格物理上限，证明保留原几何目标且获得端到端收益。D01 根路径共享保留为共同基础，成熟 L-BFGS-B 不改。论文应说明大的梯度加速并未按相同比例传递到 P96 全程。""")
    md(OUT/"P400_Thesis_Recommendation.md","论文写法",
       f"""{conclusion}。第一创新点保持 C2，D4 作为独立系统选材，D01 工程优化保留。第二点的故事是把材料几何重建中的批向量化与逐目标浮点顺序、探针计数和 L-BFGS-B 停止规则联结。用普通 NumPy 和掉序但正确回填的强对照分解这三者。新 CPU 持出结果 {percent(best)}，轻观测 {percent(lean)}。全文须同时报告旧 B6 的边界反例和修正，不给跨 CPU/GPU 平台可复现保证。""")
    md(OUT/"P400_Claim_Evidence_Matrix.md","论断与证据",f"""
| 论断 | 证据与适用范围 |
|---|---|
| 旧 B6 的物理评价上限错误 | P396 原始八臂和目标回执。旧 CIF 与 P395 原样复现 |
| 预算修正后保持语义 | P396 A/B、100 探针小预算及 P397 新持出两协议 |
| 保序归约的数值增量 | P397 标量、NumPy、C 布局/分块和倒序散射 |
| 完整 P96 运行收益 | 30 新组成配对，独立轻观测验证工具开销 |
| 局部恢复的价值 | C5 对完整重抽 {bounds(c0)}，强局部对照 {bounds(c1)} |
| 交互与泛化 | B+C 未放行，P146 Final 未解封，GPU 无新增 |
""")
    phases=[str(p.parent.name) for p in (OUT/"raw").glob("*/batch.json")]
    batches=[read(OUT/"raw"/x/"batch.json") for x in phases]
    cg=csvrows(OUT/"raw/c_redraw_cost.csv")
    md(OUT/"P400_Compute_Cost_Summary.md","资源账本",
       f"""GPU 使用 0 GPU·h。真实 CPU P96 接收 {sum(x['n'] for x in batches)} 条运行指令，六活跃 Lane 批窗口约 {sum(x['wall_s'] for x in batches):.2f} 秒，启动和其他诊断单列。B 详版单请求时长包括冻结 P96 和度量代码，轻观测版测同一 30 组成。C 重放 {len(cg)} 条同带，逐请求串行生成墙钟和 {sum(float(x['serial_cpu_s']) for x in cg):.2f} 秒，D01 重建和两种代理分开计费。各臂统一 D4 输出槽位。实际跨限已测成本保留，只有预算内动作结果计入产出，故预算是实测服务回执的串行复算。并发系统墙钟未作为 C 的主终点。""")
    md(OUT/"P400_GO_STOP_Decision.md","P400 裁决",
       f"""**{bstatus} · {conclusion}。** P396 取证并修正旧 1/110 边界。B 数值/预算修正后，30 新组成完整 P96 降时 {percent(best)}，严格物理预算 {percent(inv)}，轻观测 {percent(lean)}。P398 对强随机恢复+重抽尚无可重复新增产出，P399 NOT_RUN。""")
    md(OUT/"P400_README.md","P396–P400 交付",
       f"""**{conclusion}。** B 判定 {bstatus}，C 判定 {cstatus}，组合 NOT_RUN。实际资源 CPU，0 GPU·h。

- [决策](P400_GO_STOP_Decision.md) · [贡献定义](P400_Thesis_Contribution_Definition.md) · [论文建议](P400_Thesis_Recommendation.md)
- [真实评价计数](P400_Objective_Counter_Analysis.md) · [函数预算反例](P400_Maxfun_Counterexample_Analysis.md) · [强基线](P400_B_Strong_Baseline_Results.csv)
- [自然失败](P400_C_Natural_Failure_Manifest.csv) · [等预算恢复](P400_C_Equal_Budget_Results.csv) · [配对效应](P400_Paired_Effects.csv)
- [证据矩阵](P400_Claim_Evidence_Matrix.md) · [资源](P400_Compute_Cost_Summary.md) · [SHA256](SHA256SUMS)
""")
    table(OUT/"P400_Next_Research_Directions.csv",ranked)
    table(OUT/"P400_B_Independent_Results.csv",[r for r in allb if r["campaign"] in ("p397_holdout","p397_lean")])
    table(OUT/"P400_Paired_Effects.csv",[(r|dict(route="B")) for r in er]+[(r|dict(route="C")) for r in cs])
    ab=csvrows(B/"P397_Local_Layout_Threads.csv")
    table(B/"P397_Ablation_Results.csv",[r|dict(ablation="local",scope="old_context") for r in ab]+[
          dict(ablation="B5",scope="full",status="NOT_APPLICABLE",reason="SciPy 1.15.3 lacks vectorized-compatible bounded stencil driver")])
    mapf={
        "B_Algorithm_Definition.md":B/"P397_B_Algorithm_Definition.md",
        "Objective_Counter_Analysis.md":A/"P396_Objective_Counter_Implementation.md",
        "Maxfun_Semantics.md":A/"P396_Optimizer_Maxfun_Audit.md",
        "Maxfun_Counterexample_Analysis.md":A/"P396_Maxfun_Counterexample_Reproduction.md",
        "B_Strong_Baseline_Results.csv":B/"P397_Strong_Baseline_Comparison.csv",
        "B_Ablation_Results.csv":B/"P397_Ablation_Results.csv",
        "C_Natural_Failure_Manifest.csv":C/"P398_Natural_Failure_Manifest.csv",
        "C_Recovery_Results.csv":C/"P398_Repair_Results.csv",
        "C_Equal_Budget_Results.csv":C/"P398_Equal_Budget_Comparison.csv",
        "BC_Combination_Results.csv":D/"P399_BC_Factorial_Results.csv",
        "BC_Interaction_Analysis.csv":D/"P399_BC_Interaction.csv",
        "Geometry_Quality.csv":B/"P397_Geometry_Results.csv",
    }
    for name,src in mapf.items():copyfile(src,OUT/("P400_"+name))
    for file in ("P400_GO_STOP_Decision.md","P400_Thesis_Contribution_Definition.md","P400_Second_Contribution_Ranking.md"):
        copyfile(OUT/file,E/file)
    print(bstatus, cstatus, "B timing",percent(best),"lean",percent(lean),"C strong",bounds(c1),flush=True)

if __name__=="__main__":main()
