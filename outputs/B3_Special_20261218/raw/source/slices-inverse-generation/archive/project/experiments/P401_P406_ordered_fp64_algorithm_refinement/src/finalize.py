"""Assemble P406 from the audited receipt tables, with any gated rows explicit."""
from collections import Counter
from pathlib import Path
from shutil import copyfile
from p400_common import OUT,EX,csvrows,read,table
from analyze import dirs

def write(n,f,s):
    p=dirs[n]/f"P{n}_{f}.md"
    p.write_text(s.strip()+"\n")

def pct(x):
    return f"{100*x:.2f}%"

def effect(e):
    return f"{pct(e['effect'])} [{pct(e['lo'])}, {pct(e['hi'])}]"

def lookup(g,*,method,reference,protocol="native",metric="end_s"):
    return next((e for e in g if e["candidate"]==protocol+"_"+method and e["reference"]==protocol+"_"+reference
                 and e.get("protocol",protocol)==protocol and e["stratum"]=="all" and e["metric"]==metric),None)

def rollup(f,rows):
    table(dirs[406]/f"P406_{f}.csv",rows)

def main():
    a=read(OUT/"manifests/p402_gate.json")
    b=read(OUT/"manifests/p403_gate.json")
    m=read(OUT/"manifests/p404_gate.json")
    c=read(OUT/"manifests/p405_summary.json")
    devn=len(read(OUT/"manifests/development.json"))
    n=len(read(OUT/"manifests/independent.json"))
    ma=[(x,effect(lookup(m["timings"],method=x,reference="ordered"))) for x in ("m512","m2048")]
    ar={x["arm"]:x for x in a["summaries"]}
    adv="、".join(f"{k} {v}" for k,v in ma)
    order_gate="PASS" if a["passed"] else "FAIL"
    ctrl_gate="PASS" if b["passed"] else "FAIL"
    adapt_statement=f"选中 {m['selected']}" if m["selected"] else "自适应批量未达到端到端放行门槛，B5 标为 NOT_RUN"
    lines=[]
    stats={s["arm"]:s for s in c["summaries"]}
    variants=["serial","numpy","unordered","original","ordered"]
    if m["selected"]:variants.append(m["selected"])
    labels={x:f"B{i}" for i,x in enumerate(variants)}
    keys=list(b["counts"])
    for mode in ("native","hard"):
        for method in variants:
            st=stats[mode+"_"+method]
            label=labels[method]
            compare=lookup(c["timings"],method=method,reference="serial",protocol=mode)
            time=effect(compare) if compare else "基准"
            lines.append(f"| {mode} | {label} | {st['exact_trace']}/{st['solved']} | "
                         f"{st['exact_cif']}/{st['both_cif']} | {st['structural_matches']}/{st['both_cif']} | "
                         f"{st['success']}/{st['n']} | {st['p50_s']:.3f} / {st['p95_s']:.3f} | {time} |")
    table_md="| 协议 | 实验臂 | 逐位求解轨迹 | CIF 字节 | 结构匹配 | 成功/请求 | P50/P95 秒 | 相对串行降时及 95% CI |\n|---|---|---:|---:|---:|---:|---:|---:|\n"+"\n".join(lines)
    base_ok=all(stats[x+"_original"]["exact_trace"]==stats[x+"_original"]["solved"] and
                stats[x+"_original"]["success"]==stats[x+"_serial"]["success"] and
                stats[x+"_original"]["exact_cif"]==stats[x+"_original"]["both_cif"]
                for x in ("native","hard"))
    effects=lookup(c["timings"],method="ordered",reference="original")
    save_b4=base_ok and effects["effect"]>=.02 and effects["lo"]>0 and all(
        stats[x+"_ordered"]["exact_trace"]==stats[x+"_ordered"]["solved"] and
        stats[x+"_ordered"]["exact_cif"]==stats[x+"_ordered"]["both_cif"] and
        stats[x+"_ordered"]["success"]==stats[x+"_original"]["success"] for x in ("native","hard"))
    variant="B4（完善版全批）" if save_b4 else "B3（P400 原始保序内核与全批配置）"
    if m["selected"]:
        adaptive=m["selected"]
        e=lookup(c["timings"],method=adaptive,reference="original")
        e_b=lookup(c["timings"],method=adaptive,reference="original",protocol="hard")
        guard=all(stats[z+"_"+adaptive]["exact_trace"]==stats[z+"_original"]["solved"] and
            stats[z+"_"+adaptive]["success"]==stats[z+"_original"]["success"] and
            stats[z+"_"+adaptive]["exact_cif"]==stats[z+"_original"]["both_cif"] for z in ("native","hard"))
        adaptive_wins=e["effect"]>=.02 and e["lo"]>0 and guard
        if adaptive_wins:
            variant=f"B5（保序内核与 {adaptive[1:]} KiB 工作数组约束）"
        adapt_statement=(f"{adaptive} 通过开发门进入独立验证。相对 B3 的降时 A 为 {effect(e)}，B 为 {effect(e_b)}。"
                         + ("数值护栏与独立主终点过门。" if adaptive_wins else "未通过独立增益门，保留为选配。"))
    decision="GO" if base_ok and a["passed"] and b["passed"] else "INCONCLUSIVE"
    original_a=effect(lookup(c["timings"],method="original",reference="serial"))
    original_b=effect(lookup(c["timings"],method="original",reference="serial",protocol="hard"))
    numpy_a=effect(lookup(c["timings"],method="original",reference="numpy"))
    wcount="；".join(f"{arm} {b['counts'][arm][0]} 次" for arm in keys)
    write(402,"GO_STOP_Decision",f"""# P402 {order_gate}

{devn} 组成；有优化轨迹的 D01 请求 {ar['native_serial']['solved']} 个。R0/R3 与 R4 的严格场景 {a['ordered_scenario_n']} 组，目标 {a['ordered_objectives_exact']} 组逐位、梯度 {a['ordered_gradients_exact']} 组逐位。局部检查共 {a['scenario_n']} 个配置，区别项序、行序、回填、分块、矩阵 C/F 布局与线程。首个最小数值差异及接受点变化另见 [逐事件对照](P402_First_Solver_Divergence.csv)。

正式对比 CPU 线程固定为 1。2、4 线程配置由 threadpoolctl 在单物理核亲和性 worker 中核验结果，不作为多核性能加速证据。首次 micro 配置入口错误单独保留，修正后只运行该臂并附 [修复记录](../manifests/p402_instrumentation_correction.md)。未到达 Stage 2 的原始失败/退化状况进入完整 P96 分母，轨迹分母另列。
""")
    write(403,"GO_STOP_Decision",f"""# P403 {ctrl_gate}

真实 P400 witness 统一双臂复查。{wcount}。严格模式的 cap 按每次 Stage 2 调用生效。全部计数逐事件重放与原始结果核对。单元级补充覆盖预算差一、正好、非有限、向量内部部分异常、缓存、重试和故障释放。3 个独立真实子进程以故障退出验证日志。追加验证了缓存拒绝分类修正与后端异常持久日志。修正仅涉及记录，不重新定义求解。无原生生产求解进程恢复 SciPy 内部历史的声明。

[统计](P403_Strict_Budget_Results.csv) · [缓存诊断修复](P403_Cache_Classification_Regression.csv) · [恢复](P403_Recovery_Accounting.csv) · [失败](P403_Failure_Accounting.csv)
""")
    alloc=csvrows(dirs[404]/"P404_Allocator_Probe.csv")
    write(404,"GO_STOP_Decision",f"""# P404 {adapt_statement}

开发集使用固定 K=1/2/4/8/16/32、全批和 M=512/2048 KiB 两个内存目标。每条结果报告命名工作数组上界及复用进程历史 RSS。M=512/2048 的完整 P96 配对降时为 {adv}。可追踪内存共 {sum(bool(r.get('mode')) for r in alloc)} 行测量，见 [局部 allocator](P404_Allocator_Probe.csv)。NumPy domain 是采样时留存的 block 数，Python 域含测量程序。无法由 snapshot 推断累计分配次数，无法从命名数组推断进程总体内存下降。
""")
    write(405,"GO_STOP_Decision",f"""# P405 {decision}

独立确认共有 {n} 个组成。这些是固定 P116 历史请求中的新组成，针对 B 的开发完全持出。所有请求采用配对计时并纳入全样本分母。无 Stage 2 的请求不计入求解轨迹分母。

{table_md}

B0 串行 D01，B1 继承 P400 NumPy，B2 逆转同一 C 标量项折叠，B3 原始 C 保序核心，B4 改进控制及几何物化包装。各臂共享 D01、L-BFGS-B、FP64、阈值，A 与 B 分开。B3 相对 B1 在 A 的端到端差为 {numpy_a}，数值完整性另见表。B4 相对 B3 的 A 模式降时为 {effect(effects)}。论文首选 {variant}。{adapt_statement}。

构型证据来自 P96/CIF 与最终报告力，不延伸到 DFT 或独立物理质量的改善。运行环境共享，冷启动独立记账。主端到端测量含对称求解哈希和计数开销，各实现记录粒度仍有区别。历史 P400 的轻观测对照保留为性能交叉证据。
""")
    write(406,"Final_Algorithm_Definition",f"""# 求解语义保持的保序 FP64 批量有限差分与物理评价预算控制

Solver-Semantics-Preserving Ordered Batched FP64 Finite Differences with Physical Evaluation Budget Control.

最终默认采用 {variant}。保留三个组成。

1. 在每个物理目标 Lane 内保持原有 FP64 项表达式和确定的左折叠顺序，按批构造几何。
2. 按原坐标编号回填已求目标值，恢复原有界单边差分分量。批行调度、批次大小和目标内的归约顺序是不同变量。
3. 提供 A 原生停止与 B 严格物理预算两个显式协议。原子预留和失败结算使严格 B 不提交不完整梯度。持久日志是可选运行与恢复合同。

{adapt_statement}。论文默认方法不基于 RSS 节省主张。历史 D01 根路径保序为共同工程基座。第一创新点仍为 C2，D4 为候选选择模块。C、K2/MTP、M01、S01 保持原历史定位。
""")
    write(406,"Thesis_Contribution_Definition",f"""# 第二创新点定位

面向 SLICES/P96 的数值求解契约保持，并对照普通 NumPy 与反序归约验证差异。具体贡献是同时处理 lane 内浮点执行、扰动结果恢复与真实目标行数预算。已有的有限差分、FP64、批处理、可复现求和和 L-BFGS-B 各自沿用。

论文定稿采用 {variant}。可报告冻结 CPU 条件下的目标、梯度、接受轨迹、停止和 CIF 的不同层级一致性，以及完整 P96 的配对耗时变化。主实验使用 {n} 个新组成。P400 的 30 组成证据独立列出。跨 CPU 架构、不同软件、GPU 和其他优化目标均未验证。
""")
    write(406,"Thesis_Recommendation",f"""# 论文建议

先用 P400 预算反例解释两类停止契约，再用 P401 算术见证分开 NumPy 项级差异和 R2 的归约变化。P402 用完整轨迹说明误差何时可被吸收、何时传到决策。用 P405 表报告冻结环境下的收益，时间与终态分开。相对串行的 B3 完整 P96 降时，协议 A 为 {original_a}，协议 B 为 {original_b}。

结论 {decision}。默认 {variant}。普通 NumPy 与 B3 的速度对照同时保留，时间相近也不隐去。历史轻观测结果在另一组成队列，避免横向把两批方差直接合并。自适应和内存约束保留适用条件与实测数据。
""")
    write(406,"Claim_Evidence_Matrix",f"""# 结论与证据

| 拟写结论 | 数据和局限 |
|---|---|
| NumPy 项计算可先于归约产生差异，纯归约重排也可能损失一致性 | P401 d_fast_01 与 P402 初始点及完整事件。具体机制可复核，发生率限定于所测环境和数据 |
| 匹配的位级目标与梯度可导出相同优化轨迹 | 固定驱动/边界/计数时成立。P402 {a['ordered_gradients_exact']}/{a['ordered_scenario_n']} 个严格局部场景与 P405 完整求解 |
| 严格物理预算保持完整梯度 | P403 双臂自然 witness 与真实子进程故障；崩溃时在途块报告上下界 |
| 默认 B 完整 P96 加速 | {n} 新组成，协议 A {original_a}，B {original_b}。特定 CPU/软件版本，记录计量开销 |
| 自适应分块影响工作数组及耗时 | P404 命名数组、局部可追踪分配、全进程高水位分别报告 |
| 质量护栏 | CIF 字节、结构匹配、最终力分别报告；不据此推导材料性质变化或 DFT 验证 |
""")
    write(406,"Thesis_Chapter_4",f"""# 第四章 求解语义保持的晶体几何重建

## 4.1 背景与问题

SLICES 解码为周期图并经 P96 重建。Stage 2 在 GFN-FF 给出的目标几何约束下拟合格度量与周期 cocycle。L-BFGS-B 使用有界单边数值梯度，每次完整计算需要 d+1 个物理目标点。字典路径共享 D01 已经降低相同树路径的开销。进一步的计算批化仍须保持关键浮点操作，有限差分会把目标末位误差按步长倒数放大。原 P400 曾观察到联合 fun/jac 导致 SciPy 的外层回调数误作 maxfun，最终优化轨迹改变。

## 4.2 方法

共同目标的定义、变量构成和差分规则见 [数学定义](P406_Mathematical_Definition.md)。每个批行仍对应一条独立物理目标评价。按同一有界步长生成扰动，执行保持 Gram 和有效距离项顺序的 FP64 计算，再把值写回对应坐标。原生协议把物理评价计数置于 SciPy 原生 NEW_X 判定点。严格协议为 d+1 个点原子预留，对失败块按已知执行或上界计费。仅在已有完整梯度和合法返回状态时提交优化结果。证明和复杂度分别见 [一致性论证](P406_Correctness_Analysis.md) 与 [计算代价](P406_Complexity_Analysis.md)。

## 4.3 数值机制与实验

普通 NumPy 的 accumulate 本身按固定顺序，但数组幂可改变逐项数值。历史 d_fast_01 条件下，相同几何中间量经 NumPy 幂产生最多 1.4552e−11 的目标扰动差；约 1e−8 的步长将差异放大到约 1.46e−3 的梯度分量误差。新开发集 {devn} 组成的 {a['ordered_scenario_n']} 个保序局部场景中，{a['ordered_objectives_exact']} 个目标、{a['ordered_gradients_exact']} 个梯度比较逐位一致。反转批行并回填通过数值门。对目标内部反序折叠与普通 NumPy 的完整轨迹另报。有限差分误差的存在、线搜索分歧和最终构型不等价分别计量。

## 4.4 独立测试与预算

保持 {n} 个独立确认组成全分母，配对 bootstrap 20,000 次。历史和开发组成不用于本节参数选择。正式比较均采用同一目标、精度、差分和 CPU 合同。一次完整 P96 包括 Stage 2 及其他重建步骤。

{table_md}

协议 A 与 B 的真实费用与返回状态分别报告。[预算实证](../P403_physical_evaluation_budget/P403_Strict_Budget_Results.csv) 指出原生阈值检查可有延期超额，外部严格 cap 可以提前停在上一次已接受状态。相同协议内比较求解结果，跨协议不要求终态相同。

## 4.5 局限

{adapt_statement}。批处理的命名工作数组、Python/NumPy 追踪分配和进程高水位是不同口径。完整 P96 加速不能从单梯度时间推导。本文只主张 CPU 锁定环境的求解可复现性和计算收益。C2/D4 保持原固定设置，未开展新生成或物性优化。
""")
    write(406,"GO_STOP_Decision",f"""# P406 {decision}

采用 {variant} 作为冻结论文第二创新点。结论范围是 P96 Stage 2、冻结 CPU FP64 环境和既定评价预算。{adapt_statement}。B4 相对 B3 为 {effect(effects)}；若无可靠增益，控制器改进留作单独验证合同。C2 保持第一个创新点，D4 为系统选择模块。

B3：A 相对串行降时 {original_a}，B 相对串行降时 {original_b}。历史 P400 的轻观测结果为 14.04% [4.05%,21.98%]，独立显示。
""")
    write(406,"README",f"""# P401–P406 最终交付

**{decision}，{variant}。** 已使用 {devn} 个新开发组成和 {n} 个新独立确认组成。P402 {order_gate}，P403 {ctrl_gate}。{adapt_statement}。本轮 0 GPU·h。

- [P401 源码与机制](../P401_source_mechanism_audit/P401_B_Source_Audit.md) · [NumPy 调查](../P401_source_mechanism_audit/P401_NumPy_Divergence_Analysis.md)
- [P402 一致性验证](../P402_batch_order_numerical_consistency/P402_GO_STOP_Decision.md) · [P403 预算](../P403_physical_evaluation_budget/P403_GO_STOP_Decision.md) · [P404 内存](../P404_adaptive_batch_memory/P404_GO_STOP_Decision.md)
- [P405 独立实测](../P405_strong_baseline_confirmation/P405_GO_STOP_Decision.md) · [论文第四章](P406_Thesis_Chapter_4.md) · [最终定义](P406_Final_Algorithm_Definition.md) · [最终决策](P406_GO_STOP_Decision.md)
- [全部原始输出](../raw/) · [核对清单](../SHA256SUMS)
""")
    for n0,file,new in ((402,"Batch_Size_Comparison","Batch_Size_Results"),
        (402,"Reduction_Order_Results","Reduction_Order_Results"),(404,"Memory_Profile","Memory_Results"),
        (405,"Strong_Baseline_Results","Strong_Baseline_Results"),(405,"Arm_Summary","Independent_Confirmation"),
        (405,"Paired_Effects","Paired_Effects")):
        copyfile(dirs[n0]/f"P{n0}_{file}.csv",dirs[406]/f"P406_{new}.csv")
    rollup("Budget_Control_Results",csvrows(dirs[403]/"P403_Native_Stop_Semantics.csv")+
           csvrows(dirs[403]/"P403_Strict_Budget_Results.csv"))
    copyfile(dirs[406]/"P406_README.md",OUT/"P406_README.md")
    text=(OUT/"P406_README.md").read_text().replace("../","")
    for x in dirs[406].glob("P406_*.md"):
        text=text.replace(f"({x.name})",f"({dirs[406].name}/{x.name})")
    (OUT/"P406_README.md").write_text(text)
    print(decision,variant,n,original_a,original_b,effect(effects),adapt_statement)

if __name__=="__main__":
    main()
