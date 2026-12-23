"""Generate all final artifacts, keeping the historical and new cohorts distinct."""
from collections import Counter
from pathlib import Path
from shutil import copyfile
from statistics import median
from study import R,H,Q,A,B,C,D,E,jd,rows,out,md,sh
from report351 import show,pct

def cost():
    data=[]
    for p in sorted((R/"logs").glob("*.resources.txt")):
        m={}
        for line in p.read_text().splitlines():
            if ": " in line:
                k,v=line.strip().split(": ",1);m[k]=v
        if not m:continue
        data.append((p.name.split(".resources",1)[0],m.get("Elapsed (wall clock) time (h:mm:ss or m:ss)",""),
               m.get("User time (seconds)","0"),m.get("System time (seconds)","0"),
               m.get("Maximum resident set size (kbytes)",""),m.get("Exit status","")))
    total=sum(float(x[2])+float(x[3]) for x in data)
    s="| 任务 | wall | CPU user s | CPU sys s | 峰值 KiB | 退出 |\n|---|---:|---:|---:|---:|---:|\n"
    s+="\n".join("| "+" | ".join(x)+" |" for x in data)
    return total,s
def next20():
    q=[
    ("单轴差分到 SIMD 的可执行 FP 合同","独立 CPU ISA、SciPy/BLAS 组合和 libm 都通过位级对照"),
    ("耗时敏感的 Gram 工作区布局","优化器长轨迹实测矩阵内存流量，有超出普通向量化的执行计划才考虑"),
    ("无重排的跨规模核选择","在静态 shape 预算与 CPU 动态缓存下验证原逐位输出"),
    ("预算感知的同物化 F 联合协议","冻结 maxfun=15000 接近边界时，比较 SciPy 两种调用模式和受控退出"),
    ("线搜索事件的整数审计","保存明确 FG/NEW_X 事件和输入，无需改变优化器判断"),
    ("位级目标低位变化的端点敏感性","自然扰动配对，区分 f 低位、g 和结构状态"),
    ("残差支撑对周期基变换的下界","检验周期商图稠密与切换参数化保持盒之间的矛盾"),
    ("硬分支位置的跨结构稳定性","实际梯度轨迹分层复验证书，区别 P347 单段事件根"),
    ("局部目标非光滑边界的可证规模效应","测不同非键 cutoff 分层，并保留原参数"),
    ("原生数组写出的位级可审计转码","整数像移及浮点值联合签名，有可移植 CV 再试"),
    ("点级证书对真实最终结构的覆盖","预定义局部到端点的充分条件及反例"),
    ("皮尔逊之外的几何对应敏感度","组成相同的轨迹映射质量和失败度量必须独立认证"),
    ("原位作用边靠近退化的差分稳定性","不靠普通尺度步长选取，先测真实尾部可辨识性"),
    ("GFN 原生二进制匹配的剖析符号","能取得同配置源码或实验阶段计时才能开始"),
    ("局部 Cholesky 轨迹的周期规约容错","比对原始盒与 L0 回放，保留同实际原点"),
    ("Stage2 数值日志压缩而保持反向通信可重放","不改变模型状态；需超过普通 gzip 的端点审计"),
    ("生成候选难度与求解失败联合的成本效应","必须包含全量早期失败和实际超时，不行使新阈值"),
    ("能量函数与验收几何的跨后端证据校准","只启动可独立势评价，两类目标不混用"),
    ("按结构族估计可复现加速的统计外推","新运行中校准层权重和三臂配对的可移植性"),
    ("异常构建上下文的 CPU 可复现单例化","分类导入与 native 缓存，对照不共享状态的入场"),
    ]
    out(E/"P352_Next_20_Directions_Registry.csv",[dict(id=f"Q{i:02d}",proposal=n,cpu_entry_gate=k,status="DESIGN_ONLY",overlap_not_ruled_out=True) for i,(n,k) in enumerate(q,1)])
def main():
    FILES=[
      (A,"P348_Stage2_Objective_Mathematics.md","P352_Stage2_Objective_Mathematics.md"),
      (A,"P348_Optimization_Variables.csv","P352_Optimization_Variable_Manifest.csv"),
      (A,"P348_Residual_Definition.csv","P352_Residual_Definition.csv"),
      (B,"P349_Jacobian_Sparsity.md","P352_Jacobian_Sparsity_Analysis.md"),
      (B,"P349_Conflict_Graph.csv","P352_Conflict_Graph.csv"),
      (B,"P349_Coloring_Results.csv","P352_Graph_Coloring_Results.csv"),
      (C,"P350_Analytic_Jacobian_Results.csv","P352_Analytic_Jacobian_Results.csv"),
      (C,"P350_Autodiff_Results.csv","P352_Autodiff_Results.csv"),
      (C,"P350_Vectorized_FD_Results.csv","P352_Vectorized_FD_Results.csv"),
      (C,"P350_Hybrid_Differentiation_Results.csv","P352_Hybrid_Differentiation_Results.csv"),
      (C,"P350_Gradient_Accuracy.csv","P352_Gradient_Accuracy.csv"),
      (D,"P351_Objective_Evaluation_Count.csv","P352_Objective_Evaluation_Count.csv"),
      (D,"P351_Convergence_Results.csv","P352_LBFGSB_Convergence_Results.csv"),
      (D,"P351_Geometry_Comparison.csv","P352_Geometry_Quality.csv"),
      (D,"P351_Full_P96_Runtime.csv","P352_Full_P96_Runtime.csv"),
      (D,"P351_Paired_Effects.csv","P352_Paired_Effects.csv")]
    for base,i,j in FILES:
        if i.endswith(".md"):
            t=(base/i).read_text()
            if base==B:t=t.replace("](P349_","](../P349_jacobian_sparsity_analysis/P349_")
            md(E/j,t)
        else:copyfile(base/i,E/j)
    score=rows(D/"P351_Paired_Effects.csv")
    quality={r["arm"]:r for r in rows(D/"P351_Quality_Summary.csv")}
    grad={r["arm"]:r for r in rows(C/"P350_Method_Summary.csv")}
    eq=rows(D/"P351_Objective_Evaluation_Count.csv")
    keys={(a,b,m):r for r in score for a,b,m in [(r["candidate"],r["control"],r["endpoint"])] if r["group"]=="all"}
    x=keys["B6","B1","wall_s"];s=keys["B6","B1","stage2_wall_s"];u=keys["B6","B2","wall_s"];v=keys["B6","B9","wall_s"]
    b6=quality["B6"]
    n=int(x["n"])
    no=sum(v["within_actual_f_budget"]=="False" for v in eq)
    totalF={a:sum(int(x["F_logical"] or 0) for x in eq if x["arm"]==a) for a in ("B1","B6")}
    actual=dict()
    for rr in eq:
        if rr["arm"] in ("B1","B6"):
            actual.setdefault(rr["case_id"],{})[rr["arm"]]=rr["F_logical"]
    equal_f=sum(all_.get("B1")==all_.get("B6") for all_ in actual.values())
    m=grad["compiled_order_batch"];z=grad["D01_forward"]
    trace=rows(C/"P350_Adaptive_Stage2_Convergence.csv")
    path=R/"manifests/reserved64.json"
    held=jd(path)
    run=jd(R/"manifests/p351_run_lock.json")["roster"]
    assert len(held)==64 and sh(path)==sh(Q/"manifests/independent_roster_from_P342.json")
    for k in ("graph_sha","input_sha","e2"):
        assert not {r[k] for r in held if r[k]}&{r[k] for r in run if r[k]}
    out(E/"P352_Independent_Confirmation.csv",[dict(planned=64,executed=0,status="NOT_RUN_P351_NOVELTY_GATE",identity_sha256=sh(path),
        checked="P342 and P347 archival roster match, absent P342/P347 independent outcomes and disjoint current identities",
        note="P146 Final not read; no additional authorization requested given negative independent mechanism verdict")])
    next20()
    now,tab=cost()
    md(E/"P352_Compute_Cost_Summary.md",f"""
# 计算记录

本次阶段记录的 CPU user+system 合计约 {now/3600:.3f} CPU·h。GPU **0 GPU·h**。没有数据跨 CPU/GPU，也未下载势或权重。CPU 编译选项和实测时间一并归档。包含启动、运行和关闭。并行批段墙钟不相加。P351 peaks 的 RSS 为每 worker 高水位；局部 batch 数组尺寸估算不等于 RSS。36 个验证点和 18 个结构分开，不能膨胀为独立样本。

{tab}

[环境](../logs/host_cpu.txt) · [编译](../logs/p350_compile_c.log) · [事件](../logs/run_incidents.md)
""")
    md(E/"P352_Literature_Novelty_Audit.md","""
# 相关算法与重复性

公开文献和本地源码核对日期 2026-12-08。稀疏 Jacobian 压缩在列不同行重叠时成立。本地实际冲突图全完备。 [Coleman 与 Moré](https://doi.org/10.1137/0604041)

自动微分、VJP 和反向传播已有成熟理论。历史 P6 已实现这一目标的 analytic 与 Torch AD，因此仅复用完整优化的公平强对照。 [Baydin 等](https://jmlr.org/papers/v18/17-468.html)

批次运行有序矩阵、各 lane 标量累加和同一 SciPy 原生步长可以减少 CPU 调度与循环开销。P337 D05 小测已有批 Gram 路径、D02 已有有序 C 步。当前给出了合成的实际 P96 证据，成熟批处理仍覆盖核心。L-BFGS-B 与现用源码都构成方法边界。 [Byrd 等](https://doi.org/10.1137/0916069) · [SciPy 1.15.3](https://github.com/scipy/scipy/blob/v1.15.3/scipy/optimize/_numdiff.py) · [浮点累加](https://doi.org/10.1137/0914050)

P347 Euler 依赖均匀 metric 齐次性省一轴，本轮仍计算每轴，没有复跑该机制。GFN 拓扑参数仍不会取代数值几何目标。 [SLICES 原文](https://www.nature.com/articles/s41467-023-42870-7)
""")
    md(E/"P352_Claim_Evidence_Matrix.md",f"""
# 可写结论与边界

| 命题 | 数据 | 限定 |
|---|---|---|
| 18/18 冲突图是完全图 | [P349](P352_Jacobian_Sparsity_Analysis.md) | 保守数学支撑；不等于每处的数值 Jacobian 没有零 |
| 有序批减轻梯度开销 | [36 个状态](P352_Vectorized_FD_Results.csv) | B6 相对 D01 局部单梯度中位 {float(m['median_instrumented_ms']):.3f} ms 对 {float(z['median_instrumented_ms']):.3f} ms |
| 批数值 F 仍全算 | [物化计数](P352_Objective_Evaluation_Count.csv) | {equal_f}/{n} 请求和 D01 一致，接口联合调用不能当作一次扰动 |
| 真实整条 P96 的加速及边界 | [P351](P352_Paired_Effects.csv) | {n} 个开发请求，B6/D01 的累计降时 {show(x)}，不能外推 P146 或系统总时间 |
| 结构和状态复现 | [质量](P352_Geometry_Quality.csv) | B6 固定 matcher 对称等同 {b6["CIF"]}/{b6["has_endpoint"]}，CIF SHA 与力诊断另外保留，未做 DFT |
| 无可确认独立第二点 | [最终裁决](P352_GO_STOP_Decision.md) | 成熟向量化，即使测得正向仍为工程 |
""")
    md(E/"P352_Second_Contribution_Ranking.md",f"""
# 第二贡献候选顺序

1. B6 有序批差分，数学目标和浮点轨迹维持的工程价值最强，依靠成熟批处理与有序累加。未达到独立机制门。
2. B4 原目标解析 J，导数更准确，使用已有链式求导和 P6 同类机制，全程结构须看质量表。
3. B5 CPU AD，历史 P6 已覆盖成熟方法，端点结构不视为自动等价。
4. B7 混合，真实 F 静态项不改变但按多个子目标评价，尚无稳健的独立性和全程优势。
5. 分色差分，18/18 完图停止。
""")
    md(E/"P352_Thesis_Recommendation.md","""
# 论文建议

C2 保持第一项核心算法，D4 作为系统选择模块，D01 保持冻结的工程定位。P351 有序批方案可写在“数值等价与重建执行优化”小节，强调沿用 SciPy 盒、原收敛和物化 F。并列原有 D01/P6、公平时耗区间和每个核版本，报告局部与全程两种收益。独立第二贡献暂不从这批方法中选取。
""")
    md(E/"P352_GO_STOP_Decision.md",f"""
# P352 裁决

**SECOND_CONTRIBUTION_NOT_FOUND。** B6 有序批次相对 D01 的 Stage2 累计降时 {show(s)}，完整 P96 降时 {show(x)}。对应 P6 稠密路径降时 {show(u)}。P6 强解析对照的完整耗时方向为 {show(v)}，其同原生结构等价 {quality['B9']['CIF']}/{quality['B9']['has_endpoint']}，因此速度证据必须按质量一起看。B6 测得 {b6["same_sha"]}/{n} 请求 CIF 身份保持，严格原生一致 {b6["strict"]}/{n}，其实际 F {totalF['B6']:,} 对 {totalF['B1']:,} 次。所有有实际求解记录的逻辑 F 超过 maxfun=15000 的条数为 {no}。

真实 C 批次带来的收益与成熟向量化和有序归约叠加相符，禁止包装为独立算法。64 条未使用请求身份以及相交检查已经核实。P352 未执行任何确认请求。冻结第一点 C2、工程 D01、系统 D4。 [P351](../P351_lbfgsb_integration/P351_GO_STOP_Decision.md) · [论文](P352_Thesis_Recommendation.md)
""")
    md(E/"P352_README.md",f"""
# P348–P352 · 结构感知求导与完整 P96

**本轮形成可复现的工程优化，第二创新点未放行。** 数学审计覆盖 18 个实际 Stage2 实例、3,547 个残差槽和 656 个变量实例。真实冲突图全部完全，着色无法减少扰动。

有序 FP64 批接口在 36/36 个梯度点逐位复现原生 stencil。12 条开发请求、8 个实际臂，共 96 次完整 P96。B6 相对 D01 的 Stage2 降时 **{show(s)}**，P96 全程降时 **{show(x)}**，同一结构的物化 F 没有被优化器接口计数掩盖。B6 共 {b6["CIF"]}/{b6["has_endpoint"]} 对称结构匹配，{b6["same_sha"]}/{n} 个请求 CIF 身份一致（含无 CIF 分支）。GPU **0 GPU·h**，64 条独立确认未运行。

- [最终裁决](P352_GO_STOP_Decision.md) · [整段效果](P352_Paired_Effects.csv) · [几何护栏](P352_Geometry_Quality.csv)
- [解析和自动微分](P352_Gradient_Accuracy.csv) · [结构证明](P352_Jacobian_Sparsity_Analysis.md) · [物化 F](P352_Objective_Evaluation_Count.csv)
- [成本](P352_Compute_Cost_Summary.md) · [论文定位](P352_Thesis_Recommendation.md) · [SHA256](SHA256SUMS)
""")
    print("P352",x,s,quality["B6"],totalF,flush=True)
if __name__=="__main__":main()
