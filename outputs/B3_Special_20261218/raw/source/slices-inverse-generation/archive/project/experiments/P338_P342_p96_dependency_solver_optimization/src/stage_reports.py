"""Render stage decisions from the immutable measurements."""
import csv
from collections import Counter
from pathlib import Path
from statistics import median
from report338 import R,tablewrite,pct

D=R/"P338_d01_p6_fair_comparison"
G=R/"P339_computation_dependency_reuse"
N=R/"P340_lbfgsb_gfnff_algorithm_analysis"
P6=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6")
OLD=R.parent/"P314_P337_p96_reconstruction_optimization"
def rd(path):return list(csv.DictReader(path.open()))
def wr(path,s):path.write_text(s.strip()+"\n")
def pp(v):return pct(float(v))
def ci(v):return f'{pp(v["reduction"])}（95% CI {pp(v["lo"])} 至 {pp(v["hi"])}）'
def audit338():
    rows=rd(D/"P338_Paired_Effects.csv")
    q=rd(D/"P338_Geometry_Consistency.csv")
    ts=rd(D/"P338_Paired_Runtime.csv")
    cache=rd(D/"P338_Cache_Analysis.csv")
    stat={(r["candidate"],r["baseline"],r["regime"],r["group"]):r for r in rows}
    f6=stat["B2","B1","cold","all"];f0=stat["B2","B0","cold","all"];w0=stat["B3","B0","warm","all"]
    def cq(a):return [r for r in q if r["regime"]=="cold" and r["arm"]==a and r["stratum"]!="archive_only"]
    cold=[r for r in cache if r["arm"]=="B3" and r["regime"]=="cold" and r["case_id"]!="archived_watchdog"]
    warmth=[r for r in cache if r["arm"]=="B3" and r["regime"]=="warm"]
    obj=sum(int(r["objective_exec"])+int(r["objective_hits"]) for r in cold)
    oh=sum(int(r["objective_hits"]) for r in cold)
    wh=sum(int(r["gfn_hits"]) for r in warmth);wc=sum(int(r["gfn_calls"]) for r in warmth)
    wr(D/"P338_D01_P6_Source_Comparison.md",f"""
# D01 与 P6 源码和协议

P6 的 GeometryObjective 初始化签名路径矩阵 S。其完整向量版还预投影 T 和周期常数到非键对，解析版改变函数及梯度接口。B1 由已封存历史类实际构造 S，按 S·arc 替换路径归约，保留原生差分。P340 与 P341 另评完整 P6。原 P6 的 48 对在 Stage1+2 加速中位 1.27×，另有一条目标恶化 12.7%。旧队列来自 AMFR/MP-20，不并入新计时。 [历史类]({P6}/src/geometry.py) · [历史协议]({P6}/configs/protocol.json) · [历史结果]({P6}/README.md)

D01 用已冻结 C 内核按树拓扑逐边 FP64 左折叠。B1/B2 在同一 Stage2 求解入口接管，仍用共同的初始化、原生 GFN、L-BFGS-B 配置、ASE NequIP 和 CIF 验证。首次真实坐标比较失败会退回。原始起点、目标、盒约束分别核对摘要。 [D01]({OLD}/src/algebra.py) · [执行器](../src/replay.py)
""")
    wr(D/"P338_Fair_Baseline_Protocol.md",f"""
# 五臂协议

B0 原生、B1 P6 路径、B2 D01、B3 GFN 严格重复缓存和相同 x 记忆、B4 组合。cold 定义为候选缓存为空、进程模型已就绪，每层 8 条，共 24 条。warm 为各层预定前 4 个完全相同请求，12 条，五臂以 cold 顺序的逆序复跑。同 lane 规格、种子、90 秒和精度不变。进程启动计时单列。按请求及历史快慢失败层配对 bootstrap 20,000 次；归档超时为单列安全性诊断。快慢及复杂度结果见逐层表。 [预注册](../manifests/prereg.md)

B2 对 B1 cold 降时 {ci(f6)}，B2 对 B0 cold 为 {ci(f0)}，B3 对 B0 warm 为 {ci(w0)}。B0 cold 独有 FG 通信日志，有观测成本，可能偏向候选相对 B0 的速度差。B2/B1 未打开该探针，P341 另有全部不插此探针的基线。cache_physical_bytes 是顶层字典浅大小，不能作为缓存总内存；报告 RSS 与冷、热分别计时。 [计时](P338_Paired_Runtime.csv) · [统计](P338_Paired_Effects.csv)
""")
    b1=cq("B1");b2=cq("B2")
    m=sum(r["same_cif_sha"]=="False" for r in b1)
    d=sum(r["symmetric_structure_match"]=="False" for r in b1)
    s=sum(r["same_cif_sha"]==r["same_status"]==r["same_nequip_last"]=="True" for r in b2)
    to=[r for r in ts if r["case_id"]=="archived_watchdog"]
    statuses=Counter(r["status"] for r in ts if r["arm"]=="B0" and r["regime"]=="cold" and r["stratum"]!="archive_only")
    wr(D/"P338_Failure_Analysis.md",f"""
# 质量与失败

24 个原生 cold 状态 {dict(statuses)}。D01 严格输出 {s}/24 一致。P6 路径 {m} 条 CIF 字节变化，{d} 条固定对称结构匹配失败。目标、状态、周期图凭据、最终变量、几何和 NequIP 末次输出分别报告。字节差异和结构匹配未合并。

历史真挂起诊断 {len(to)} 臂，{sum(r["status"]=="TIMEOUT" for r in to)} 臂在 90 秒触发外部进程超时，退出开销另计。未池化至 24 条开发样本。 [逐请求](P338_Geometry_Consistency.csv) · [超时来源](../manifests/archived_watchdog.json)
""")
    wr(D/"P338_GO_STOP_Decision.md",f"""
# P338 裁决

**ENGINEERING_ONLY。** D01 对公平 P6 稠密路径为 {float(f6["candidate_s"]):.2f} 秒对 {float(f6["control_s"]):.2f} 秒，降时 {ci(f6)}。严格输出复现 {s}/24。树共享的工程价值可测，P6 之上的速度与独立机制未满足。P337 的 36 条结果原样保留。

B3 cold 目标 exact memo 命中 {oh}/{obj} 次，cold 的 GFN 命中为零。warm 重复请求 GFN 命中 {wh}/{wc} 次。额外收益依赖重复请求，不外推到新结构负载。
""")
def dag():
    deps=[
      ("validate","validated_edges/check_SLICES","raw tokens and graph_strategy","ordered periodic edges","parse policy","none"),
      ("forest","matrix_solver.solve","labelled graph, component policy, basis","voltage certificate, cycle/cocycle inverse","graph or basis version","validate"),
      ("nbf","SLICES.get_nbf_blist","ordered graph, cap and 27-image policy","NBF bytes and center slots","ordered composition or cap","validate"),
      ("vendor","GFNFFTopology.from_nbf","Z/NBF, parameter blob, ABI, defaults","bond/angle target table","Z/NBF or parameter identity","nbf"),
      ("central_target","SLICES.get_inner_p_target","force-field lists, centre slot ordering, weights","target Gram and slots","vendor output or map","vendor + nbf"),
      ("lift","SLICES.get_coordinates","arc bits, tree path and orientation","fractional coordinates","changed arc, path or operation order","forest + optimizer_x"),
      ("metric","SLICES.convert_params","metric x[:k], lattice_type, initial metric","metric and cell","metric coordinates or context","forest + optimizer_x"),
      ("repulsion","SLICES.func","cocycle, fixed scaled cell, pair set and cutoff","distance operands","coordinate/cell/pairs","lift + initial_metric"),
      ("optimizer","SciPy L-BFGS-B","objective,x0,bounds,FP policy,BFGS memory","x,f,task,gradient","all objective,bounds,state","target+metric+repulsion"),
      ("neighbor","OAM-S NeighborListTransform","atom/cell bits and cutoff,gauge order","integer-shift graph","geometry, representation, cutoff","geometry"),
      ("relax","ASE BFGS/ExpCellFilter/NequIP","neighbors,FP,weights,Hessian and state","force,stress,final geometry","any force state or version change","optimizer+neighbor"),
      ("cif","P96 guards/pymatgen","geometry and fixed file/quality policy","CIF and receipt","geometry and format","relax")]
    external={"vendor":"native allocation and config files","optimizer":"mutable reverse communication","relax":"ASE mutable Hessian and result cache","cif":"filesystem write"}
    tablewrite(G/"P339_Dependency_Manifest.csv",[dict(node=a,function=b,inputs=c,outputs=d,invalidation=f,depends=g,
       external_side_effect=external.get(a,"no"),determinism="conditional on exact operands and frozen backend") for a,b,c,d,f,g in deps])
    rows=rd(G/"P339_Shared_Computation_Results.csv");q=rd(G/"P339_Correctness_Results.csv")
    ns=rd(G/"P339_Strong_Plain_Node_Memo.csv")
    def s(a):
        p=[r for r in rows if r["arm"]==a]
        return sum(float(r["wall_s"]) for r in p),sum(r["gfn_hit"]=="True" for r in p)
    u={a:s(a) for a in ("B0","B3","B4","B5")}
    exact=sum(r["exact"]=="False" for r in q if r["arm"] in ("B3","B4","B5"))
    def strong(a):
        rr=[r for r in ns if r["arm"]==a]
        return sum(int(r["node_hits"]) for r in rr),sum(float(r["wall_s"]) for r in rr)
    x=strong("typed_node_memo");y=strong("versioned_dag")
    assert ns and x[0]==y[0]
    wr(G/"P339_P96_Computation_DAG.md","""
# P96 实际数据依赖

周期图验证产生有向拓扑凭据；有限 NBF 与全局力场状态共同产生中心角键目标；Stage2 数值目标依赖该静态目标、实际动态坐标和晶胞。Stage3 构造边及周期位移并用冻结 OAM-S 求力，ASE 优化依赖可变 Hessian。解析、天气负载、模型环境与写出异常仅具记录意义，过程路径不可跨请求直接复用。图的每条依赖及可变外部状态列在 [节点表](P339_Dependency_Manifest.csv)。

P338 实测全年龄重建流水线，P339 的普通缓存、DAG 和失效是带真实 tape 的局部比对。后者时间不可叠加到 P96 项目时间，也不代表生产命中率。
""".replace("全年龄重建流水线","完整重建流水线").replace("解析、天气负载","解析、宿主负载"))
    wr(G/"P339_Cache_Key_Definition.md","""
# 内容键

GFN 核包含有序 NBF 原文、物理参数文件指纹、当前模式、C/Fortran ABI 与活跃源码。连续阶段2晶胞、坐标未传入此次有限拓扑 vendor，因此可局部读回；原生周期坐标物理入口不享受此推论。中心槽另依赖所属图、顺序和 vendor 输出。FP64 动态量按 dtype、shape 与原始字节匹配。hash 只负责查找，完整序列字节再核对。序列化内容完全来自本进程构建；没有外部 pickle。

状态化 NequIP 对照保留原生 ASE 机制；跨模型、单元、位置、邻居和优化状态不启用复用。
""")
    wr(G/"P339_Invalidation_Protocol.md","""
# 传播与失效

B3 以完整状态作普通键；B4 对节点使用精确依赖键，多版本有效至容量淘汰；B5 新键清理旧节点版本。因此 cell 改变触发 cell-coordinate 失效，拓扑键仍可复用；参数版本改变会使 vendor 和目标重算；恢复旧版本时 B4 可读回而 B5 可能丢失命中。参数版本变化是合成触发测试，实际权重和原生参数保持冻结。cocycle 和 cell 变化也从实际轨迹起点构造，与原始重复样本分列。
""")
    wr(G/"P339_GO_STOP_Decision.md",f"""
# P339 裁决

**ENGINEERING_ONLY。** 6 个实际初值 tape、6 个明确来源的状态和 6 臂，共 {len(rows)} 次局部回放。B0 {u["B0"][0]:.2f} 秒，B3 {u["B3"][0]:.2f} 秒，B4 {u["B4"][0]:.2f} 秒，B5 {u["B5"][0]:.2f} 秒；后三臂 GFN 命中分别为 {u["B3"][1]}、{u["B4"][1]}、{u["B5"][1]}/36。缓存臂逐个字段错复用 {exact}。

普通节点精确记忆和版本 DAG 各命中 {x[0]} 个节点，累计计时 {x[1]:.2f} 对 {y[1]:.2f} 秒。真实命中来源是给现有节点声明正确依赖；没有证据表明完整 DAG 相对精确节点记忆增加了命中。 [强基线](P339_Strong_Plain_Node_Memo.csv)
""")

def numerics():
    prof=rd(N/"P340_LBFGSB_Profile.csv")
    f=[r for r in prof if r["called"]=="True"]
    ns=rd(N/"P340_Numerical_Condition.csv");ss=rd(N/"P340_Solver_Comparison.csv")
    timings=rd(D/"P338_Paired_Runtime.csv")
    c={r["case_id"]:r for r in rd(D/"P338_Cache_Analysis.csv") if r["arm"]=="B0" and r["regime"]=="cold"}
    v=[]
    for r in timings:
        if r["arm"]!="B0" or r["regime"]!="cold" or r["stratum"]=="archive_only":continue
        z=c[r["case_id"]]
        v.append(dict(case_id=r["case_id"],stratum=r["stratum"],status=r["status"],calls=z["gfn_calls"],helper_s=z["gfn_native_s"],
          target_s=r["gfn_target_s"],stage2_s=r["stage2_s"],nequip_s=r["stage3_s"],nequip_force_calls=r["force_calls"]))
    tablewrite(N/"P340_GFNFF_Profile.csv",v)
    def total(k):return sum(int(x[k]) for x in f)
    cond=median(float(x["p6_gn_diagonal_max_min"]) for x in ns if x["p6_gn_diagonal_max_min"])
    worst=max(float(x["p6_gn_diagonal_max_min"]) for x in ns if x["p6_gn_diagonal_max_min"])
    pairs=median(float(x["nonbonded_pairs"])/float(x["all_dense_pairs"]) for x in ns)
    wr(N/"P340_Convergence_Analysis.md",f"""
# L-BFGS-B 实际收敛

{len(f)}/{len(prof)} 请求进入求解器。记录 {total("nfev"):,} 次目标、{total("gradients_from_FG"):,} 次 FG 请求、{total("line_search_fg"):,} 个 FG_LNSRCH 试探、{total("nit"):,} 个接受迭代。观测异常线搜索终止 {total("line_search_fails")}。试探次数与行搜索区间数分开，已接受迭代含不止一次试探的情况。任务计数基于实际 SciPy reverse-communication 整数码。终止分布为 {dict(Counter(r["task"] for r in f))}。相对 f 达标单独触发早停，不能等同于投影梯度达标。 [逐结构](P340_LBFGSB_Profile.csv)

Gauss–Newton 近似的对角尺度比中位 {cond:.3g}，最大 {worst:.3g}。这是对所选残差构造的尺度诊断，未估计真实非凸 Hessian 全谱。两个有限差分步长的差异和分支签名在条件表。实际非键距离槽/稠密矩阵的中位占比 {pct(pairs)}，值得以冻结目标测试精确的需求裁剪。 [数值条件](P340_Numerical_Condition.csv)
""")
    gtot=sum(float(r["target_s"] or 0) for r in v)
    gffi=sum(float(r["helper_s"] or 0) for r in v)
    x=[]
    for name in ("native","D01","P6_vector","P6_joint","P6_diagonal","trust_constr_probe"):
        z=[r for r in ss if r["arm"]==name]
        x.append(f'| {name} | {len(z)} | {sum(float(r["stage2_wall_s"] or 0) for r in z):.3f} | {sum(r["native_same_physics_gate"]=="True" for r in z)} | {sum(r["symmetric_structure_match"]=="True" for r in z)} | {sum(r["exact_final_x"]=="True" for r in z)} |')
    wr(N/"P340_Objective_Gradient_Analysis.md",f"""
# Force-field 目标与梯度

{sum(int(r["calls"]) for r in v)} 次实际 GFN 调用包含 {gtot:.2f}s 全目标构建和 {gffi:.2f}s helper。vendor 发生在 Stage2 之前，构建有限拓扑角键目标，Stage2 数值导数没有调用其力。原生 NBF、参数文件及 C/Fortran 路径分离；ABI 内参数解析、静电负载与索引子函数单独计时未核查。P314 的实测中 NBF Python 约占 1.95%，vendor 36.11%。Stage3 OAM-S 使用独立邻居与力应力调用。 [逐请求](P340_GFNFF_Profile.csv)

6 个相同原生初始点的 Stage2 猜测。BFGS 原盒和上限保持。P6 解析和 P6 对角在相同物理目标上后验检查原生 f。trust-constr 的内部终止不同，仅作用于证伪的外部对照。原生目标恶化门按历史 P6 1% 或 1e−6，另报告精确 x 和结构比较。

| 臂 | n | Stage2 s | f 护栏通过 | 结构匹配 | x 逐位相同 |
|---|---:|---:|---:|---:|---:|
"""+ "\n".join(x)+"\n\n[求解器](P340_Solver_Comparison.csv) · [几何](P340_Geometry_Quality.csv)")
    wr(N/"P340_GO_STOP_Decision.md","""
# P340 裁决

放行一次保持物理目标、浮点累加、近邻几何与求解容差的消融。依据是相同 cocycle 时的精确不变量和实际需求的距离槽。求解器更换与历史梯度预条件没有独立候选资格。P6 joint 和 trust-constr 的几何测试出现不匹配。GFN 是前置一次性目标构建，未发现有独立力梯度评估可与它合并。行搜索的可见异常没有成为主要负载的证据。
""")
if __name__=="__main__":
    audit338();dag();numerics()
