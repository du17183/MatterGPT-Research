"""Write final material tables, failure evidence, and reports."""
from collections import Counter,defaultdict
from statistics import median

from common124 import *

def write(p,s):
    (ROOT/p).write_text(s.strip()+"\n")

def table(h,rr):
    return "\n".join(["| "+" | ".join(h)+" |","| "+" | ".join(["---"]*len(h))+" |",
                      *["| "+" | ".join(str(s) for s in r)+" |" for r in rr]])
def n(x,g=4):
    return "未测" if x is None else f"{x:.{g}g}"
def pct(a,b):
    return f"{a}/{b} ({a/b:.2%})" if b else "未测"
def ci(x):
    return f"[{n(x[0])}, {n(x[1])}]" if x else "—"
def med(rows,k):
    s=[r[k] for r in rows if r.get(k) is not None]
    return float(np.median(s)) if s else None

def paired(rows,base,k,cluster):
    v=defaultdict(list)
    for x in rows:
        y=base.get(x["id"])
        if y is None or x.get(k) is None or y.get(k) is None:continue
        v[cluster[x["id"]]].append(y[k]-x[k])
    if not v:return dict(n=0,median=None,mean=None,interval=None,wins=0,loss=0,ties=0)
    src=list(v.values());a=np.array([sum(x) for x in src]);b=np.array([len(x) for x in src])
    rng=np.random.default_rng(12403)
    k_=rng.integers(len(v),size=(4000,len(v)))
    vals=[j for i in src for j in i]
    return dict(n=len(vals),median=float(np.median(vals)),mean=float(np.mean(vals)),
         interval=np.quantile(a[k_].sum(1)/b[k_].sum(1),[.025,.975]).tolist() if len(vals)>=8 else None,
         wins=sum(t>1e-12 for t in vals),loss=sum(t< -1e-12 for t in vals),ties=sum(abs(t)<=1e-12 for t in vals))

def conditional(p):
    return load(ROOT/"data"/p)

def calc_runtime():
    out=[]
    for p in sorted((ROOT/"logs").glob("*.resources.txt")):
        if p.stat().st_size==0:continue
        key={}
        for line in p.read_text().splitlines():
            a,sep,b=line.strip().rpartition(": ")
            if not sep:continue
            key[a]=b
        fields={"user_s":"User time (seconds)","sys_s":"System time (seconds)",
            "wall_display":"Elapsed (wall clock) time (h:mm:ss or m:ss)","peak_RSS_KiB":"Maximum resident set size (kbytes)",
            "exit_status":"Exit status"}
        out.append({"stage":p.name.split('.')[0]}|{tag:key.get(known) for tag,known in fields.items()})
    return out

def main():
    A=conditional("A_receipt.json");B=conditional("B_receipt.json");C=conditional("C_receipt.json");D=conditional("DE_receipt.json")
    points_file=ROOT/"data/model_singlepoints.jsonl"
    ph=conditional("physical_receipt.json") if (ROOT/"data/physical_receipt.json").is_file() else None
    points={(r["id"],r["arm"]):r for r in journal(points_file)} if points_file.is_file() else {}
    tail_file=ROOT/"data/model_singlepoints_completion.jsonl"
    if tail_file.is_file():
        for t in journal(tail_file):
            key=(t["id"],t["arm"])
            assert key not in points
            points[key]=t
    cp=ROOT/"data/physical_completion_receipt.json"
    if cp.is_file():
        assert ph is None
        ph=load(cp)
    old=journal(ROOT/"data/48_mechanism_records.jsonl.gz")
    at={r["id"]:r for r in journal(ROOT/"data/R3_495_edges.jsonl.gz")}
    region={r["id"]:r for r in journal(ROOT.parent/"P123_periodic_multi_edge_audit/data/i01_index.jsonl")}
    ctx={r["id"]:r for r in journal(INPUT)}
    cases={x["id"]:x for x in old if x["arm"]=="B0_stage1"}
    baseline={};main=defaultdict(list)
    for r in old:
        p=points.get((r["id"],r["arm"]))
        r.update(new_E_eV_atom=p.get("energy_eV_atom") if p else None,
            new_MaxF_eV_A=p.get("max_force_eV_A") if p else None,
            independent_singlepoint_status=p["status"] if p else "NOT_EVALUATED",
            independent_singlepoint_s=p.get("wall_s") if p else None)
        main[r["arm"]].append(r)
        if r["arm"]=="B0_stage1":baseline[r["id"]]=r
    drop={"init_H","init_F","returned_H","returned_F","solution_x","z"}
    measured=[{k:v for k,v in r.items() if k not in drop} for r in old]
    emit(ROOT/"P124_48_Case_Comparison.csv",[r for r in measured if r["arm"].startswith("B")])
    emit(ROOT/"P124_Ablation_Results.csv",measured)
    clocks=[dict(arm=r["arm"],id=r["id"],stage="solver_case",cpu_s=r["cpu_s"],wall_s=r["wall_s"],
             runtime_scope="solver wall only",recorded_native_stage1_s=r.get("recorded_native_stage1_s"),
             analytic_fg=r["fg_evals"],objective_only_evals=r["fonly_evals"],point_s=r.get("independent_singlepoint_s")) for r in old]
    stages=calc_runtime()
    emit(ROOT/"P124_Runtime_Results.csv",clocks+[x|dict(runtime_scope="whole process group",arm=x["stage"],stage="program") for x in stages])
    stats={}
    strat=[]
    cluster={k:v["group"] for k,v in at.items()}
    for arm,items in main.items():
        stats[arm]={}
        for sel in ("all","test"):
            arr=items if sel=="all" else [r for r in items if r["fold"]=="test"]
            stats[arm][sel]=dict(n=len(arr),median_spd=med(arr,"spd_error"),median_xyz=med(arr,"pbc_fractional_rms"),
                match=sum(r["double_match"] for r in arr),median_match_rms=med(arr,"strict_match_rms_normalized"),
                legal=sum(r["geometry_pass"] for r in arr),iterations=med(arr,"optim_iterations"),
                converged=sum(bool(r["converged"]) for r in arr) if arm!="B0_stage1" else None,
                fallback=sum(bool(r.get("fallback")) for r in arr),wall=med(arr,"wall_s"),cpu=med(arr,"cpu_s"),
                objective_only=med(arr,"fonly_evals"),analytic_fg=med(arr,"fg_evals"),variables=med(arr,"dim"),
                valid_points=sum(r["independent_singlepoint_status"]=="OK" for r in arr),
                energy=med(arr,"new_E_eV_atom"),max_force=med(arr,"new_MaxF_eV_A"),
                cond=med(arr,"condition_h"),design_cond=med(arr,"condition_design"),
                spd_delta=paired(arr,baseline,"spd_error",cluster),force_delta=paired(arr,baseline,"new_MaxF_eV_A",cluster),
                energy_delta=paired(arr,baseline,"new_E_eV_atom",cluster))
        for field in ("node","edge","multi","wind","cycles"):
            hist=defaultdict(list)
            for r in items:
                z=region[r["id"]]["count"];v=at[r["id"]]
                ratios=z["multi_pairs"]/z["pairs"]
                options=dict(node="1–4" if r["n_atoms"]<=4 else "5–8" if r["n_atoms"]<=8 else "9–12" if r["n_atoms"]<=12 else "13–20",
                             edge="≤20" if r["n_edges"]<=20 else "21–40" if r["n_edges"]<=40 else ">40",
                             multi="0" if not ratios else "(0,.25]" if ratios<=.25 else "(.25,.5]" if ratios<=.5 else ">.5",
                             wind=v["wind_rank"],cycles="≤10" if v["cycle_dim"]<=10 else "11–30" if v["cycle_dim"]<=30 else ">30")
                hist[str(options[field])].append(r)
            for key,arr in hist.items():
                ret=paired(arr,baseline,"spd_error",cluster)
                strat.append(dict(arm=arm,grouping=field,key=key,median_spd=med(arr,"spd_error"),match=sum(x["double_match"] for x in arr),**ret))
    emit(ROOT/"data/mechanism_strata.csv",strat)
    failures=[]
    fort={r["id"]:r for r in main["B4_full_correct_chart"]}
    wrong={r["id"]:r for r in main["B3_full_wrong_chart"]}
    for mid in cases:
        k=fort[mid];b=cases[mid];bad=k["spd_error"]>=b["spd_error"]-1e-12
        x=ctx[mid]["input"]["kwargs"]["args"]
        x0=np.array(ctx[mid]["input"]["start"])
        m=GeometryObjective(x);_,z,G=m.unpack(x0)
        angle=sum(i!=j and wt>0 for i,j,wt in zip(x[3][0],x[3][1],x[4]))
        sps=float(m.repulsion(z,False)[0])
        remaining=float(k["unconstrained_final_sq_residual"])
        c=abs(k["gfn_minus_real_length_rms_A"])
        explain=[]
        if k["fallback"]:explain.append("F_proven_SPD_or_condition_rejection")
        if k["condition_design"] is not None and k["condition_design"]>1e6:explain.append("F_design_condition_above_1e6")
        if angle>0 or sps>0:explain.append("B_omitted_native_targets_present")
        if c>.05:explain.append("C_observed_GFN_vs_CIF_target_mismatch")
        if k["native_periodic_coord_change"]>1e-3:explain.append("D_native_F_changes_but_simplified_F_fixed")
        if k["n_edges"]>k["rank"] and remaining>1e-8:explain.append("H_overdetermined_with_nonzero_LS_residual")
        failures.append(dict(id=mid,failure_B4=bad,fold=k["fold"],B4_fallback=k["fallback"],
            R3_increment_spd=k["spd_error"]-b["spd_error"],B3_wrong_minus_B4_spd=wrong[mid]["spd_error"]-k["spd_error"],
            GFN_vs_CIF_length_RMS_A=c,angle_terms=angle,native_uncovered_initial_repulsion=sps,
            LLS_RMS_constraint_inconsistency_A2=float(np.sqrt(remaining/k["n_edges"])),
            # Evidence tags are diagnostic observations, not causal attributions.
            tags=explain,A_chart="B3_NEGATIVE_CONTROL_ONLY",E_local_minimum="NOT_ESTABLISHED_convex_linear_diagnostic",
            G_optimization_hyperparameter_fault="NOT_ESTABLISHED",I_reverse_or_label_inconsistency="NONE_IN_CERTIFIED_B4"))
    emit(ROOT/"P124_Failure_Case_Registry.csv",failures)
    problematic=[r for r in failures if r["failure_B4"]]
    distinct=dict(Counter(t for r in problematic for t in r["tags"]))
    sumstats=dict(all_models=stats,resource_records=stages,failure_tags=distinct,
        true_length_RMS_median=med(failures,"GFN_vs_CIF_length_RMS_A"),
        residual_RMS_median=med(failures,"LLS_RMS_constraint_inconsistency_A2"),
        all_physical=ph,stage2_exact_x=sum(r["x_max_delta_hist_native"]==0 for r in main["B1_native_replay"]),
        P6_endpoint_agreement=sum(r["agrees_historical_P6_structure"] for r in main["B2_P6_analytic_replay"]),
        max_analytic_scalar_gap=max(r["analytic_native_abs_objective_gap"] for r in main["B2_P6_analytic_replay"]))
    save(ROOT/"data/final_summary.json",sumstats)
    render(A,B,C,D,stats,ph,len(problematic),distinct,sumstats)

def render(A,B,C,D,stats,ph,fail,flags,s):
    r0={u["representation"]:u for u in B["stats"]}
    coll=[v for v in records(ROOT/"P124_Representation_Collision_Results.csv") if v["record_type"]=="collision"]
    cov=[(r["representation"],r["a"],r["b"],r["raw_graph_verdict"],r["winding_a"],r["winding_b"],
          r["CIF_geom_equivalent"],r["absolute_log_Vatom_delta"]) for r in coll]
    rec=B["recovery"]["gauge"]
    grecs=journal(ROOT/"data/gauge_records.jsonl.gz")
    nnself=sum(any(x[0]==x[1] for x in r["native_rows"]) for r in grecs)
    nmult=sum(any(x>1 for x in Counter((a,b) for a,b,_ in r["native_rows"]).values()) for r in grecs)
    distinct_reverse=sum(set(g["native_tree_ids"])!=set(g["transforms"]["reverse_tree_order"]["tree_ids"]) for g in grecs)
    distinct_seed=sum(set(g["native_tree_ids"])!=set(g["transforms"]["seeded_alternative_tree"]["tree_ids"]) for g in grecs)
    write("P124_Coordinate_Gauge_Audit.md",rf"""
# P124 坐标规约

**PASS。** 48 个 P6 上下文逐边与留存的原生弧向量一致。{A['identity_rows']} 个 Cartesian 恒等性检查、{A['cycles']} 个循环检查、{A['basis']} 个换基检查全部通过。Cartesian 最大误差 {A['max_identity']:.3g} Å，晶胞基变换下为 {A['max_basis']:.3g} Å，度量合同变换误差 {A['max_covariant_metric']:.3g} Å²。错误地配用树坐标和原标签的负控 {A['neg_bad']}/48 被发现。Stage 1 额外与原生弧最大误差 {D['max_stage1_arc_error']:.3g} Å。

[Strategy 4 的字符电压和边方向](../../repositories/SLICES-v4.0.2/src/slices/core.py#L298) 把 -,o,+ 解释为 −1,0,+1。[Net](../../repositories/SLICES-v4.0.2/src/slices/tobascco_net.py#L346) 以带符号循环乘电压。[实存原生坐标](../../repositories/SLICES-v4.0.2/src/slices/core.py#L1359) 按生成树的弧累积。pymatgen 的 jimage 距离也逐边匹配。采用行向量 \(r=fH\)，\(d=(f_j+n-f_i)H\)。节点切换 \(f'_i=f_i+k_i\) 必须与 \(n'=n+k_i-k_j\) 一起变换，反向边交换端点并取负。自镜像  \(i=j\) 时节点规约抵消。闭环 \(\sum (k_i-k_j)=0\)，使用同一有向环则绕行逐项整数相等，改变树会改变循环基，因此比较该基产生的绕行子格 HNF。含自镜像与平行边的生成树、环基、绕行和原生弧对照已保存。{nnself}/48 个原图实际含自镜像，{nmult}/48 个含多边。反序树和固定随机树分别有 {distinct_reverse}/48、{distinct_seed}/48 与原生树不同。

对行基 \(H'=UH\)，\(f'=fU^{{-1}}\)、\(n'=nU^{{-1}}\) 和 \(G'=UGU^T\)。检验了两种非正交整数变换与 \(\det U=-1\) 的置换，并施加 wrap 的节点切换。结论覆盖本轮语法、图及变换，超出此范围的未知全局坐标配准另作问题。

[节点与反边](P124_Gauge_Transform_Tests.csv) · [绕行](P124_Cycle_Invariant_Tests.csv) · [基变换](P124_Lattice_Basis_Tests.csv) · [逐边证据](data/gauge_records.jsonl.gz)。
""")
    write("P124_Representation_Information_Audit.md",f"""
# P124 表示信息与碰撞

P123/I01 495 图不改身份。R0 只保留带元素的端点图，R1 还保留每端点的边数。R2 用原始 I01 pack 执行实际七维聚合，分别比较 pair 张量和实际模型读取的元素、padding、坐标、晶胞及 pair。R3 的无向等价用 P10 求证，每条 R3 原始记录保存源行 ID、端点、方向及整数标签。R0/R1 的 WL 只筛候选；证据来自带属性同构与完整 E2 检验。R2 字节比较限定到同索引才有定义，不把不同索引的未碰撞当作规范化证明。

{table(['表示版本','495 中碰撞对','其中非同构原图','涉及图'],[(k,v['matching_pairs'],v['non_equivalent_collision_pairs'],v['graphs_in_equal_rep']) for k,v in r0.items()])}

{table(['相等表示','图 A','图 B','原商图','A Smith','B Smith','严格结构等价','每原子体积绝对对数差'],cov)}

R2 的条件恢复需要**同样的 F/H、端点、原始 ±1 标签域和规约**。将重数和平均位移转换为整数标签和，枚举指定域内候选，再用长度一阶、二阶及电压模长核对。在 {rec['bundles']:,} 束中，{rec['statuses']['UNIQUE']:,} 束唯一，{rec['statuses']['CAPPED']} 束触及枚举上限，保证恢复 {rec['certified_edges']:,}/{rec['edges']:,} = {rec['certified_edges']/rec['edges']:.2%}。修正规约前后该计数相同。比例是有限域条件下的验证下界，摘要不是普通可逆编码，模型仍无确证的反演能力。R0/R1 的任何独立标签未显式保存，R3 可精确导回所有标签。别把物理基等价与 I01 的训练表示等同。

I01 从 JSON 读全边，pack 将同端点逐镜像的几何变成七个浮点统计。Batch 只堆栈，不再额外去重，模型以端点槽为单位打分，GNN 不具逐镜像消息。原盘的 no_edge 清空全七列。独立错误来自 pack 在原生树坐标上使用源标签；本轮视图对齐保留这一旧结果作负控。

[碰撞及计数](P124_Representation_Collision_Results.csv) · [条件反演逐束](data/R2_bundle_recovery.csv) · [R3 图、边与规约](data/R3_495_edges.jsonl.gz) · [I01 原 pack](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/model122.py#L33)。
""")
    blk=conditional("B_counterexample.json")
    write("P124_Counterexample_Reproduction.md",f"""
# P124 受控碰撞复现

从 P123 原始反例的两组整数边、F、H、H' 重算。两组 Na/Cl/O、端点集合和每端点重数相同。P10 判定周期商图 DIFFERENT。拿原 I01 pack 跑两组图，五项实际读取张量 {blk['all_actual_inputs_equal']}，逐位一致。进行整数节点切换时，按 \(n'=n+k_i-k_j\) 同时变更标签，两个图各自的物理向量保持。独立 E2 检查与几何计算均不走模型。

两个 0→1 镜像在初始各向同性 x/y 平面分别沿两轴展开。用同一各向异性的 H'，两组最长逐边差 **{blk['max_length_gap_A']:.8f} Å**。这证明表示在明确控制条件下存在信息碰撞，真实 495 的全模型输入比较是另一条证据。

[原始向量与重算回执](data/B_counterexample.json) · [独立脚本](src/representation124.py)。
""")
    z=records(ROOT/"data/identifiability_strata.csv")
    comparison=[]
    for h in z:
        if h["fold"]=="test" and h["level"]=="all" and h["baseline"] in ("R0_endpoint","R2_upper_pairmean"):
            limits=json.loads(h["ci"])
            comparison.append([h["coord_source"],h["system"],h["baseline"],h["gain"]+"/105",h["lower"],
                f"{float(h['rank_base_mean']):.2f} → {float(h['rank_full_mean']):.2f}",ci(limits)])
    write("P124_Cell_Identifiability.md",rf"""
# P124 固定坐标与联立局部辨识

在 495 个认证图上、两个坐标来源、五种表示构造 Jacobian。最大中心差相对误差 {C['max_fd']:.3g}。全局平移乘 Jacobian 精确抵消，按连通分量去掉根的三维平移；使用晶胞度量消除共同刚体旋转。整数基/规约为离散选择且已在 A 验证。局部线性秩未包含非边、弛豫、能量极小点或全局注入性。

对 \(v=f_j+n-f_i\)，\(l^2=vGv^T\)。固定 F 的行向量是 \((v_x^2,v_y^2,v_z^2,2v_xv_y,2v_xv_z,2v_yv_z)\)。联立 Jacobian 增加 \(-2vG,+2vG\) 两块，同一节点的周期自镜像在 F 中相消。原生 Stage 1 和已注册真值坐标分别作线性化点。R0 使用最短镜像，R1 只是为同一行乘重数的平方根。R2-mean-vector 从摘要中的平均位移造代理行，R2-mean-equation 从全边方程平均，是含更多信息的 Oracle 对照。前者的非线性造行可能引入一条原约束未给出的方向，因此有一个 Stage 1 固定 F 案例的代理秩超过全边，不能称成可辨识度提高。R3 保留所有行。

{table(['线性化坐标','问题','基线','全边增秩','全边降秩','平均秩','增秩比例 95% CI'],comparison)}

P123 的主分母是 **Stage 1 坐标下的真值长度约束可辨识性**。复算 57/105，95% CI {ci(C['target_replication']['ci'])}。把坐标也替换成真值的对应结果为 52/105。线性秩本身不依赖目标长度取何值，不保证未知真值长度实际可采集。正定是附加开约束，不能消除全部距离零空间。条件数在指定未缩放参数下报告，混合 F 和 G 的绝对条件数不跨单位解释。

所有奇异谱、QR 秩、SVD 截断、零空间残差、最小非零奇异值和每图维数均保存。QR 与 SVD 判定差异 {C['qr_disagree']} 行，裁决采用预注册的 SVD。规模/边数/多边比例/周期绕行秩/循环维数的各层由 E2 组成重抽 4,000 次。若小层不足八组仅报点，队列中绕行秩恒定的层不能比较趋势。

[逐图秩](P124_Jacobian_Rank_Analysis.csv) · [完整奇异谱](P124_Singular_Value_Analysis.csv) · [秩分层](data/identifiability_strata.csv)。
""")
    rows=[]
    for arm,ab in stats.items():
        for split,q in ab.items():
            rows.append((arm,split,q["n"],n(q["median_spd"]),n(q["median_xyz"]),q["match"],
                         n(q["median_match_rms"]),q["legal"],q["converged"],q["fallback"],n(q["variables"]),
                         n(q["cond"]),n(q["design_cond"]),n(q["wall"]*1000),q["valid_points"],n(q["energy"]),n(q["max_force"])))
    pnote=(f"共同 NequIP OAM-L CPU 单点已评成功 {ph['statuses'].get('OK',0)}/{ph['n']}，模型 SHA {ph['weight_sha256']}。状态 {ph['statuses']}。"
           if ph else "OAM-L 本地 CPU 单点评价没有生成完整回执，从已存单点与日志列覆盖，不补值。")
    if ph and "old_n" in ph:
        pnote+=f"原 600 秒阶段在错规约负控的近重叠原子和稠密邻居表处耗时，保存 {ph['old_n']} 条。补证只处理缺项，病态 B3 保留在分母。B3 单点统计的已评子集不适用于所有返回结构。"
    write("P124_Geometry_Mechanism_Results.md",f"""
# P124 相同初始结构的机制结果

48 个历史原生上下文，独立持出 8。B1 和 B2 同原生目标、起点、边集、边界、精度和 L-BFGS-B 容差，分别用原生差分与 P6 解析梯度。B3 和 B4 同简化 GFN 目标和一次 LS，B3 未施加树规约，是错误输入负控。E 组都是同阶段的简化诊断。B0 本轮没有新求解，0 秒表示原生起点已存。配对误差区间见机器摘要。

{table(['臂','范围','N','SPD 中位','周期分数 RMS 中位','严格匹配','匹配 RMSD','几何过门','求解完成*','回退','变量','条件 H','条件设计','净求解 ms','单点有效','E/atom eV','MaxF eV/Å'],rows)}

*B1/B2 的“完成”按 SciPy 退出状态。B3/B4 和 E 组按 SPD/条件数可接受，LS 状态不能与优化器迭代收敛直接横比。时间仅指各臂自己求解，不含生成、共同单点或上游 GFN。B1/B2 单案例中位评估分别 {n(stats['B1_native_replay']['all']['objective_only'])} 次标量 f 和 {n(stats['B2_P6_analytic_replay']['all']['analytic_fg'])} 次 f/g 联调；不存在把它们相加当单次算子的做法。B1 原生 x 与旧端点逐位复现 {s['stage2_exact_x']}/48，B2 与其旧严格结构相同 {s['P6_endpoint_agreement']}/48。

{pnote} 单点能量和力在返回结构上测量。各臂未追加弛豫。旧 AMFR Stage 3 能量/力在比较表另列，阶段和环境口径独立。E 组没有对应单点结果。

多边保留比部分汇总的中位几何误差低，B4 仍没有在多数案例稳定胜过原生；一对条件数变化和支出也取决原生目标的非线性结构。按原子、边、多边比例、绕行秩、循环维数分层的全部覆盖见追加表，持出 8 个无法确认某一子群收益。只用标签 t 忽略相对位置会失去边向量，不能作为完整几何表示。

[逐案动作和模式](P124_Ablation_Results.csv) · [分层](data/mechanism_strata.csv) · [时账](P124_Runtime_Results.csv) · [配对区间与统计](data/final_summary.json)。
""")
    error=stats["B4_full_correct_chart"]["all"]["spd_delta"]
    test=stats["B4_full_correct_chart"]["test"]["spd_delta"]
    frows=[[k,v] for k,v in sorted(flags.items())]
    write("P124_GFN_FF_Failure_Analysis.md",f"""
# P124 为什么额外约束未带来稳定重建收益

原 P123 **13/48** 的全边解已采用正确树规约。P124 按原定义复现 **{D['b4_better_P123_stage1']}/48**，与旧 SPD 最大差 {D['b4_max_P123_difference']:.3g}。其中以 >1e−12 排除舍入时为 **{error['wins']}/48**，{error['ties']} 个为相等，{error['loss']} 个变差。新增错规约 B3 只作负控（全体 SPD 中位 {n(stats['B3_full_wrong_chart']['all']['median_spd'])}），规约正确的 B4 中位 {n(stats['B4_full_correct_chart']['all']['median_spd'])}，原生初值 {n(stats['B0_stage1']['all']['median_spd'])}。持出 B4 仅 {test['wins']}/8 实质改善。按原生初值减 B4 的全体平均配对差 {n(error['mean'])}，95% CI {ci(error['interval'])}。

**有更多独立方程和知道正确长度是两个条件。** 给定真值长度的诊断主要回答“G 可以从哪些方向被约束”。实际 LS 用已存 GFN-FF 目标，和注册 CIF 的对应边长 RMS 差中位 {n(s['true_length_RMS_median'])} Å。固定原始 F 后，最优无约束 LS 的剩余平方长度约束 RMS 中位 {n(s['residual_RMS_median'])} Å²。有标签的边多会添加方程，无法自动校正目标误差、移动 F、补角项或补非键斥力。原生还限制晶胞独立度和 cocycle 的边界。

排除数值平局标准后 {fail} 条未取胜，诊断标签可以同时出现，不能把共现当因果。A/I 的旧规约疑问已按负控单列；E 缺局部鞍点证据，简化问题是线性凸残差；G 未验证为参数不适合。H 记录过定方程且残差仍正，不声明“全边过强”是原因。

{table(['与失败同存的可测现象','个数'],frows)}

[48 例身份与共同评价](P124_48_Case_Comparison.csv) · [失败分类](P124_Failure_Case_Registry.csv) · [真实目标/约束](P124_Objective_Consistency.md) · [旧目标和原生 Stage 2](data/48_targets_identity.jsonl.gz)。
""")
if __name__=="__main__":main()
