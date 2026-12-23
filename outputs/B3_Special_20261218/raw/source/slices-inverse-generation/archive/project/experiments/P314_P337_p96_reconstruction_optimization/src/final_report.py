"""Create machine-readable and manuscript-facing evidence from completed P314–P337 receipts."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from shutil import copyfile
from statistics import mean,median
import csv
import json
import re
from audit_stage import R,A,B,csv_write,quantile,table

M=R/"manifests"
F=R/"P337_final_report"
I=R/"P316_twenty_new_directions"

def read_csv(p):
    return list(csv.DictReader(p.open())) if p.is_file() else []
def read_json(p):
    return json.loads(p.read_text())
def fmt(x,n=3):
    return "未测" if x is None else f"{x:.{n}g}"
def finite(x):
    try:return float(x)
    except (TypeError,ValueError):return None
def write(p,text):
    p.write_text(text.rstrip()+"\n")
def hdr(title,body):
    return "# "+title+"\n\n"+body
def pc(x):
    return f"{100*x:.2f}%"
def p95(xs):
    return quantile(xs,.95)
def gstat(v):
    vals=[float(x["wall_ns"])/1000 for x in v if x["wall_ns"]]
    cpu=[float(x["cpu_ns"])/1000 for x in v if x.get("cpu_ns")]
    rss=[int(x["peak_worker_kib"]) for x in v if x.get("peak_worker_kib")]
    return dict(probe_rows=len(v),independent_cases=len(set(x["case_id"].split("/step")[0] for x in v)),
       p50_us=median(vals),p95_us=p95(vals),mean_us=mean(vals),mean_cpu_us=mean(cpu) if cpu else "",
       peak_worker_kib=max(rss,default=""),fail_rows=sum(x.get("correctness")=="False" for x in v))
def ci_ratios(v,a,b,seed=314337):
    d=defaultdict(lambda:defaultdict(list))
    for x in v:
        if x["arm"] in (a,b):
            d[x["case_id"].split("/step")[0]][x["arm"]].append(float(x["wall_ns"]))
    pairs=[]; keys=[]
    for key,chunk in d.items():
        if all(chunk.get(k) for k in (a,b)):
            pairs.append((median(chunk[a]),median(chunk[b])))
            keys.append(key)
    if not pairs:return []
    rnd=Random(seed)
    def reduce(ys):
        return 1-sum(k[0] for k in ys)/sum(k[1] for k in ys)
    boot=sorted(reduce(rnd.choices(pairs,k=len(pairs))) for _ in range(20000))
    return [len(pairs),reduce(pairs),quantile(boot,.025),quantile(boot,.975)]
def tg(out,rs,keys):
    return table(rs,keys) if rs else "未取得对应计时，详见实施阻断。"

spec=[
("CONDITIONAL_GO","compiled_parent","native_scan","ordered_each_path","stage2_pilots","algebra.py + ordered_stage2.c + e2e.py"),
("STOP","compiled_ordered","native_terms","numpy_ordered_prefix","stage2_pilots","ordered_stage2.c + objective_guard.py"),
("STOP","rank1","dense_recompute","partitioned_dense","stage2_pilots","stage2_pilots.py + objective_guard.py"),
("CONDITIONAL_GO","certified_contact_set","dense_all","explicit_per_probe","stage2_pilots","stage2_pilots.py"),
("INCONCLUSIVE","batched_dot","full_point","reuse_stencil_metric","stage2_pilots","stage2_pilots.py"),
("STOP","memo","native","small_lru","stage2_pilots","stage2_pilots.py"),
("STOP","metric_key_cache","convert_all","precomputed_constant_nonmetric","stage2_pilots","stage2_pilots.py"),
("STOP","exact_zero_column","scalar_zero_column","sparse_nnz","stage2_pilots","stage2_pilots.py"),
("CONDITIONAL_GO","stable_csr","native","streaming","gfn_pilots","gfn_pilots.py"),
("STOP","typed_arrays","text_native","array_copy","gfn_pilots","gfn_pilots.py"),
("CONDITIONAL_GO","hash_join","native_fixture","sorted_join","gfn_pilots","gfn_pilots.py"),
("STOP","periodic_edges","frozen_finite_27","", "direct_periodic","gfn_pilots.py"),
("CONDITIONAL_GO","cropped_native","frozen_full_nbf","", "gfn_component_effects","gfn_pilots.py"),
("CONDITIONAL_GO","typed_exact_hit","native_twice","raw_exact_hit","d14_pilots","cache_pilot.py"),
("IMPLEMENTATION_BLOCKED","vendor_selected_slots","vendor_full_payload","python_after_filter","gfn_support","gfn_pilots.py + dynamic symbols"),
("STOP","explicit_one_call","forced_two_calls","ase_native_cache","relax_pilots","relax_pilots.py"),
("STOP","guarded_skin_only","native_nequip_transform","ase_rebuild_sorted","neighbor_native_pilots","relax_pilots.py + neighbor_native.py"),
("STOP","cholesky_guard","ase_eigh","lapack_symmetric","relax_pilots","relax_pilots.py"),
("STOP","cached_graph_batch","scalar_model_calls","pyg_style_batch","relax_pilots","relax_pilots.py"),
("STOP","refit_reduced_eigh","projected_full_eigh","explicit_full_projector","relax_pilots","relax_pilots.py"),
]
formal=[
"对于树根 r，p[r]=0。按拓扑序对非根边 (u,v,e,s) 使用 p[v]=fl(p[u]±arc[e])。原生每条根路径相同左结合，沿深度归纳得到相同 FP64；重复前缀从多条路缩减到 O(n) 次加减。首个实际坐标探针逐位检查，未知拓扑退回。",
"保持 Gram 槽和原角、键索引顺序。对角项含固定 r 下限和 12 次幂，非对角项为加权平方误差。C 只保顺序，libm pow 和 NumPy 标量计算仍可能不同。",
"以 V=A B、B 的单元素扰动 ΔB 为输入，更新 V[:,c]+=A[:,j]Δ。该恒等式在实数成立，浮点直接重乘和局部加法可能不同。测目标与 1e−8 差分。",
"按扰动偏差界记录候选未覆盖对。若 d0−maxδr_i−maxδr_j≥cutoff 且分支裕量成立，可在整个差分盒排除。准备 O(qn)，按 q 个真实槽验证零漏取。",
"对每个盒差分 stencil 使用前缀相同的度量 G，对 arcs B×E×3 计算一批 Gram；np.einsum、共享度量单点循环是对照。未替换 SciPy 整体接口。",
"固定结构内以 FP64 参数字节键记忆目标值，安全范围含盒内输入、同一参数上下文；一个轨迹结束即清空。比较容量 32 的 LRU 和无界缓存，命中是主要量。",
"按初始度量 identity、lattice_type 和改变度量的前 d 个参数编译可缓存键。相同 cocycle stencil 的最强已知基线直接复用固定 G，不涉及全局状态。",
"检查 A 对应未知 cocycle 的列全部严格为零才允许消元。忽略近零近似，检查 735 个真实列和各候选名义参数自由度。",
"有限 27 单元有向边按原生模板枚举，状态为 survivor→单元位置映射与 CSR 两趟游标；稳定邻接名次只保留原前 19 并保留中心边方向。原 NB 文本逐字节验算。",
"参数名、元素原子序和 20×N 邻接固定，直接传 int32 contiguous 缓冲到 frozen C 初始化入口。使用相同 vendor 和全量返回。",
"从原厂输出到中心槽采用有向键字典，优先前向 hit 再反向并保留第一条；对角值与角和权重维持原始导出次序。",
"商图直接携整数像移进 from_periodic_edges，与 27 宫格近似定义单独双端比较。原中心边带像移匹配逐行登记，禁止改变 GFN-FF 参数以取得一致。",
"以全部中心边端点为种子对邻接执行无向连通闭包，将无关分量重编号并剪掉。相同中心键的匹配与权重受全局力场状态影响，只有整个目标张量相等才可称无损。",
"严格键为有序原子序、邻接张量、dtype/shape/字节和不变 vendor 配置；测试中配置单一，生产设计必须把参数摘要、源码和标志加入 key。历史 graph SHA 只负责挑选查询。",
"把有用的中心键与角编号穿过 vendor 算子边界以只物化需要结果。已安装 C 接口只有 sizes/copy/copy_pbc，无候选键列表和分量输出选择。",
"ASE calculator 对不变状态缓存统一 forces/stress 结果。对照 forced 两次、cache 读取和显式一次，页码记录真实 OAM-S 前向。",
"以 skin 扩大近邻集，晶胞更新 A 与残余位移 r 的界为 σmin(A)(rcut+skin)−2 max||r||>rcut，否则回退。PBC 镜像表示变更退回。校验邻居集合与模型力应力。",
"在 H SPD 时，ASE abs-eigen 的步长 H⁻¹f 可由 Cholesky 解得；非 SPD 回退本征。真实扩胞 Hessian 比数值容差并观察误差，保留同价性失败。",
"offset 节点与图 batch tensor 后同一 OAM-S 批计算，按 frame 读回能量、力和应力。逐图与 reset/重建做强对照。禁止用其它势替代算子。",
"对三方向纯平移向量 T，Q=null(Tᵀ)，比较 Q(QᵀHQ)⁻¹Qᵀf 与全空间方向投影；存在 H 的跨块或数值放大时不能假定等价。",
]
next_ideas=[
("N01","GFN","中心局部目标对全局电荷扰动的可证偏差界","固定 GFN 结果与有限场扰动对比；冻结参数/原子域"),
("N02","GFN","本地电荷线性解的条件数和残差驱动后端选择","CC 线性系统的 Jacobian 可读取才测"),
("N03","GFN","周期拓扑参数构建的成本分类器和拒判","按复杂度预测重建用时和 90 秒尾部风险；不得跳过有效结构"),
("N04","GFN","多尺寸超胞目标收敛的上下界","27 区域外影响由真实参数目标收敛验证；区别永久切到 periodic API"),
("N05","GFN","对称轨道中 GFN 目标的可验证参数共享","叠加实际中心边目标的周期和元素标记"),
("N06","GFN","分布式可重现目标检查点与中断续算","native 安全挂起边界及确定性返回，区别跨请求缓存"),
("N07","Stage2","目标域内可行路径的约束区间认证","证明找到的 x 满足盒、晶胞 SPD 和成对几何；不删目标项"),
("N08","Stage2","取值尺度控制的混合绝对相对差分","仅在预注册质量合同下比较；区别列秩一计算"),
("N09","Stage2","可认证目标下降停止和残差反校准","用误差界决定早停；要求原生结果等价或同一质量合同"),
("N10","Stage2","各向异性信赖域与晶胞条件数","新的求解器 vs 原 L-BFGS-B/P6 解析导数"),
("N11","Stage2","连续化推断负载并预测原生求解尾时延","用独立校准验证风险分类；不改变目标"),
("N12","Stage2","约束解集的证书校验器","有限差分路径完整重建 vs 外部可验证证书"),
("N13","Stage2","结构目标上同伦 continuation","额外迭代需在相同预算和端点护栏下胜过原生和固定重启"),
("N14","Stage2","晶胞 Cholesky 尺度作为状态重参数","用相同修正容差与旧 RP-QTFG 去重审计，不把尺度更改当无损"),
("N15","Stage3","以位移和应力反馈分配几何松弛迭代","检验尾部结构和独立势，区别固定数值维数约简"),
("N16","Stage3","力场 cutoff 边缘的归约误差证书","检测图相同但 sum 顺序改变时的输出，区别 skin 近邻复用"),
("N17","Stage3","不同力场与固定势子空间的局部一致性诊断","先核实无原生证明；只做评价可复现性控制"),
("N18","Stage3","高对称应变方向受力相关的步态选择","座标应变动态决策；不预设物理质量"),
("N19","全路径","低秩/慢故障差异化的结果身份断言","依靠真实失败标注构造保证不增删成功的判定器"),
("N20","全路径","系统 CPU 调度中的不确定长任务隔离","固定 90 秒与前台完成顺序，须以冻结失败队列作端到端测量"),
]
def source_rows():
    by={}
    for name in {"stage2_pilots","gfn_pilots","relax_pilots","d14_pilots","neighbor_native_pilots"}:
        by[name]=read_csv(M/(name+".csv"))
    return by

def sha_file(p):
    return sha256(p.read_bytes()).hexdigest()

def resource_table():
    report=[]
    for f in sorted((R/"logs").glob("*.resources.txt")):
        values={}
        for line in f.read_text().splitlines():
            if ": " not in line:continue
            k,v=line.strip().split(": ",1)
            values[k]=v
        report.append(dict(phase=f.name.removesuffix(".resources.txt"),
                    wall=values.get("Elapsed (wall clock) time (h:mm:ss or m:ss)",""),cpu_user_s=values.get("User time (seconds)",""),
                    cpu_system_s=values.get("System time (seconds)",""),max_rss_kib=values.get("Maximum resident set size (kbytes)",""),
                    gpu_hours=0,exit=values.get("Exit status",""),receipt=f"../logs/{f.name}"))
    return report

def extras_lines():
    gfn=read_csv(M/"gfn_support.csv")
    ds13=read_csv(M/"gfn_component_effects.csv")
    g14=read_csv(M/"d14_history_groups.csv")
    obj=read_csv(M/"objective_guard.csv")
    dw=read_json(F/"confirmation/summary.json")
    h=dw["paired"]["R/N"]["overall"]
    n17=read_csv(M/"neighbor_native_guard.csv")
    st=read_csv(M/"stage2_support.csv")
    subset=lambda k:[r for r in obj if r["mode"]==k]
    n_good=lambda k:sum(r["bitwise"]=="True" for r in subset(k))
    maxfd=lambda k:max(float(r["max_fd_error"]) for r in subset(k))
    compact=lambda k:[sum(int(r[q]) for r in st if r["direction"]==k) for q in ("selected","possible")]
    edges=sum(int(v["center_bonds_in_payload"]) for v in gfn)
    total=sum(int(v["bonds"]) for v in gfn)
    fast=sum(float(v["cropped_ns"]) for v in ds13)
    slow=sum(float(v["full_ns"]) for v in ds13)
    return [
       f"开发集 62/62 坐标逐位一致。36 个留出请求全臂完成，26 个成功 CIF 身份一致，状态、几何诊断和已记录原生求解器目标调用数均 36/36 一致。累计耗时 {h['baseline_total_s']:.2f}→{h['candidate_total_s']:.2f}s，减少 {pc(h['wall_reduction'])}（95% CI {pc(h['lower'])} 至 {pc(h['upper'])}）。P6 稠密子程序速度区间重叠，8 条 CIF 身份不同，1 条状态改变。仅放行到工程候选。",
       f"62 个完整目标 stencil 中 {n_good('compiled_ordered_objective')}/62 位级一致。最大有限差分绝对差 {maxfd('compiled_ordered_objective'):.3g}；累加即使同序仍有幂实现差异。端点替换停止。",
       f"弧矩阵最大绝对误差仅 3.55e−15，但完整目标只 {n_good('plus_rank1_objective')}/62 位级一致。含病态样本的有限差分最大绝对差 {maxfd('plus_rank1_objective'):.3g}，主门失败。绝对极值受目标重尾放大，详见逐结构记录。",
       f"56 个真实 stencil 中活动集合逐一相同，验算前保留 {compact('D04')[0]}/{compact('D04')[1]} 对。全路径加速未确认；一阶近邻活跃区与 P6 已有解析求解重叠。",
       "62 个真实 Gram 子式，批量矩阵乘与逐点算子在此面板相同。SciPy 反向通信和最终几何路径未替换，完整收益未核实。",
       "8 个真实求解、3 种实现，均 5,155 次调用和 5,155 次实算，精确缓存零命中。各臂依次运行，表面计时改善不能归因于缓存。",
       "局部位级一致。固定度量预计算比参数缓存更小，继续构造字典无益。",
       f"实际 {compact('D08')[1]} 个候选列中严格零列 {compact('D08')[0]}。未删除变量，优化收益为零。",
       f"{len(gfn)} 个真实 NBF 文本及中心键槽逐字节一致。NBF 构造成本只占 P314 总时间约 1.95%，整个 P96 工程接入待证。",
       "63 组解析输入相同，另 3 组执行 frozen vendor 后完整字典相同。原生文本解析只占约 0.02%；直接接口可用，实际整体收益太小。",
       "63 个目标测试中 Gram、索引与权重逐位一致。不同检索策略以同一份实际 vendor tape 对比；冻结 P96 目标装配的独占时间很小。",
       "6 个真实结构的原生 periodic 调用均运行；中心键只定位 2–44 条，已匹配键的目标绝对差最高 1.076。端点回放没有放行。",
       f"{sum(int(v['component_keep'])<int(v['n']) for v in gfn)}/{len(gfn)} 才有可裁剪分量。6 组全保留对照中中心目标 Gram、角槽及权重逐位一致，核算 native 总耗时减少 {pc(1-fast/slow)}。未证明全局电荷或中心目标之外的原厂字段相同，完整端点合同未验证，不能直接替换。Fortran bond-sum 警告保留。",
       f"历史 8100 请求中 exact raw 重复余量 1042。另在 128 个重复图预选组、{len(g14)} 真实请求中严格签名较 raw 仅新增 {sum(r.get('typed_repeat')=='True' and r.get('raw_repeat')=='False' for r in g14)} 次命中，8 对 vendor 重复 hash 对比相同。此富集比例不能推广到全体或新生成。",
       f"实际完整导出含 {total} 条键，其中 {edges} 条匹配中心键（仅键计数 {pc(edges/total)}，角保留率另待证）。局部 Python 输出包装量化，C 接口没有按目标槽过滤的选择器。",
       "12 个真实阶段几何，冻结 ASE cache 内一个力势调用已同时得到力和应力。显式合并没有减少相对原生前向。",
       f"{len(n17)} 个真实阶段输入叠加小扰动，边集合全对、顺序全变，最大力分量差 {max(float(r['force_max_abs']) for r in n17):.5g} eV/Å。原生 matscipy 比 ASE 参考快得多，严格力输出门失败。",
       "12 个实际结构中的 46 个 ASE BFGS 采样步，Cholesky 最大步长差约 3.0e−10，超过 1e−10 门，1 个步骤组出现重现偏差；没有 CIF 准入证据。",
       "6 双图批次, 四组局部重复计时。4/6 批的属性输出差超过 1e−5，最大拼接字段差约 0.00272，冻结模型换批导致的差异未通过。",
       "46 个真实 Hessian 样本有 1 个超出 1e−8 步长等价门，最大偏差 6.89e−8。坐标正交投影不能自动保持变胞拟牛顿路径。",
    ]

def files_manifest(folder,name="SHA256SUMS",exclude=()):
    paths=[p for p in folder.rglob("*") if p.is_file() and p.name!=name and p.name!="SHA256SUMS"
           and "__pycache__" not in p.parts and not any(x in p.relative_to(folder).parts for x in exclude)]
    write(folder/name,"\n".join(f"{sha_file(p)}  {p.relative_to(folder)}" for p in sorted(paths)))

def main():
    registry=read_csv(I/"P316_20_Directions_Registry.csv")
    confirmation=read_json(F/"confirmation/summary.json")
    RN=confirmation["paired"]["R/N"]["overall"]
    RM=confirmation["paired"]["R/M"]["overall"]
    native=confirmation["quality"]["N"]
    optimized=confirmation["quality"]["R"]
    matrix=confirmation["quality"]["M"]
    strict=optimized["same_status"]==36 and optimized["same_cif"]==36 and optimized["same_geometry"]==36
    engineering=strict and RN["lower"]>0 and RN["wall_reduction"]>=.1
    if not engineering:raise RuntimeError("Current conclusions must be reviewed before reporting a changed gate")
    ledger=source_rows()
    summaries=[];checks=[];performance=[];statuses=[]
    details=extras_lines()
    for i,r in enumerate(registry):
        ident=r["id"]
        status,arm,ref,strong,source,implementation=spec[i]
        folder=R/(r["phase"]+"_direction_"+f"{i+1:02}")
        folder.mkdir(exist_ok=True)
        v=[x for x in ledger.get(source,[]) if x["direction"]==ident]
        candidate=[x for x in v if x["arm"]==arm]
        result=dict(r,verdict=status,scope="CPU pilot",candidate=arm,reference=ref,strongest_tested_control=strong,
            evidence=f"../manifests/{source}.csv",pilot_structures=len({x["case_id"].split("/step")[0] for x in candidate}),
            candidate_failed_probe_rows=sum(x.get("correctness")=="False" for x in candidate))
        timing=[]
        keys=sorted({x["arm"] for x in v})
        for k in keys:
            stat=gstat([x for x in v if x["arm"]==k])
            timing.append(dict(direction=ident,arm=k,**stat))
        first=ci_ratios(v,arm,ref)
        second=ci_ratios(v,arm,strong)
        if not v:
            raw=read_csv(M/(source+".csv"))
            result["pilot_structures"]=len(raw)
            if ident in ("D12","D13"):
                for rr in raw:
                    ca=("wall_ns" if ident=="D12" else "cropped_ns")
                    cv=float(rr[ca])/1000
                    timing.append(dict(direction=ident,arm=arm,case_id=rr["case_id"],p50_us=cv,p95_us=cv,mean_us=cv,probe_rows=1,independent_cases=1))
                    if ident=="D13":
                        cv=float(rr["full_ns"])/1000
                        timing.append(dict(direction=ident,arm=ref,case_id=rr["case_id"],p50_us=cv,p95_us=cv,mean_us=cv,probe_rows=1,independent_cases=1))
            v_for_write=[dict(direction=ident,**x) for x in raw]
            checks.extend(dict(direction=ident,case_id=x.get("case_id"),arm=arm,
                numeric_error=x.get("error",x.get("max_diff","")),correctness=x.get("exact",x.get("certified","BLOCKED")),evidence=result["evidence"]) for x in raw)
        else:v_for_write=v
        if first:result.update(paired_n=first[0],local_reduction=first[1],local_ci_low=first[2],local_ci_high=first[3])
        if second:result.update(strong_paired_n=second[0],strong_local_reduction=second[1],strong_ci_low=second[2],strong_ci_high=second[3])
        if ident=="D01":result.update(heldout_n=36,heldout_reduction=RN["wall_reduction"],heldout_ci_low=RN["lower"],heldout_ci_high=RN["upper"])
        result["finding"]=details[i]
        if not timing:timing=[dict(direction=ident,arm=arm,status=status,reason=details[i])]
        local_checks=[dict(direction=ident,case_id=x["case_id"],arm=x["arm"],repeat=x.get("repeat"),
              correctness=x.get("correctness","STAGE_ONLY"),numeric_error=x.get("numeric_error"),evidence=result["evidence"]) for x in v]
        if not local_checks:local_checks=[x for x in checks if x["direction"]==ident]
        else:checks+=local_checks
        performance.extend(timing)
        summaries.append(result)
        statuses.append(dict(direction=ident,pilot_cases=result["pilot_structures"],baseline=r["strong_baseline"],status=status,
            end_to_end="36 对，完整 P96" if ident=="D01" else "未放行至完整确认",
            successful_cif_same="26/26" if ident=="D01" else "未测",
            finding=details[i]))
        evidence=f"[逐条实验](../manifests/{source}.csv)"
        write(folder/"Algorithm.md",hdr(r["name"],formal[i]+"\n\n实测入口 "+r["hotspot"]+"。主要终点 "+r["main_metric"]+"。\n\n[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)"))
        write(folder/"Implementation.md",hdr("独立实现",f"源码 {implementation}，位于本轮 src。对照定义为 {r['strong_baseline']}。实际独立的计时臂数为 {len(keys) or len(set(x['arm'] for x in timing))}。受 ABI 或质量门限制时，未执行的强臂不填结果。\n\n{evidence} · [本地来源](../P314_p96_source_and_runtime_audit/P314_P96_Source_Audit.md)"))
        base_rows=[x for x in v_for_write if x.get("arm")!=arm]
        csv_write(folder/"Baseline_Results.csv",base_rows)
        csv_write(folder/"Correctness_Results.csv",local_checks)
        csv_write(folder/"Performance_Results.csv",timing)
        write(folder/"Failure_Analysis.md",hdr("失败和覆盖范围",f"{details[i]}\n\n核心风险 {r['risk']}。原始 84 份计时包含所有失败；只对到达对应子阶段的输入执行算子验证。没有到达该阶段不能视为方法有效。D10 首轮元素枚举报错和 D17 张量不连续的诊断保留在日志。"))
        local_perf=tg(folder,timing,[("arm","实际对照"),("independent_cases","结构数"),("p50_us","P50 µs"),("p95_us","P95 µs"),("fail_rows","失败观察数")])
        write(folder/"Compute_Cost.md",hdr("实测计时和成本",f"{local_perf}\n\nGPU·h 0。同模组多个方向共享进程，方向级总 CPU 不能从模块时间切片相加。循环观测不是独立结构。微基准计时不代表 P96 全路径。\n\n[模块资源收据](../P337_final_report/P337_Compute_Cost_Summary.md)"))
        write(folder/"GO_STOP_Decision.md",hdr("阶段裁决",f"**{status}**。{details[i]}\n\n该结论的证据限于登记的验证范围。\n\n{evidence}"))
        files_manifest(folder)
    csv_write(F/"P337_20_Directions_Comparison.csv",summaries)
    csv_write(F/"P337_Performance_Results.csv",performance)
    csv_write(F/"P337_Correctness_Results.csv",checks)
    csv_write(F/"P337_Quality_Guardrails.csv",statuses)
    for src,dest in [(A/"P314_P96_Source_Audit.md","P337_P96_Source_Audit.md"),(A/"P314_Call_Graph.md","P337_Call_Graph.md"),
              (A/"P314_Stage_Timing.csv","P337_Stage_Timing.csv"),(B/"P315_Amdahl_Analysis.csv","P337_Amdahl_Analysis.csv"),
              (I/"P316_20_Directions_Registry.csv","P337_20_Directions_Registry.csv"),(I/"P316_Literature_Audit.md","P337_Literature_Novelty_Audit.md"),
              (I/"P316_Algorithm_Definitions.md","P337_Algorithm_Definitions.md")]:
        copyfile(src,F/dest)
    profile=(A/"P314_CPU_Profile.md").read_text()
    profile=profile.replace("](P314_","](../P314_p96_source_and_runtime_audit/P314_")
    write(F/"P337_CPU_GPU_Profile.md",profile+"\n"+(A/"P314_GPU_Profile.md").read_text()+
       "\n原始逐阶段、端点、内存和失败表位于 [P314](../P314_p96_source_and_runtime_audit/)。")
    bottle=(B/"P315_Top3_Bottlenecks.md").read_text()+"\n"+(B/"P315_Optimization_Headroom.md").read_text()
    bottle=bottle.replace("](P315_","](../P315_bottleneck_confirmation/P315_").replace("](intervention_receipt.json","](../P315_bottleneck_confirmation/intervention_receipt.json")
    write(F/"P337_Bottleneck_Analysis.md",bottle+
        "\n干预表与收据位于 [P315](../P315_bottleneck_confirmation/)。三种干预都是锁定状态的计算诊断。")
    ratings={k:sum(x["verdict"]==k for x in summaries) for k in sorted({r["verdict"] for r in summaries})}
    write(F/"P337_20_Directions_Results.md",hdr("20 项结果",f"{ratings}。完整结论以每项质量合同为准。\n\n"+
         "\n".join(f"- [“{r['name']}”](../{r['phase']}_direction_{r['id'][1:]}/GO_STOP_Decision.md) · {r['verdict']}。{r['finding']}" for r in summaries)))
    csv_write(F/"P337_Next_20_Directions_Registry.csv",[dict(id=k,bottleneck=p,proposal=n,gate=g,status="DESIGN_ONLY") for k,p,n,g in next_ideas])
    costs=resource_table()
    write(F/"P337_Compute_Cost_Summary.md",hdr("计算资源台账",
          "GPU 总计 **0 GPU·h**。单线程 CPU 势、线性代数和同 worker 三臂；部分模块并行，因此各阶段 wall 不可以顺序加总。profile 首轮启动失败、GFN 首次元素转换和 NequIP 非连续张量均计入。RSS 是进程高水位，包含本地导入和模型，非候选独占。\n\n"+
          table(costs,[("phase","阶段"),("wall","wall"),("cpu_user_s","CPU user s"),("cpu_system_s","CPU sys s"),("max_rss_kib","峰值 KiB"),("gpu_hours","GPU·h"),("exit","退出"),("receipt","收据")])+
          "\n\nP314 计入启动的 6 worker 批次 264.1s，84 次重建单请求耗时之和 429.43s。P337 独立确认 108 次重建；同场三臂。初始进程启动 120s 超时，修复仅把单独启动门改为 420s，每次结构的 90s 超时合同全程保留。"))
    note=hdr("跨结构独立确认与质量门",f"36 个留出结构，快、慢、失败层各 12；108 次冻结重建。种子为历史原始请求种子，重复推理不作独立单元。主要效应用分层配对 bootstrap 20,000 次。固定合同比较 R/N 与 R/M。\n\n"
       f"R/N 共 {RN['baseline_total_s']:.2f}s→{RN['candidate_total_s']:.2f}s，降时 **{pc(RN['wall_reduction'])}**（95% CI **{pc(RN['lower'])} 至 {pc(RN['upper'])}**），加速 {RN['speedup']:.3f}×。候选和原生 P95 分别 {RN['candidate_wall_p95']:.3f}s、{RN['baseline_wall_p95']:.3f}s。\n\n"
       f"R/M 降时 {pc(RM['wall_reduction'])}（95% CI {pc(RM['lower'])} 至 {pc(RM['upper'])}）。R/N 状态、几何、图凭证、残差、Stage2 调用数全部一致。R 的 {optimized['cif_count']} 份成功 CIF 逐字节相同，{optimized['fallbacks']} 次回退。M 有 {36-matrix['same_cif']} 条 CIF 身份不同（含一条 status 变化），不能据此宣称结构必然不同或变差。\n\n"
       +table([dict(stratum=k,drop=pc(v["wall_reduction"]),lo=pc(v["lower"]),hi=pc(v["upper"])) for k,v in confirmation["paired"]["R/N"].items()],
              [("stratum","层"),("drop","降时"),("lo","CI 下界"),("hi","CI 上界")])+
       f"\n\n按当前配对差标准差粗估，此设计 80% 功效下 MDE 约 {pc(confirmation['planning']['approx_mde_80_percent'])}；若需验证仅 10pp 的相同量级差，约 {confirmation['planning']['n_for_10pp']} 个结构。只适用于当前混合和 CPU，快层效果未确定。\n\n[逐请求](P337_Independent_Confirmation.csv) · [预先合同](../manifests/confirmation_contract.md) · [运行收据](confirmation/summary.json)")
    write(F/"P337_GO_STOP_Decision.md",note+"\n\n## 最终判定\n\n**SECOND_CONTRIBUTION_NOT_FOUND**。D01 通过工程收益和冻结端点护栏，经典树前缀动态规划及 P6 已有路径算子覆盖核心机制；对其数值更快的强对照仅证实质量可保留，未证实额外速度优势。其余没有独立端到端实证或已触发数值/成本门。")
    ranking=[("D01","唯一通过完整独立确认；可作为可复现 CPU 工程增量。"),("D09","严格等价且真实 NBF 加速；整机份额约 2%。"),
             ("D13","绕过部分真实 native 计算；适用范围窄，完整角目标和质量需保守。"),("D11","目标逐位一致且胜过排序连接；实际内核占比低。"),
             ("D04","活跃集证书可以严格证伪；局部结果和原生全路径收益须区分。")]
    write(F/"P337_Top5_Ranking.md",hdr("综合排名","\n".join(f"{i}. **{k}** {v}" for i,(k,v) in enumerate(ranking,1))+
       "\n\n排名依据为真实瓶颈、数值正确性、相对强对照、端到端等级、跨结构、执行成本和可主张强度。"))
    write(F/"P337_Second_Contribution_Ranking.md",hdr("第二创新点适配性",
         "D01 的可保序替代可写系统优化小节。D13 的跨阶段全局状态约束和 D04 的证书最接近可证机制，但缺完整收益。D09、D11 适合作为优化工程附录。当前无正式第二创新点。P96 中 GFN native＋L-BFGS-B 仍是主瓶颈，且不存在本轮已经验证没有任何优化空间的断言。"))
    write(F/"P337_Thesis_Recommendation.md",hdr("论文定位",
         "建议题目《面向材料逆向生成的周期拓扑约束解码与可复现晶体重建》。C2 动态周期拓扑约束解码保持第一创新点。D4 作为系统的候选选择模块。保序树计算可写为 P96 数值复现实证，主张限于当前 36 个结构、设备和冻结的 CIF 判据。\n\n"
         "原生 GFN-FF 和 L-BFGS-B 的累计占比高，P6 与相关数值方法须进入严肃对照。下一轮先核验可获得的目标数据和接口，随后用新请求预先定质保和成本门，研究目标域的可证误差界或约束可行证书。D4、历史模型与封存数据完整保留。"))
    write(F/"P337_Claim_Evidence_Matrix.md",hdr("结论与证据边界",
         "| 可写结论 | 证据 | 需要限定 |\n|---|---|---|\n"
         "| P96 的三个实际瓶颈是 L-BFGS-B、GFN-FF、OAM-S | [84 个真实样本逐阶段](P337_Stage_Timing.csv) | 选样主动覆盖慢和失败，比例限于样本与代码运行环境 |\n"
         "| 保序根路径共享降低完整重建耗时并复现 CIF | [36 对确认](P337_Independent_Confirmation.csv) | 快组 CI 跨 0，P6 子程序对比速度 CI 跨 0 |\n"
         "| 路径重排可改变优化分支 | [N/R/M 收据](confirmation/summary.json) | CIF 身份差异本身不能判定物理质量差异 |\n"
         "| 原生 PBC GFN-FF 不能直接替换冻结有限目标 | [6 组实际入口](../manifests/direct_periodic.csv) | 局部匹配键数与目标偏差，未推进端点 |\n"
         "| CIF 和诊断是可复现性合同 | [质量表](P337_Quality_Guardrails.csv) | 没有新增电子结构实验，不能写成 DFT 质量证据 |\n"
         "| 本批未发现独立第二点 | [裁决](P337_GO_STOP_Decision.md) | 结论限于所测机制和护栏，保留实现阻断和未明确项 |"))
    write(F/"P337_README.md",hdr("P314–P337 · P96 真实晶体重建优化",
         f"**总裁决 SECOND_CONTRIBUTION_NOT_FOUND。** D01 保序根路径共享通过工程独立确认：36 条留出请求保持原有状态和 26 份成功 CIF，重建耗时降 **{pc(RN['wall_reduction'])}**（95% CI {pc(RN['lower'])} 到 {pc(RN['upper'])}），速度 **{RN['speedup']:.2f}×**。C2 固定为第一创新点，D4 继续作为候选选择模块。\n\n"
         "P314 实际回放 84 条，61 份成功 CIF 与历史字节一致。P315 热点依次为 L-BFGS-B 43.9%、GFN-FF 38.5%、OAM-S 12.8%。P316 冻结 20 项，再执行全部方向的 CPU 原型或提供明确阻断。\n\n"+
         f"方向裁决 {ratings}。整个项目 0 GPU·h。P146 Final 160 未用于本轮。\n\n"+
         "- [完整裁决](P337_GO_STOP_Decision.md) · [方向比较](P337_20_Directions_Comparison.csv) · [质量](P337_Quality_Guardrails.csv)\n"
         "- [留出逐请求](P337_Independent_Confirmation.csv) · [成本](P337_Compute_Cost_Summary.md) · [论文定位](P337_Thesis_Recommendation.md)\n"
         "- [源码快照](../source_snapshot/) · [计时原始材料](../P314_p96_source_and_runtime_audit/) · [运行日志](../logs/) · [哈希](SHA256SUMS)"))
    p6=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6/README.md")
    for name in ("P337_GO_STOP_Decision.md","P337_Second_Contribution_Ranking.md"):
        pp=F/name
        extra=f"\nP6 的 48 对原研究中，完整解析梯度在其 Stage 1+2 实验上报告配对加速中位 1.27×，并有一条相对原生目标恶化 12.7%。本轮 M 臂只替换其稠密路径子程序，保留当前有限差分黑盒，以隔离使用的求和机制。完整 P6 端点证据与本轮 36 个案例分别报告。 [P6 原实验]({p6})"
        write(pp,pp.read_text()+extra)
    files_manifest(A,"P314_SHA256SUMS")
    files_manifest(F)
if __name__=="__main__":main()
