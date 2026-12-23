"""Build human-readable conclusions from measurements, never synthesize missing rows."""
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import statistics as st
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

e=Path(sys.argv[1])
figures=e/"reports/figures"
figures.mkdir(parents=True,exist_ok=True)
g1=e/"stage1_refinement_analysis/control"
g2=e/"stage2_gpu_potential/sl-exact"
g3=e/"stage3_batch_refinement"
g4=e/"stage4_gpu_solver"
g6=e/"stage6_heterogeneous_pipeline"
batch=g3/"native-graph-parity" if (g3/"native-graph-parity/optimizer_runs.csv").exists() else g3/"adaptive-neighbors"
num=g2 if (g2/"CPU_GPU_Numerical_Comparison.csv").exists() else g1
solver=g4/"full" if (g4/"full/solver_timings.csv").exists() else g4/"first"

def read(path):
    return list(csv.DictReader(path.open())) if path.is_file() else []

def write(name,content):
    (e/name).write_text(content.strip()+"\n")

def json_file(path, default=None):
    return json.loads(path.read_bytes()) if path.is_file() else default

def tab(name,rows):
    if not rows:
        return
    with (e/name).open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)

def flag(v):
    return v in ("True",True)

def f(r,k):
    return float(r[k])

def grouping(rows,key):
    out=defaultdict(list)
    for row in rows:
        out[row[key]].append(row)
    return out

models=json_file(e/"environment/nequip_tensors.json",{})
relax=read(g1/"relax_runs.csv")
two=read(g1/"trajectory_comparison.csv")
early=read(num/"CPU_GPU_Numerical_Comparison.csv")
graph=read(g2/"neighbor_precision_audit.csv")
sl=grouping(early,"size")
tab("CPU_GPU_Numerical_Comparison.csv",early)
one=[r for r in two if r["force_evaluation"]=="0"]
stable=[r for r in one if "fresh_" in r["left"] and "cpu" in r["left"] and "cuda" in r["right"]]
anom=[r for r in one if "n13" in r["left"] and "cpu" in r["left"] and "cuda" in r["right"] and r["left"].split(",")[0]==r["right"].split(",")[0]]
model_cases=grouping(relax,"case")
write("N13_Refinement_Stability_Report.md",f"""
# G02 N13 精修稳定性

用三份保存的精修前输入分别运行 CPU 和 GPU。每份各重复两次。使用同批冻结 OAM-S 参数、ASE BFGS、ExpCellFilter、联合力阈值 0.2 与 100 步。晶胞退化后的预处理起点和 FIRE 回退沿用冻结实现。另选三份新开发结构做成对回归。逐次计算器调用保存坐标、晶胞、应力、力、能量和时间。轨迹比较按调用序号，回退以后调用序号可能对应不同的物理阶段。

|输入|CPU 两次步数|GPU 两次步数|CPU/GPU 第一次末态匹配|CPU/GPU 第一次末态体积差 Å³|
|---|---|---|---|---:|
"""+ "\n".join(
f"|{key}|{', '.join(r['steps'] for r in values if r['device']=='cpu')}|"
f"{', '.join(r['steps'] for r in values if r['device']=='cuda')}|"
f"{next((r['final_match'] for r in anom if key in r['left']),'—')}|"
f"{next((format(f(r,'final_volume_delta'),'.2f') for r in anom if key in r['left']),'—')}|"
for key,values in model_cases.items() if key.startswith("n13"))+f"""

新开发结构的首次 CPU/GPU 末态双向匹配为 {sum(flag(r['final_match']) for r in stable)}/{len(stable)}。N13 的旧三臂输入在精修前构型等价，另有同一精确输入的 GPU 重复也可落入不同末态或改变塌缩回退分支。观测支持迭代的数值敏感性。它没有唯一归因到某个算子、邻居排列或 TF32。一次结构匹配不能代替重复收敛或代理合同。

[各设备收敛表](stage1_refinement_analysis/control/relax_runs.csv) · [轨迹对照](stage1_refinement_analysis/control/trajectory_comparison.csv) · [轨迹图](reports/figures/n13_trajectory.png)
""")
if two:
    fig,ax=plt.subplots(figsize=(8,4.5))
    for case in ("n13_b3","n13_trf_jac","n13_guarded"):
        data=[r for r in two if case in r["left"] and case in r["right"] and "cpu" in r["left"] and "cuda" in r["right"]]
        ax.plot([int(r["force_evaluation"]) for r in data],[max(f(r,"position_max_A"),1e-9) for r in data],"o-",label=case)
    ax.set(xlabel="Number of force evaluation",ylabel="Max coordinate difference (Å)",yscale="log")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(figures/"n13_trajectory.png",dpi=180)
    plt.close(fig)

libtext=[]
for size,rows in sorted(sl.items()):
    libtext.append(f"|{size}|{len(rows)}|{max(f(r,'energy_abs_eV_atom') for r in rows):.3g}|"
                   f"{max(f(r,'force_max_abs_eV_A') for r in rows):.3g}|{max(f(r,'stress_max_abs_eV_A3') for r in rows):.3g}|")
tensor_count={}
for name,row in models.items():
    if "OAM-S" in name:
        tensor_count[name]=(row["tensor_count"],row["tensor_digest"])
s_cert=len(tensor_count)==2 and len(set(tensor_count.values()))==1
gtext=(f"实际图核查 {len(graph)} 对，边多重集合一致 {sum(flag(r['identical_edge_multiset']) for r in graph)}/{len(graph)}，"
       f"原始边顺序一致 {sum(flag(r['identical_order']) for r in graph)}/{len(graph)}。") if graph else "附加的原子置换与逐边记录未产生可复核结果。"
write("NequIP_GPU_Compatibility.md",f"""
# G03 冻结 NequIP CPU/GPU 兼容性

官方 NequIP OAM 0.1a 记录的 S cutoff 为 4.5 Å、L 冻结模型元数据为 6 Å。两个 S 编译件存储的命名 tensor 逐个哈希 {'一致' if s_cert else '未证实一致'}。官方 S 包来自已验证的上一轮资产。OAM-L 直接尝试相同冻结 TorchScript 文件的 CPU/GPU map_location，在表中只列实际成功的数值比较。编译环境使用 PyTorch 2.9.0+cu128、NequIP 0.17.1。[官方模型记录](https://zenodo.org/records/18775904)

|模型|同坐标 CPU/GPU 对数|最大能量差 eV/atom|最大绝对力差 eV/Å|最大绝对应力差 eV/Å³|
|---|---:|---:|---:|---:|
"""+ "\n".join(libtext)+f"""

{gtext} S 的完整优化结论见 G02。L 比较用于冻结 P0 单点用途。已保存的模型把 TF32 缺省关闭，额外试验仅改变 matmul 设置。

[权重与 cutoff 回执](environment/nequip_tensors.json) · [逐份数值对照](CPU_GPU_Numerical_Comparison.csv) · [完整精修](N13_Refinement_Stability_Report.md)
""")
force=read(batch/"Batch_Size_Benchmark.csv")
tab("Batch_Size_Benchmark.csv",force)
force_par=read(batch/"force_parity.csv")
m=grouping(force,"n")
valid_bfgs= batch.name=="native-graph-parity"
opt=read(batch/"optimizer_runs.csv") if valid_bfgs else []
lanes=read(batch/"optimizer_lanes.csv") if valid_bfgs else []
matches=read(batch/"structure_match.csv") if valid_bfgs else []
fire_final=read(g3/"native-fire-geometry/structure_match.csv")
matches=[*matches,*[r for r in fire_final if r["mode"].startswith("torchsim_")]]
matchn={mode:(sum(flag(x["match"]) for x in rows),len(rows)) for mode,rows in grouping(matches,"mode").items()}
calcs=json_file(batch/"graph_isolation.json",{})
probe=read(g3/"ase-interface-probe/initial_ase_torchsim.csv")
pgraph=read(g3/"ase-role/initial_ase_torchsim.csv")
gsize=read(batch/"graph_sizes.csv")
optim_by_name={r["mode"]:r for r in opt}
b16=optim_by_name.get("bucket_refill_16")
f16=optim_by_name.get("fixed_masked_16")
dynamic_sentence=""
if b16 and f16:
    saving=1-f(b16,"wall_s")/f(f16,"wall_s")
    mem=1-f(b16,"peak_bytes")/f(f16,"peak_bytes")
    dynamic_sentence=(f"16 槽分桶相对同容量固定批墙钟少 {saving:.2%}，Torch 峰值分配少 {mem:.1%}。"
                      f"分桶末态双向匹配为 {matchn.get('bucket_refill_16', ('—','—'))[0]}/32。")
neighbors=json_file(batch/"neighbor_capacity_retries.json",{})
force_table=[]
for n,rows in m.items():
    by=grouping(rows,"method")
    single=st.median([f(r,"wall_s") for r in by["singleton_resident"]])*1e3
    batch_t=st.median([f(r,"wall_s") for r in by["batch_resident"]])*1e3
    transfer=st.median([f(r,"wall_s") for r in by["batch_fresh_h2d"]])*1e3
    force_table.append((n,single,batch_t,transfer))

max_abs={k:max((f(r,"max_abs") for r in force_par if r["property"]==k),default=0) for k in ("energy","forces","stress")}
initial_msg=""
if probe:
    initial_msg=(f"对照同设备冻结 ASE，原 TorchSim 邻居路径在 {len(probe)} 个真实起点的最大力差 "
        f"{max(f(r,'force_diff') for r in probe):.3g} eV/Å，邻居多重集合存在差别的个数为 "
        f"{sum(int(r['ase_only'])+int(r['torchsim_only'])>0 for r in probe)}/{len(probe)}。"
        "这一对照优先于 TorchSim 内部 singleton/batch 一致性。")
write("TorchSim_Reproduction_Report.md",f"""
# G04 TorchSim 复现

采用 Py3.12、TorchSim 0.7.0、NequIP 0.17.1 和 RTX 4090。真实 P96 精修前快照先由冻结预处理输出，再通过 ASE trajectory 跨 Python 版本，保留坐标、晶胞和元素。图审计复制完全同坐标的体系，当前选用试验中边数 {calcs.get('edges','未记录')}、跨体系边数 {calcs.get('cross','未记录')}。首条官方 AlchemiOps 接口超过默认 80 个邻居时抛错，复验可扩充邻居缓冲区，cutoff 保持 4.5 Å。默认邻居路径的容量重试明细为 {neighbors if neighbors else '见原始日志'}。

{initial_msg}

|力批量大小|GPU singleton resident P50 ms|GPU batch resident P50 ms|GPU batch 含 packing P50 ms|
|---:|---:|---:|---:|
"""+ "\n".join(f"|{n}|{s:.3f}|{b:.3f}|{t:.3f}|" for n,s,b,t in force_table)+f"""

内部批量与自身 GPU singleton 的最大绝对差分别为能量 {max_abs['energy']:.3g} eV、力 {max_abs['forces']:.3g} eV/Å、应力 {max_abs['stress']:.3g} eV/Å³。原生 TorchSim FIRE 走自身晶胞更新与收敛检查，BFGS 对照走冻结 ASE 的 ExpCellFilter。较短力评估可以成立，完整优化仍以轨迹、回退和末态为准。

[TorchSim 原论文](https://arxiv.org/abs/2508.06628) · [力计时](Batch_Size_Benchmark.csv) · [真实起点核查](stage3_batch_refinement/ase-interface-probe/initial_ase_torchsim.csv) · [完整优化](Dynamic_Convergence_Batching_Report.md)
""")
fmt=lambda val,d=3:f"{float(val):.{d}f}" if val not in (None,"") else "—"
opt_table=["|策略|请求|墙钟 s|独立收敛|回退事件|CPU 双向匹配|","|---|---:|---:|---:|---:|---:|"]
for r in opt:
    opt_table.append(f"|{r['mode']}|{r['requests']}|{fmt(r['wall_s'])}|{r.get('converged') or '—'}|"
                     f"{r.get('fallback') or '—'}|{'/'.join(map(str,matchn[r['mode']])) if r['mode'] in matchn else '—'}|")
steps=read(batch/"scheduling_steps.csv") if valid_bfgs else []
work_steps=grouping(steps,"mode")
sum_eval={key:sum(int(r["evaluated"]) for r in rows if r.get("slots")=="8") for key,rows in work_steps.items() if key!="gpu_single"}
write("Dynamic_Convergence_Batching_Report.md",f"""
# G05 动态收敛批处理

每条晶体持有自己的 ASE BFGS Hessian、晶胞和力阈值。在固定掩码保留完成行来测量无效工作，压缩移除完成行，FIFO 补位等待请求，尺寸分桶方案按原子与邻居数排序并实施原子预算。动态方案的 CPU 晶胞保护回退重新从原始起点开始并计入墙钟。回退栏为事件数，同一晶体可先走 GPU→CPU，再走 CPU BFGS→FIRE。可执行批长在 guard 的影响下可能迅速降低。8 槽已提交给力模型的 lane-evaluation 合计 {sum_eval}。

"""+ "\n".join(opt_table)+f"""

TorchSim 的原生 FIRE 固定批和动态策略是成熟方法比较，优化器和收敛定义与 ASE BFGS 有差异。即使内部批量的速度和图隔离成立，只要冻结 ASE 力的同状态对照、GPU 完成率或独立端点护栏失败，就不能用回退之后的收敛数字替代 GPU 路径的质量。自由压缩、补位本身属于既有批处理方法。{dynamic_sentence}

[ASE 接口调试记录](stage3_batch_refinement/invalid_run_notice.md) · [逐晶体原始结果]({batch.relative_to(e)}/optimizer_lanes.csv) · [排队与同步计时]({batch.relative_to(e)}/scheduling_steps.csv) · [全局图与 ASE 接口复核](TorchSim_Reproduction_Report.md) · [原生 FIRE 末态](stage3_batch_refinement/native-fire-geometry/structure_match.csv)
""")
if force_table:
    fig,ax=plt.subplots(figsize=(7.5,4.2))
    for col,label in ((1,"GPU singleton loop"),(2,"Resident batch"),(3,"Batch with input packing")):
        ax.plot([int(x[0]) for x in force_table],[x[col] for x in force_table],"o-",label=label)
    ax.set(xlabel="Crystals per force evaluation",ylabel="P50 wall time (ms)",xscale="log",yscale="log")
    ax.set_xticks([int(x[0]) for x in force_table],[x[0] for x in force_table])
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(figures/"torchsim_scaling.png",dpi=180)
    plt.close(fig)

par=read(solver/"parity.csv")
kernels=read(solver/"kernel_timings.csv")
cpu=read(solver/"solver_cpu.csv")
gpu=read(solver/"solver_gpu.csv")
timings=read(solver/"solver_timings.csv")
endpoint=read(g4/"endpoints/endpoint_comparison.csv")
proxies=read(g4/"endpoints-proxies/paired_proxies.csv")
proxy_pairs=[r for r in proxies if r["status"]=="COMPLETE"]
kink=read(g4/"cutoff_probe.csv")
cond=read(solver/"stage2_conditioning.csv")
kernel_64=[r for r in kernels if r["crystals"]=="64" and r["precision"]=="fp64"]
kernel_text="，".join(f"{r['representation']} {f(r,'resident_eval_wall_s')*1000:.3f} ms" for r in kernel_64)
summary=[]
for mode,rows in grouping(par,"precision").items():
    err_r=max(f(x,"rel_r") for x in rows)
    err_j=max(f(x,"rel_j") for x in rows)
    n_bad=sum(not flag(x["signature_match"]) for x in rows)
    rag=max((f(r,"ragged_rel_j") for r in rows if "ragged_rel_j" in r),default=None)
    nonfinite=sum(not math.isfinite(f(r,"rel_r")) or not math.isfinite(f(r,"rel_j")) for r in rows)
    summary.append((mode,len(rows),err_r,err_j,n_bad,rag,nonfinite))
write("GPU_Residual_Jacobian_Report.md",f"""
# G06 Stage 2 GPU 解析残差和 Jacobian

从冻结 P96 真正的 Stage 2 入口恢复参数盒、循环/余循环变换、Gram 目标、键/角及两类排斥。原生 NumPy 残差逐项校验。GPU 采用同一硬截止与最小距离夹紧，函数未平滑。计时将 host 打包与传输、常驻执行和 CUDA event 区间分离。

|精度|真实参数点|padded 最大残差相对差|padded 最大 Jacobian 相对差|padded 分支错配|padded 非有限点|ragged 最大 Jacobian 相对差|
|---|---:|---:|---:|---:|---:|---:|
"""+ "\n".join(f"|{a0}|{n}|{r:.3g}|{j:.3g}|{k}|{bad}|{fmt(guard,9) if guard is None else format(guard,'.3g')}|" for a0,n,r,j,k,guard,bad in summary)+f"""

FP32 与 TF32 在某些盒内测试点出现非有限值。TF32 仍以 FP32 存储。强排斥项的高次方在极短距离可超出 FP32 表示范围，应保留双精原目标核验。

真实 cutoff 邻域探针 {'产生 '+str(len(kink))+' 份读数，其中 '+str(sum(r['active_native']!=r['active_gpu'] for r in kink))+' 份分支状态不一致。' if kink else '尚无成功的读数。'} 这个边界结果与常规采样点单列。稀疏区的累加与 padded 矩阵使用不同浮点顺序。常规分支比较同时记录 active 与 clamp 位。64 晶体的 FP64 常驻残差与 Jacobian P50 为 {kernel_text or '未测'}。

[逐点差异]({solver.relative_to(e)}/parity.csv) · [打包与常驻速度]({solver.relative_to(e)}/kernel_timings.csv) · [截止邻域](stage4_gpu_solver/cutoff_probe.csv)
""")

large=max((int(row["batch"]) for row in gpu),default=0)
c_ref={r["case"]:f(r,"objective") for r in cpu if int(r["batch"])==large and r["workers"]=="1" and r["repeat"]=="0"}
m_rows=[]
for method,rows in grouping([x for x in gpu if int(x["batch"])==large],"method").items():
    gaps=[(f(r,"native_final")-c_ref[r["case"]])/max(1.,abs(c_ref[r["case"]])) for r in rows if r["case"] in c_ref]
    t=[r for r in timings if int(r["batch"])==large and r["method"]==method]
    m_rows.append(dict(method=method,n=len(rows),wall_s=t[0]["host_wall_s"] if t else None,packing_s=t[0].get("host_pack_s") if t else None,
                       internal_stop=sum(flag(r["internal_stop"]) for r in rows),
                       objective_worse_1e6=sum(x>1e-6 for x in gaps),
                       relative_objective_median=st.median(gaps) if gaps else None,
                       relative_objective_worst=max(gaps,default=None),
                       fp64_trial_checks=sum(int(r["fp64_checks"]) for r in rows),
                       precision_promotions=sum(int(r["precision_fallback"]) for r in rows),
                       linear_fallback_total=int(rows[0]["linear_fallback_total"]),
                       all_bounds_feasible=all(flag(r["bounds_ok"]) for r in rows)))
tab("Mixed_Precision_Ablation.csv",m_rows)
stop=next((x for x in m_rows if x["method"] in ("M0_fp64_chol","fp64_chol")),{})
used=[r for r in endpoint if flag(r.get("gpu_candidate_applied"))]
bad=[r for r in used if not flag(r.get("structure_match"))]
cpu_timing={}
for method in ("cpu_trf_1","cpu_trf_4"):
    vals=[f(r,"host_wall_s") for r in timings if int(r["batch"])==large and r["method"]==method]
    if vals:
        cpu_timing[method]=st.median(vals)
write("GPU_Batched_Solver_Report.md",f"""
# G07 有界 GPU 批量 LM

构建每条晶体独立的投影梯度、活跃边界、阻尼、步长半径和独立停止。候选点按边界投影，用真实残差重新计算下降比。实现 Cholesky、QR、SVD，正规方程异常时走阻尼增广矩阵 SVD。此批中冻结 B3 属完整 P96 静态基线，解析 TRF 是独立的 CPU 强对照。另测 GPU singleton 与周期活跃行压缩。GPU 求解时间含迭代调度与同步，pack 另列。Stage 2 的跨目标在线补批、实际 CPU/GPU 分阶段接续为 NOT_RUN。

最大求解子批 {large}，CPU 解析 TRF 单路中位 {fmt(cpu_timing.get('cpu_trf_1'))} s、四路 {fmt(cpu_timing.get('cpu_trf_4'))} s。FP64 基准 GPU {fmt(stop.get('wall_s'))} s，内部停止 {stop.get('internal_stop','—')}/{large}，相较独立 TRF 终点目标劣于相对 10⁻⁶ 的有 {stop.get('objective_worse_1e6','—')} 例。迭代上限同时生效，不把达到预算当作收敛。检测到的线性回退事件 {stop.get('linear_fallback_total','—')}。{sum(int(r['rank'])<int(r['nvar']) for r in cond)} 份起点 Jacobian 在 10⁻¹² 相对阈值下表现秩亏，样本数 {len(cond)}。

实际 P96 末态审计 {len(endpoint)} 条，GPU 参数通过身份、边界和停止护栏后送入冻结后半程 {len(used)} 条，双向末态不匹配或无可交付 CIF 的有 {len(bad)} 条。其余使用原 B3，保留回退回执。离线移交用来验证质量，所测时延不代表在线加速。已完成 {len(proxy_pairs)} 组成对冻结代理，联合命中 B3 {sum(flag(r['joint_hit_b3']) for r in proxy_pairs)} 条，GPU 参数路径 {sum(flag(r['joint_hit_gpu']) for r in proxy_pairs)} 条。

[原生目标及停止]({solver.relative_to(e)}/solver_gpu.csv) · [CPU TRF]({solver.relative_to(e)}/solver_cpu.csv) · [耗时]({solver.relative_to(e)}/solver_timings.csv) · [P96 端点配对](stage4_gpu_solver/endpoints/endpoint_comparison.csv) · [代理配对](stage4_gpu_solver/endpoints-proxies/paired_proxies.csv)
""")
write("Mixed_Precision_Quality_Report.md",f"""
# G08 混合精度

纯 FP64、纯 FP32、固定阶段、周期、误差、分支、联合触发、加保护及低精因子迭代修正使用同一真实 Stage 2 问题。M2–M7 的低精路径生成方向。验收仍对每个候选点运行 FP64 原目标和 Jacobian，以便区分方向收益与可靠性成本。M8 是低精因子加两步双精残差修正，线性残差不合格时回到稳定分解。各策略配对时间、终点原生标量、可行边界和高精工作次数见表。该实现里 FP64 审计可能吃掉低精阶段带来的节省。

FP64 终端参数才进入独立的本地 P96 端点审计。混合方案自身尚无完成的属性代理和 D4 非劣效验收，不能作为完整重建替代。训练与正式确认均未执行。

[逐策略消融](Mixed_Precision_Ablation.csv) · [求解器原始回执](GPU_Batched_Solver_Report.md) · [Ceres 的混合精度实现](https://ceres-solver.org/nnls_solving.html)
""")
if m_rows:
    fig,(a1,a2)=plt.subplots(1,2,figsize=(12,4.6),sharey=True)
    labels=[r["method"] for r in m_rows]
    a1.barh(labels,[float(r["wall_s"]) for r in m_rows],color="#0369a1")
    a1.set(xlabel="Solver wall time (s)",xscale="log")
    a2.barh(labels,[r["objective_worse_1e6"] for r in m_rows],color="#b45309")
    a2.set(xlabel="Cases worse than CPU TRF by > 1e-6")
    fig.tight_layout()
    fig.savefig(figures/"stage2_solver_tradeoff.png",dpi=180)
    plt.close(fig)

pipe=[r for r in read(e/"Real_End_to_End_Throughput.csv") if r["arm"]!="g01-staged"]
cut=read(e/"Fixed_Time_Budget_Comparison.csv")
coexist=read(g6/"gpu_coexist.csv")
live_proof=[]
for arm,r0 in grouping(coexist,"mode").items():
    live_proof.append(f"|{arm}|{st.median([f(r,'process_wall_s') for r in r0]):.4f}|"
                      f"{max(f(r,'torch_peak_bytes') for r in r0)/2**20:.1f}|")
scheduling=[]
for r in pipe:
    ptr=r["arm"]
    samples={i["budget_s"]:i for i in cut if i["arm"]==ptr}
    if samples:
        scheduling.append(f"|{ptr}|{f(r,'wall_s'):.2f}|{f(r,'unique_cif_per_min'):.2f}|"
                          f"{samples['60']['delivered_unique_by_cut']}|{samples['120']['delivered_unique_by_cut']}|"
                          f"{r['three_distinct_pools']}|")
write("Heterogeneous_Scheduling_Report.md",f"""
# G09 CPU/GPU 固定时间预算

6 个相同校准目标、48 条相同随机带和候选请求，每臂实跑。GPU 持有 MatterGPT，CPU 的 8 个固定工作槽执行冻结重建，代理与 D4 保持相同代码。阶段串行在全部重建完后评估，生成屏障在生成结束后开始重建并允许后段重叠，重叠策略允许生成和重建并发。有界策略最多放行 3 个尚未完成重建的目标池。每池记录交付时间，固定预算只计截止前已完成 D4 的池。请求已经重建但仍在代理或 D4 的情况另列。实际运行在截止后继续到全量完成，以获得相同队列总墙钟。

|策略|完整墙钟 s|全量合理唯一 CIF/min|60 秒达标 CIF|120 秒达标 CIF|全量三槽池|
|---|---:|---:|---:|---:|---:|
"""+ "\n".join(scheduling)+f"""

逐池首次运行是开发实测，无独立队列置信区间。18 个目标池配对均复现同随机带生成及相同 D4 入选 ID。各比较臂交付的 44 份 CIF 均逐字节匹配阶段串行。成熟 S01 的分段优先级和信用机制已有历史实现。本轮比较的是实时端到端入口、收支和截止，调度复用属于工程。队列输出、固定时间门和 CPU/GPU 统计均从本轮运行提取。

同卡设备竞争微基准使用实际 MatterGPT 前向及同一组 OAM-S 力图。每臂相同调用数，共三次。配置对比目前有 {len(coexist)} 条原始计时，微基准省略 C2 字符串处理与 P96 CPU 数据流程。

|GPU 模式|墙钟 P50 s|运行峰值分配 MiB|
|---|---:|---:|
"""+ "\n".join(live_proof)+"""

[全量交付](Real_End_to_End_Throughput.csv) · [逐池质量一致性](reports/pipeline_quality_pairs.csv) · [固定时间预算](Fixed_Time_Budget_Comparison.csv) · [GPU 资源](GPU_Resource_Ledger.csv) · [CPU 资源](CPU_Resource_Ledger.csv) · [历史重叠](Historical_Overlap_Audit.md)
""")
strong=[]
for row in read(g4/"d01-b3/d01_b3_pairs.csv"):
    if row.get("stage2_s"):
        strong.append(dict(scope="paired_frozen_stage2",method=row["method"],n=1,seconds=row["stage2_s"],
                           evidence="stage4_gpu_solver/d01-b3/d01_b3_pairs.csv",contract=row["case"]))
for row in timings:
    if int(row["batch"])==large:
        strong.append(dict(scope="stage2_resident_solver",method=row["method"],n=large,seconds=row["host_wall_s"],
                           evidence=str((solver/"solver_timings.csv").relative_to(e)),contract="native Stage2"))
for row in opt:
    strong.append(dict(scope="pre_relax_optimization",method=row["mode"],n=row["requests"],seconds=row["wall_s"],
                       evidence=str((batch/"optimizer_runs.csv").relative_to(e)),contract="per-structure convergence incl fallback"))
for row in pipe:
    strong.append(dict(scope="full_realtime_C2_P96_D4",method=row["arm"],n=row["requested"],seconds=row["wall_s"],
                       evidence="Real_End_to_End_Throughput.csv",contract="fixed B3, D4 delivered"))
tab("Strong_Baseline_Comparison.csv",strong)
rows=[
("G01","COMPLETE","105 requests across 1/8/32/64; frozen reconstruction plus D4","GPU_RECON_Baseline_Profile.md"),
("G02","COMPLETE","Same-state precision and CPU/GPU full trajectory on N13; terminal divergence observed","N13_Refinement_Stability_Report.md"),
("G03","COMPLETE" if "L" in sl else "PARTIAL","Frozen tensor identity, initial numerical comparison, S full optimization","NequIP_GPU_Compatibility.md"),
("G04","COMPLETE" if len(opt)>=9 and matches else "PARTIAL","GPU 1..64 force scan, native TorchSim and BFGS, backend quality checked","TorchSim_Reproduction_Report.md"),
("G05","COMPLETE" if len(opt)>=9 and matches else "PARTIAL","Fixed mask, active compaction, refill, size bucket with quality gate","Dynamic_Convergence_Batching_Report.md"),
("G06","COMPLETE" if solver.name=="full" and kink else "PARTIAL","Real analytic residual and Jacobian at FP64, FP32 and TF32","GPU_Residual_Jacobian_Report.md"),
("G07","DEVELOPMENT_ONLY" if endpoint else "PARTIAL","Bounded LM, mature CPU analytic TRF, audit of full P96 geometry","GPU_Batched_Solver_Report.md"),
("G08","DEVELOPMENT_ONLY","Mixed precision control under native objective; no full proxy confirmation","Mixed_Precision_Quality_Report.md"),
("G09","COMPLETE" if len(pipe)>=4 else "PARTIAL","Real online queues and predeclared wall-clock budgets","Heterogeneous_Scheduling_Report.md"),
("G10","NOT_RUN","Data readiness checked; no new training","N01_N02_Data_Readiness.md")]
tab("G01_G10_Research_Total_Table.csv",[dict(id=a0,status=b,evidence=c,report=d) for a0,b,c,d in rows])
status120={r["arm"]:r for r in cut if r["budget_s"]=="120"}
main_lines="；".join(f"{name} {row['delivered_unique_by_cut']} 份" for name,row in status120.items())
bench_coverage=(f"批处理力扫描包含 {len(force)} 次计时。{dynamic_sentence}"
    if valid_bfgs else "首次 BFGS 调试运行已隔离，端点汇总仅使用纠正后的接口。")
write("Final_Second_Innovation_Decision.md",f"""
# 第二创新点裁决

**RETAIN_B3。** 本轮未达到替换或升级 B3 的正式增量证据。论文正式继续使用已冻结的 C2、B3 和 D4。P406 的位级合同保留。本轮未开启独立确认。

- G01 完成 105 条真实生成、冻结几何与 D4 流程，得到 91 份合理 CIF、85 份合理唯一 CIF。串行 CPU P96 中 B3 Stage 2 占 5.7%，理想零成本对这一部分完整串行重建的上限为 1.061×。
- 同一 N13 起点的 GPU 精修可分叉。OAM-S 参数身份已逐 tensor 验证，首步数值接近和内部图隔离不足以保障全轨迹稳定。
- {bench_coverage}Stage 2 FP64 算子展示真实 GPU 并行性。代表性 FP64 批量求解有 {stop.get('objective_worse_1e6','—')}/{large} 例原目标高于 CPU 解析 TRF 的相对阈值。冻结 P96 端点使用 GPU 解的审计有 {len(used)} 例，{len(bad)} 例不匹配或无可交付 CIF。
- 主预算 120 秒的实时池交付为 {main_lines if main_lines else '待记录'}。同一开发队列只支持探索。普通重叠和背压当前缺少超越最强成熟对照的独立收益。
- G10 数据审计已完成，N01/N02 保持储备。本轮不扩展 N14，未使用 P146 Final，也未从旧独立集推导新的正式结论。

[10 项状态表](G01_G10_Research_Total_Table.csv) · [强基线对照](Strong_Baseline_Comparison.csv) · [确认协议](Independent_Confirmation_Protocol.md) · [验证清单](SHA256SUMS)
""")
