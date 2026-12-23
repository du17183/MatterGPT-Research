"""Assemble the fixed P357 delivery and keep measured, simulated and held-out scopes explicit."""
from collections import Counter
from pathlib import Path
import json
from shutil import copyfile
from common353 import ROOT,EX,A,B,C,D,E,read,csvread,csvout,hashfile,put,roster

def metric(data):
    return f"{float(data['reduction']):+.2%}（95% CI {float(data['lo']):+.2%} 至 {float(data['hi']):+.2%}）"

def costs():
    phases=[]
    for path in sorted((ROOT/"logs").glob("*.resources.txt")):
        out={}
        for line in path.read_text().splitlines():
            if ": " in line:
                a,b=line.strip().split(": ",1);out[a]=b
        if not out:continue
        phases.append((path.name.removesuffix(".resources.txt"),out.get("Elapsed (wall clock) time (h:mm:ss or m:ss)",""),out.get("User time (seconds)","0"),
            out.get("System time (seconds)","0"),out.get("Maximum resident set size (kbytes)",""),out.get("Exit status","")))
    return sum(float(x[2])+float(x[3]) for x in phases),phases

def independent():
    items=(
        ("P342",EX/"P338_P342_p96_dependency_solver_optimization/manifests/sealed.json",
         EX/"P338_P342_p96_dependency_solver_optimization/P342_independent_confirmation/P342_Independent_Results.csv","generated_or_reconstructed"),
        ("P347",EX/"P343_P347_gfnff_gradient_solver_discovery/manifests/independent_roster_from_P342.json",
         EX/"P343_P347_gfnff_gradient_solver_discovery/P347_final_confirmation/P347_Independent_Confirmation.csv","executed"),
        ("P352",EX/"P348_P352_structure_aware_differentiation/manifests/reserved64.json",
         EX/"P348_P352_structure_aware_differentiation/P352_independent_confirmation/P352_Independent_Confirmation.csv","executed"))
    a=roster()
    ins=[]
    for stage,p,q,k in items:
        x=read(p)
        assert len(x)==64 and csvread(q)[0][k]=="0"
        overlaps={}
        for key in ("request","input_sha","graph_sha","e2"):
            overlaps[key]=len({str(s[key]) for s in a if s.get(key)}&{str(s[key]) for s in x if s.get(key)})
        assert not any(overlaps.values()),overlaps
        ins.append(dict(stage=stage,available=64,executed=0,status="SEALED_IDENTITY_MATCH",roster_sha256=hashfile(p),source=str(q),
                        **{k+"_overlap":v for k,v in overlaps.items()}))
    assert len({v["roster_sha256"] for v in ins})==1
    ins.append(dict(stage="P357",available=64,executed=0,status="NOT_RUN_NO_QUALIFYING_CANDIDATE",roster_sha256=ins[0]["roster_sha256"],
                    source="Only prior roster identities and execution receipts verified; P146 Final out of scope."))
    csvout(E/"P357_Independent_Confirmation.csv",ins)

def main():
    mapping=(
        (A,"P353_GFNFF_Source_Audit.md","P357_GFNFF_Source_Audit.md"),
        (A,"P353_GFNFF_Call_Graph.md","P357_GFNFF_Call_Graph.md"),
        (A,"P353_Target_Build_Profile.csv","P357_GFNFF_Profile.csv"),
        (A,"P353_Periodic_Neighbor_Analysis.csv","P357_Neighbor_List_Analysis.csv"),
        (A,"P353_Angle_Bond_Cost.csv","P357_Angle_Bond_Analysis.csv"),
        (B,"P354_NequIP_Source_Audit.md","P357_NequIP_Source_Audit.md"),
        (B,"P354_Exact_ASE_Timing.csv","P357_NequIP_Profile.csv"),
        (B,"P354_Neighbor_List_Profile.csv","P357_Neighbor_Graph_Analysis.csv"),
        (B,"P354_CPU_GPU_Profile.md","P357_CPU_GPU_Profile.md"),
        (C,"P355_20_Directions_Registry.csv","P357_20_Directions_Registry.csv"),
        (C,"P355_20_Directions_Registry.csv","P357_20_Directions_Comparison.csv"),
        (C,"P355_Algorithm_Definitions.md","P357_Algorithm_Definitions.md"),
        (C,"P355_Literature_Audit.md","P357_Literature_Novelty_Audit.md"),
        (D,"full_p96_quality.csv","P357_Geometry_Quality.csv"),
        (D,"full_p96_effects.csv","P357_Paired_Effects.csv"))
    for path,base,target in mapping:
        q=path/base
        if q.suffix==".md":
            data=q.read_text()
            # Keep same-stage links resolvable from the final directory.
            for name in path.iterdir():
                if name.is_file():data=data.replace(f"]({name.name}",f"](../{path.name}/{name.name}")
            put(E/target,data)
        else:copyfile(q,E/target)
    performance=[];correctness=[]
    for q in ("gfn_probes.csv","nequip_probes.csv","schedule_trace.csv"):
        for x in csvread(D/q):
            d=dict(x,source=q)
            correctness.append(d)
            performance.append(d)
    csvout(E/"P357_Correctness_Results.csv",correctness)
    csvout(E/"P357_Performance_Results.csv",performance)
    registry=csvread(C/"P355_20_Directions_Registry.csv")
    counts=Counter(r["disposition"] for r in registry)
    comparable=[]
    for r in registry:
        units=[x for x in performance if x["id"]==r["id"]]
        comparable.append(dict(id=r["id"],direction=r["direction"],scope=r["scope"],reference=r["reference"],
                     records=len(units),with_local_timing=sum(bool(x.get("baseline_ns") and x.get("candidate_ns")) for x in units),
                     passes=r["pass_mechanism_checks"],fails=r["failed_mechanism_checks"],
                     median_local_time_reduction=r["median_local_time_reduction"],full_test=r["production_geometry"],
                     disposition=r["disposition"],reason=r["reason"],evidence=r["artefacts"]))
    csvout(E/"P357_20_Directions_Comparison.csv",comparable)
    s=read(A/"profile_summary.json");m=read(B/"nequip_profile_summary.json")
    fs=s["phase_fraction"]
    effects=csvread(D/"full_p96_effects.csv")
    pick=lambda arm,ctrl,endpoint:next(r for r in effects if (r["candidate"],r["reference"],r["outcome"])==(arm,ctrl,endpoint))
    qp=pick("B6_GF2","B6","wall_s")
    gf=pick("B6_GF2","B6","gfn_s")
    qo=read(D/"q06_equal_cores_effect.json")
    assert int(qp["n"])==12 and int(gf["n"])==8 and qo["n"]==6
    quality=[r for r in csvread(D/"full_p96_quality.csv") if r["id"]=="Q06"]
    strict=sum(r["same_status"]==r["same_cif_sha"]==r["same_x_end"]==r["same_nequip_last"]=="True" for r in quality)
    n_cif=sum(r["actual_cif"]=="True" for r in quality)
    all_cif_id=sum(r["same_cif_sha"]=="True" and r["actual_cif"]=="True" for r in quality)
    strong=pick("B6","B1","wall_s")
    stage=pick("B6","B0","wall_s")
    stability=[r for r in csvread(D/"full_p96_quality.csv") if r["candidate"]=="B6" and r["reference"]=="B0"]
    stats=csvread(A/"native_lapack_profile.csv")
    assert all(r["topology_same"]=="True" for r in stats)
    rows=[z for z in correctness if z["id"]=="Q07"]
    edge_drift=max(float(r["forces"]) for r in correctness if r["id"]=="Q12")
    rprofile=" · ".join(["[P353 剖面](../P353_gfnff_target_build_profiling/P353_Bottleneck_Analysis.md)","[P354 剖面](../P354_nequip_refinement_profiling/P354_Bottleneck_Analysis.md)"])
    put(E/"P357_Top3_Bottlenecks.md",f"""
# 三处主要耗时

完整 60 条请求，累计请求墙钟 {s['total']:.3f} 秒。L-BFGS-B {fs['lbfgsb_s']:.2%}，GFN-FF 目标 {fs['gfn_build_s']:.2%}，NequIP 精修 {fs['relax_s']:.2%}，其它 {fs['other_s']:.2%}。历史参照为 43.9%、38.5%、12.8%、4.8%。本轮在不同开发面板独立计时。L-BFGS-B 的既有工程优化不再重复。GFN 最大的未分解块是 vendor 原生初始化；NequIP 的主要受测子调用是联合模型，而精修阶段还包括 ASE BFGS 和重试。{rprofile}
""")
    put(E/"P357_20_Directions_Results.md",(D/"P356_Results.md").read_text()+f"""

## Q06 真 P96 与同资源复核

沿用最强保序差分基线，开启 vendor GFN-FF 计算区的第二个线程后，GFN 局部耗时降幅为 {metric(gf)}（8 对），完整 P96 降幅 {metric(qp)}（12 对）。共同输出状态、CIF 及求解状态严格一致 {strict}/12，其中 {all_cif_id}/{n_cif} 份 CIF 字节一致。比较保留无 CIF 请求和零目标计时。固定 2 颗物理核、隔离同一批 2 个真实 NBF 请求计算时，单双线程布局相对双单线程布局吞吐用时降幅 {metric(qo)}（6 对两请求工作负载）。该测试只覆盖 GFN 原生 helper。所有结果归为工程意义或反证。
[完整时耗](../P356_twenty_direction_pilots/full_p96_runtime.csv) · [同核吞吐](../P356_twenty_direction_pilots/q06_equal_cores_comparison.csv)
""")
    independent()
    now,table=costs()
    tablelines="\n".join("| "+" | ".join(r)+" |" for r in table)
    put(E/"P357_Compute_Cost_Summary.md",f"""
# 资源账本

本轮设备 CPU，GPU **0 GPU·h**。三批完整守卫共 132 次实际 P96（60 条剖面 + 48 条基线 + 24 条 Q06）。按表中进程 user+system 合计 **{now/3600:.3f} CPU·h**，包含导入和失败的工具路径。并发 worker 墙钟不相加。GPU kernel、独占显卡数据、能耗计量均无实测。封存 SHA、复制和生成本汇总的进程未计入。

| 进程 | wall | CPU user s | CPU sys s | 进程峰值 KiB | 退出码 |
|---|---:|---:|---:|---:|---:|
{tablelines}

首次运行因 run-local cache/nequip 缺目录在加载前退出。CPU profiler 调用设备查询时报告无 GPU；strace 受宿主 ptrace 约束，有原始错误日志。阶段观察脚本早期 neighborgraph 姓名匹配未命中，已用独立 P354 真实捕获回放得到邻居与模型分段计时，二者不混用。不同阶段分别计时的占比不可直接相加，同一次 ASE calculate 内已补做互斥时间拆分。Q19 首稿错误使用回放后的 NBF 标记做调度资格，已封存首稿并用可预先获得的节点数重算，不作为运行时性能证据。 [原始日志](../logs) · [CPU 合同](P357_CPU_GPU_Profile.md)
""")
    put(E/"P357_Claim_Evidence_Matrix.md",f"""
# 可写结论与证据

| 结论 | 实测支持 | 论文表述边界 |
|---|---|---|
| 初始化集中消耗 | 目标构建 {fs['gfn_build_s']:.2%}，其中原生 init {m['gf_native_share']:.2%} | 60 条认证开发请求；native 未分解区间不归予某个函数 |
| 通过 NBF 拓扑分量省求解不能保持目标 | 4/4 实测分量方案导出参数不同 | 反驳当前分量实现的普遍等价；不声称所有分解都无效 |
| GFN 局部 NBF 变化可影响非相邻参数 | {len(rows)} 条中非相邻改变最少 {min(int(r['nonincident_parameter_row_differences']) for r in rows)} 行 | 不能用一阶邻接就证明有精确影响域 |
| 邻接同集合低位仍会变 | 在 Q12 同一周期图内改边序，最大力分量变化 {edge_drift:.3g} eV/Å | 端点未经该候选的完整重建验证 |
| Q06 精确但降时不稳定 | 完整 P96 累计降幅 {metric(qp)} | 固定 CPU 两核试验为阶段实验，常规并行归工程 |
| 强基线复现 | B3 对原生累计降幅 {metric(stage)}，对 D01 {metric(strong)} | 历史两项工程组成，不能计成本轮新增算法 |
| 第二创新点尚无 | 20 项首检、一个完整新候选测试，独立集保持封存 | 仍需新机制与独立确认 |

[逐项结果](P357_20_Directions_Results.md) · [配对时耗](P357_Paired_Effects.csv) · [几何检查](P357_Geometry_Quality.csv)
""")
    put(E/"P357_Second_Contribution_Ranking.md","""
# 第二贡献候选排序

1. Q06 真实完整 P96 最充分，但不通过收益门；本质为原生 OpenMP 配置。
2. Q08、Q04 局部性能和输入输出核对正向，时间基数小，且只发生在完整原生初始化之后。
3. Q10 改写规约可逐位监测，已观测轨迹无触发机会。
4. Q03、Q07 有明确机制反证，适合作为研究边界，不列第二贡献。
5. Q16 等经典数值更新无可用独立优势。

其余方向的停止理由及证据在逐项表。最高匹配度工程实现也没有第二创新点资格。
""")
    put(E/"P357_Thesis_Recommendation.md","""
# 论文归档

C2 保留为第一核心方法。D4 保留系统候选选择定位。D01 和有序 FP64 批量差分保留为已验证的工程。可报告 GFN 原生初始化的实测分解、局部参数变化的反例和 NequIP 的数值顺序敏感性。完整新 Pilot 没有通过收益门，第二创新点仍空缺。保持几何评价、模型能量代理和真实材料验证的边界。
""")
    put(E/"P357_GO_STOP_Decision.md",f"""
# P357 裁决

**SECOND_CONTRIBUTION_NOT_FOUND。** 20 项在真实历史输入或其实际计时记录上完成首检。{counts['STOP']} 项停止，{counts['ENGINEERING_ONLY']} 项工程归档。Q11 的路径在真实分量筛查中零次适用，Q19 只做真实时长的轨迹重放。仅 Q06 进入完整开发 Pilot，原生身份和状态严格一致 {strict}/12。完整 P96 降时 {metric(qp)}，GFN 阶段降时 {metric(gf)}。同预算两核本地 helper 相对效果 {metric(qo)}，样本只有 6 对两请求任务，且未把结果作为整程收益。Q06 归为工程尝试，完整速度和独立性均无放行。P342、P347、P352 的 64 条 roster 身份一致并与本轮开发面板不相交，**未运行独立确认**。C2、D4、D01、既有有序 FP64 批量差分按原定位。 [强基线](P357_Paired_Effects.csv) · [封存](P357_Independent_Confirmation.csv)
""")
    put(E/"P357_README.md",f"""
# P353–P357 交付

**第二创新点未找到。** 完整 60 条 CPU P96 剖面与 44 份原 CIF 字节一致。GFN-FF 目标占 {fs['gfn_build_s']:.2%}，其中原生初始化占 {m['gf_native_share']:.2%}。NequIP 占 {fs['relax_s']:.2%}；{m['captures']} 个图状态、{m['inference_states']} 个联合前向探针确认热运行中计算图比图构建成本更高。 [瓶颈](P357_Top3_Bottlenecks.md)

20 项首检，{counts['STOP']} 项停止、{counts['ENGINEERING_ONLY']} 项工程归档。Q06 真 P96 保持原有结构和求解状态，完整累计耗时降幅 {metric(qp)}；未达到放行门。保持 64 条独立请求封存。GPU **0 GPU·h**。 [逐项裁决](P357_20_Directions_Results.md) · [几何](P357_Geometry_Quality.csv) · [配对效应](P357_Paired_Effects.csv) · [总裁决](P357_GO_STOP_Decision.md)

- [20 项比较](P357_20_Directions_Comparison.csv) · [数学定义](P357_Algorithm_Definitions.md) · [文献](P357_Literature_Novelty_Audit.md)
- [资源账本](P357_Compute_Cost_Summary.md) · [结论与证据](P357_Claim_Evidence_Matrix.md) · [独立确认记录](P357_Independent_Confirmation.csv) · [SHA256](SHA256SUMS)
""")
    all20=[
      ("GFN 原生内部的计数与归因","取得同一 vendor commit 的全 Fortran 源与可符号化构建，重复 5 条已测 ABI 输入"),
      ("拓扑初始化中的密集数组生存区间","在等价 vendor build 内记录数组 live ranges，定量区分构建与求解在内存中的贡献"),
      ("原生拓扑配置的强制分派开销","分解自动元素参数和拓扑赋值开销，保持旧赋值顺序"),
      ("原生各次拓扑冗余松弛的发生条件","同参数配置内只记录 native 次数与进入条件，先写相关性门槛"),
      ("虚拟晶格坐标的可重编码条件","P353 Q05 反例故作为严格必要条件研究，证明不同重编号下等价的充要约束"),
      ("整数周期重复结构的对称性分类","检验识别重复单元是否可在足够输入上获得原目标一致的统计价值"),
      ("密集等电荷矩阵的导出隔离性","只有拿到参数接口和真实工作量后分析落在哪条 ABI 分支"),
      ("原生 bonded/angle 参数的区间反证","同源参数卡与权重明确后验证对错项的最大后续影响"),
      ("外部参数文件的打开频次","获得有权限的 vendor trace 后核实精确文件系统开销"),
      ("GFN 数学目标的函数级计时","分离当前未能划分的 native 子函数，包版本和目标不变"),
      ("NequIP 张量布局的位级可检验候选","从多个模型 trace 分离普通 clone 诊断对统计的污染"),
      ("固定体积近似的收敛界","用当前联合 fmax 回归和移除应力分量的真实反例证伪"),
      ("具周期等价一致性的最小机器可认证步长","多尺度现象先验收正的空间和能量差分误差界"),
      ("长精修端点的失败统计与复现","冻住输入、重试参数，纳入长尾 cohort 与初始几何"),
      ("可预测的模型核算子序列","比较 cold/ steady 内核路径切换，硬件未证实前勿外推"),
      ("可辨识的节点力贡献分解","在比开发面板更大且稀疏的周期邻域先证明确有非全 halo，而后验证梯度"),
      ("原生重建最小质量条件与治具调试","自镜像引起的真正退化刚度诊断，旧 D18 不以此调整流程"),
      ("静态活动集对滤波精修的合法必要项","先验证晶格和原子共同临界方向，禁止直接阈值提前停止"),
      ("等预算重建 P95 的超时边界","分开等待、工作、OS 调度变化，先对照按结构的失败机制"),
      ("稳定性与自动回退的可执行数学证据","从独立数值界推导失败启动条件，再和原生 BFGS 比较")
    ]
    csvout(E/"P357_Next_20_Directions_Registry.csv",[dict(rank=i,direction=name,required_first_test=req,status="DESIGN_ONLY",
           novelty="NOT_ESTABLISHED",GPUh_allocated=0) for i,(name,req) in enumerate(all20,1)])
    print("P357",dict(counts),strict,n_cif,qp["reduction"],gf["reduction"],qo["reduction"])
if __name__=="__main__":main()
