"""Render the complete P347 synthesis after audited pilot results are available."""
from collections import Counter
from pathlib import Path
from statistics import median
from shutil import copyfile
from common import A,B,C,D,E,R,PRE,OLD,jd,rows,out,md
from final346 import fmt_result,pct,total

def finance():
    t=[]
    for f in sorted((R/"logs").glob("*.resources.txt")):
        h={}
        for line in f.read_text().splitlines():
            if ": " in line:
                k,x=line.strip().split(": ",1);h[k]=x
        if not h:continue
        t.append([f.name.split(".resources",1)[0],h.get("Elapsed (wall clock) time (h:mm:ss or m:ss)",""),
          h.get("User time (seconds)","0"),h.get("System time (seconds)","0"),h.get("Maximum resident set size (kbytes)",""),
          h.get("Exit status","")])
    c=sum(float(r[2])+float(r[3]) for r in t)
    fmt="| 任务 | 墙钟 | CPU user s | CPU sys s | 峰值 KiB | 退出 |\n|---|---:|---:|---:|---:|---:|\n"
    fmt+="\n".join("| "+" | ".join(r)+" |" for r in t)
    return c,fmt

def next_ideas():
    data=[
       ("Q01","exact GFN ABI source counters","是否取得同 SHA 编译源的内存及 EEQ 子阶段时间","不回放普通数组输入或 native export 裁剪"),
       ("Q02","modifier calibration across actual parameters","不同目标误差来源能否给出观测置信区间","异势目标不会替换原 P96"),
       ("Q03","repulsion objective tail arithmetic certification","给出可移植分支阈值前后的 interval 取值误差","区别 N12 预测轨迹切点"),
       ("Q04","stable native-version regression coverage","最小可移植的异设备差分语义等价试验","不限同请求缓存"),
       ("Q05","topology class and Stage2 path soundness","用周期图可辨识性解释不良梯度分支","不靠 rank-only 与 D01"),
       ("Q06","finite-box symmetry orbit certificate","识别可证明与绝对值度量活跃集对称的自由度","不同于历史零列与平移自由度消除"),
       ("Q07","exact component affine gauge equation","与实际参数区间联合提供合法 gauge 归一证书","区别 N20 剪切问题"),
       ("Q08","interval root isolation for singular lattice metrics","盒中 SPD 丧失区域的 a priori 约束证书","不同于在松弛 Hessian 加 damping"),
       ("Q09","genuine native fused residual derivative instrumentation","只在同源 native 代码可见时时间归因分解","先比较完整 P6，禁止重复普通解析实现"),
       ("Q10","cross-platform dyadic perturb reproducibility","确认 ULP 移动和 SIMD 在另一个独立 CPU 的一致性","N19 固定环境未回答跨平台"),
       ("Q11","phase-balanced objective mixed-precision interval enclosure","构建返回原目标判决的可检验证书","不是直接换 FP 类型"),
       ("Q12","integer basis vs acoustic symmetry","明确周期边和声学零模的不同约束","不能用原 NCAO 负曲率包装"),
       ("Q13","CIF provable covariance acceptance","固定容差下证书等价与互逆匹配性能","从新端点评价硬问题出发"),
       ("Q14","partial observable neighbor backend ordering equivalence","用固定模型分析不同合法顺序是否改变停止","与通用 Verlet 复用不同"),
       ("Q15","nonbonded discontinuity interval smoothing proof","研究平滑目标能否保持原最优基准","必须先以正式新合同标识目标改变"),
       ("Q16","solver-call recovery invariant checklist","同相位 native 长时间不返回时证明可安全恢复","历史 interrupted receipt 不重用未知状态"),
       ("Q17","reference-graph uncertainty as an inverse problem","定位多个等价晶胞时值函数不确定性的下界","不以透射 GFN 梯度替换原目标"),
       ("Q18","stage3 trajectory endpoint force audit","独立外部物理力核对松弛方向和追踪合同","只读阶段3深度，目标选择不重跑"),
       ("Q19","expected wall tail under identifiability uncertainty","重建不可辨识费用的配对功能分布","需要全失败集，不能先筛排"),
       ("Q20"," end-to-end constraint-aware early proof of no acceptable CIF","如果没有可证生成失败的判据则 STOP","不使用早停阈值制造加速"),
    ]
    out(E/"P347_Next_20_Directions_Registry.csv",[dict(id=k,topic=n,entry_gate=g,distinction=d,status="DESIGN_ONLY",execution_authorized=False) for k,n,g,d in data])

def main():
    comp=rows(D/"P346_20_Directions_Comparison.csv")
    effects=rows(D/"P346_Paired_Effects.csv")
    geo=rows(D/"P346_N01_Endpoint_Quality.csv")
    time=rows(D/"P346_N01_Endpoint_Timing.csv")
    select=lambda a,b:next(x for x in effects if x["candidate"]==a and x["baseline"]==b)
    chosen=select("D01_Euler","D01")
    p6=select("D01_Euler","P6_path")
    pure=select("Euler","B0")
    n=sum(1 for x in geo if x["arm"]=="D01_Euler" and x["same_cif_sha"]=="False")
    if "NOT_RUN" in chosen["candidate"]:raise RuntimeError("Missing complete same-input run")
    counts=Counter(v["status"] for v in comp)
    ref=rows(D/"P346_Common_Baselines.csv")
    trace=rows(B/"P344_Live_FG_Reconciliation.csv")
    ad=rows(D/"P346_P6_Autodiff_Control.csv")
    med6=median(float(r["wall_ns"]) for r in ref if r["arm"]=="P6_joint")/1e6
    ad6=median(float(r["cpu_wall_ns"]) for r in ad if r["arm"]=="historical_P6_autodiff")/1e6
    f_d01=sum(int(r["nfev"]) for r in time if r["arm"]=="D01" and r["nfev"])
    f_new=sum(int(r["actual_euler_native_f"]) for r in time if r["arm"]=="D01_Euler" and r["actual_euler_native_f"])
    p=(R/"manifests/independent_roster_from_P342.json")
    assert len(jd(p))==64
    for root,inp,target in [
        (A,"P343_GFNFF_Source_Audit.md","P347_GFNFF_Source_Audit.md"),
        (A,"P343_Energy_Gradient_Interface.md","P347_Energy_Gradient_Interface.md"),
        (B,"P344_Objective_Function_Profile.csv","P347_Objective_Function_Profile.csv"),
        (B,"P344_Gradient_Cost_Analysis.csv","P347_Gradient_Cost_Analysis.csv"),
        (B,"P344_Gradient_Accuracy.csv","P347_Gradient_Accuracy.csv"),
        (B,"P344_Bottleneck_Attribution.md","P347_LBFGSB_Convergence_Analysis.md"),
        (C,"P345_20_Directions_Registry.csv","P347_20_Directions_Registry.csv"),
        (C,"P345_20_Algorithm_Definitions.md","P347_Algorithm_Definitions.md"),
        (C,"P345_Literature_Novelty_Audit.md","P347_Literature_Novelty_Audit.md"),
        (D,"P346_20_Directions_Comparison.csv","P347_20_Directions_Comparison.csv"),
        (D,"P346_Correctness_Results.csv","P347_Correctness_Results.csv"),
        (D,"P346_Performance_Results.csv","P347_Performance_Results.csv"),
        (D,"P346_Geometry_Quality.csv","P347_Geometry_Quality.csv"),
        (D,"P346_Paired_Effects.csv","P347_Paired_Effects.csv")]:
        raw=root/inp
        if raw.suffix!=".md":copyfile(raw,E/target)
        else:
            text=raw.read_text()
            text=text.replace("](P343_","](../P343_gfnff_source_audit/P343_").replace("](P344_","](../P344_numerical_gradient_profiling/P344_")
            md(E/target,text)
    fds=rows(B/"P344_Finite_Difference_Analysis.csv")
    for r in fds:
        if r["policy"]=="longdouble_half":
            r["wall_ns"]=""
            r["timing_scope"]="precomputed high-precision reference; original microtimer only covers lookup; do not compare"
        else:r["timing_scope"]="actual compatible evaluation"
    out(E/"P347_Finite_Difference_Analysis.csv",fds)
    out(E/"P347_Independent_Confirmation.csv",[dict(queue="P342_RESERVED_64_REUSED_IDENTITY",stage="P347",status="NOT_RUN_P346_GATE",
             planned=64,executed=0,reason="no pilot cleared predefined endpoint and stronger baseline gates")])
    next_ideas()
    md(E/"P347_20_Directions_Results.md","# 全 20 项实测汇总\n\n"+str(dict(counts))+"。各方向的局部计时和未执行的端点范围分开。\n\n"+
       "\n".join(f"- [{r['id']} {r['name']}](../P346_twenty_direction_pilots/{r['id']}/GO_STOP_Decision.md) · **{r['status']}**。{r['finding']}" for r in comp))
    c,tab=finance()
    md(E/"P347_Compute_Cost_Summary.md",f"""
# 计算资源与失败记录

CPU user+sys 合计约 {c/3600:.3f} CPU·h。GPU **0 GPU·h**。没有 CUDA 上下文和 CPU/GPU 传输。未编译或下载新权重，vendor 库和 D01 C 内核直接沿用冻结源码身份。多个阶段有独立 worker 并行，墙钟不能求和。全部 CPU 日志、峰值和错误保留，包括 GFN 初始化参数误用、历史零迭代字段缺失、首轮 N17 trace 引用名错误。修复后完整重新统计对应表，冻结收敛阈值未变。

{tab}

历史 P314 84 回放并不加入本次持卡时间；P338 的 50,953 是存档次数代理，P344 实际核对另运行六个求解和 15 个 Stage2 变体。P346 N01 36 次真 P96、20 个方向共 240 个局部状态，另外 24 个已有 P6 AD 实测控制代表计算成本。单结构 shadow 或高精度验证只在 CPU，非 GPU/DFT。
""")
    md(E/"P347_Second_Contribution_Ranking.md",f"""
# 候选排序与可写范围

| 顺位 | 方向 | 适用定位 |
|---|---|---|
| 1 | N01 metric 物理射线恒等式 | 数学独立性最清楚，通过 12 个局部梯度点，完整 P96 不放行 |
| 2 | N12 固定晶胞切点事件 | 能诊断真实 Stage2 分支，暂未证明可节省任何原生优化步骤 |
| 3 | N04 活跃边界签名 | 可做诊断或守卫，未有不依赖高精度额外开销的证据 |
| 4 | N09 分支定向修正 | 对构造边界有可反驳数值证据，常态数据与 P6 重叠 |
| 5 | N07 补偿解析导数累加 | 既有数值工程校验，P6/AD 已有强对照 |

C2 确认为第一贡献，D4 继续作为系统选择模块，D01 为数值可复现工程。新方向的正式第二贡献为空。
""")
    md(E/"P347_GFNFF_Source_Audit.md",(E/"P347_GFNFF_Source_Audit.md").read_text()+"\n [CPU 原生联合接口实测](../P343_gfnff_source_audit/P343_Vendor_Probe_Summary.md)")
    md(E/"P347_Claim_Evidence_Matrix.md",f"""
# 可引用证据

| 命题 | 直接证据 | 限定 |
|---|---|---|
| 独立 GFN 单点存在解析能量梯度联合 ABI | [源码](P347_Energy_Gradient_Interface.md) · [27 个方向核对](../P343_gfnff_source_audit/P343_Vendor_Singlepoint_Final.csv) | 3 个实际 CIF，stock 物理入口，仅接口探针 |
| 49,853 次 Stage2 评价来自差分 | [归因](P347_Gradient_Cost_Analysis.csv) · [live](../P344_numerical_gradient_profiling/P344_Live_FG_Reconciliation.csv) | 其中多数是不同 xo 扰动；49 个完全精确重复经旧缓存实际命中 |
| 主要耗时在数值差分，而线搜索 FG 与其嵌套 | [原始剖析](P347_LBFGSB_Convergence_Analysis.md) | 6 live probe 的 {sum(int(x['fd_total_ns']) for x in trace)/sum(int(x['total_ns']) for x in trace):.2%} 是插桩 Stage2，不能当作全 P96 |
| 现有 P6 解析梯度已很便宜 | [局部基线](../P346_twenty_direction_pilots/P346_Common_Baselines.csv) · [AD](../P346_twenty_direction_pilots/P346_P6_Autodiff_Control.csv) | 本板中位 {med6:.4f} ms，现成 P6 全 AD 中位 {ad6:.4f} ms；端点已另核对 |
| N01 减少一轴的原生扰动 | [公式](P347_Algorithm_Definitions.md) · [实跑](P347_Paired_Effects.csv) | 总 F {f_new:,} 对 D01 {f_d01:,}；梯度和轨迹会变化，不能代替严格端点结果 |
| 第二创新点未通过 | [裁决](P347_GO_STOP_Decision.md) | 64 个样本未执行；没有作 DFT 物理质量结论 |
""")
    md(E/"P347_Thesis_Recommendation.md","""
# 论文建议

题目仍可采用《基于动态周期拓扑约束的晶体逆向生成与可复现重建》。C2 作为第一项核心算法；D4 随系统呈现，D01 用 P337 的真实同源加速证据写在重建工程小节，并并列 P338 对 P6 的阴性对照。

本轮最强可写结论是对数值瓶颈和成熟强基线的可证伪分解。独立联合 GFN 原生导数不属于 P96 Stage2 目标；减少局部一个数值扰动的恒等式也没有建立稳定端到端收益。任何后续数值方向需要优先解决明确的质量与同目标问题，同时保留 all-request、失败类别与独立留出。论文不填一个未经独立验证的第二贡献。
""")
    md(E/"P347_GO_STOP_Decision.md",f"""
# P347 最终裁决

**SECOND_CONTRIBUTION_NOT_FOUND。** 20 项均完成首检，N01 的局部恒等式送完整最小试跑。6 个结构、6 臂，D01+Euler 对 D01 的降时 {fmt_result(chosen)}，相对 P6 稠密路径 {fmt_result(p6)}，纯 Euler 对原生 {fmt_result(pure)}。相比原生共有 {n}/6 条 D01+Euler 的 CIF 文件身份发生变化。D01+Euler 的实际 F 评价为 {f_new:,} 次，D01 为 {f_d01:,} 次。逐项质量与收敛记录随报告保存。

64 条独立数据为预留身份，未启动确认。原生 P96 和 C2 冻结；D01 工程价值延续，D4 保留系统模块资格。没有新的 DFT 验证，也没有数据支持把任何单步骤缩短外推为整套生成提速。

[P346 逐方向](P347_20_Directions_Comparison.csv) · [真实耗时](P347_Paired_Effects.csv) · [输出质量](P347_Geometry_Quality.csv)
""")
    md(E/"P347_README.md",f"""
# P343–P347 · P96 数值归因与发现

**第二创新点未放行，GPU 实际用量 0 GPU·h。** P96 数值差分用的是几何拟合目标。现有独立 GFN calculator 可联合返回能量、解析梯度和应力，27 个方向记录已验证接口，无法直接替换 P96。阶段 2 历史 50,953 次目标评价由 49,853 个扰动和 1,100 次梯度基点组成。历史普通精确记忆仅实证 49 次重复点。

20 项逐条有真实最小检查，N01 单轴省工作的想法完成 36 次完整重建。最强同机制 D01 对照下累计时间降 {fmt_result(chosen)}；候选有 {n} 条 CIF 身份变化，64 个独立预留未执行。

- [最终裁决](P347_GO_STOP_Decision.md) · [梯度归因](P347_LBFGSB_Convergence_Analysis.md) · [接口](P347_GFNFF_Source_Audit.md)
- [20 项结果](P347_20_Directions_Results.md) · [配对效果](P347_Paired_Effects.csv) · [论文定位](P347_Thesis_Recommendation.md)
- [CPU 成本和失败](P347_Compute_Cost_Summary.md) · [SHA256](SHA256SUMS)
""")
    print("P347 final",dict(counts),chosen,flush=True)
if __name__=="__main__":main()
