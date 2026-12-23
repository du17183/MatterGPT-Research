"""Assemble user-facing summaries from measured results and the frozen registry."""
from pathlib import Path
from statistics import mean,median
from collections import Counter
import csv
import json
import shutil
import sys
import numpy as np

e=Path(sys.argv[1])
def read(name,sep=","):
    with (e/name).open() as h:
        return list(csv.DictReader(h,delimiter=sep))
def write(name,rows):
    with (e/name).open("w") as h:
        w=csv.DictWriter(h,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def js(name):
    return json.loads((e/name).read_text())
def report(name,text):
    (e/name).write_text(text.strip()+"\n")
def tm(p):
    line=p.read_text().splitlines()
    if not line:
        return
    try:
        a,b,c,d=line[-1].split(",")
        return float(a),float(b)+float(c),int(d)
    except ValueError:
        return
def wtm(name):
    p=e/name
    return tm(p) if p.is_file() else None
def ci(r):
    return f"{float(r['ci_low']):+.2%} 至 {float(r['ci_high']):+.2%}"
def speed(r):
    return f"{float(r['p96_speedup']):+.2%}"
def mdtable(rows,fields):
    s=["| "+" | ".join(fields)+" |","| "+" | ".join(["---"]*len(fields))+" |"]
    for r in rows:
        s.append("| "+" | ".join(str(r[k]).replace("|","／").replace("\n"," ") for k in fields)+" |")
    return "\n".join(s)
gpu_files={
    "baselines/gpu_system_time_prompt_probe.txt":("B","冻结 GPU 提示适配探测"),
    "baselines/gpu_system_time.txt":("B","冻结 GPU 批量基线"),
    "baselines/online/generation.time":("B","连续端到端 GPU 生成"),
    "pilot/lm/initial_attempt/resource.time":("C","N01–N07 首检，共享特征及数值错误臂"),
    "pilot/lm/resource.time":("C","N01–N07 修复后复核，共享特征"),
    "pilot/n10/resource.time":("C","N10 原生前缀短窗口枚举"),
    "pilot/n19/resource.time":("C","N19 真实 P96 线性化 GPU 算子"),
    "pilot/n20/resource.time":("C","N20 B2 KV 掩码配对"),
}
for stem in ("compile_single","single_force","batch_ts","compile_batch","batch_shape_probe","batch_layout_probe","batch_adapter"):
    gpu_files[f"pilot/n18/{stem}.time"]=("D",f"N18 {stem}")
gpu=[]
for name,(phase,task) in gpu_files.items():
    if (t:=wtm(name)) is None:
        continue
    wall,cpu,code=t
    gpu.append(dict(phase=phase,task=task,gpu="RTX4090-0",reserved_wall_s=wall,gpu_h=wall/3600,cpu_core_s=cpu,exit_code=code,receipt=name))
write("GPU_Resource_Ledger.csv",gpu)
gpu_total=sum(r["reserved_wall_s"] for r in gpu)
cpu=[]
for p in sorted(e.rglob("*.time")):
    rel=str(p.relative_to(e))
    if rel in gpu_files or p.name=="continuous_pipeline.time":
        continue
    t=tm(p)
    if t is None:
        continue
    wall,core,code=t
    phase=("B" if rel.startswith("baselines/") else "D" if rel.startswith("development/") else
           "E" if rel.startswith("confirmation/") else "A" if rel.startswith("datasets/") else "C")
    cpu.append(dict(phase=phase,task=rel.removesuffix(".time"),wall_s=wall,cpu_core_s=core,exit_code=code,receipt=rel))
write("CPU_Resource_Ledger.csv",cpu)
cpu_total=sum(r["cpu_core_s"] for r in cpu)+sum(r["cpu_core_s"] for r in gpu)

registry=read("literature/research_registry.tsv","\t")
dev={(r["arm"],r["control"]):r for r in read("development/Numerical_Paired_Comparison.csv")}
cf={(r["arm"],r["control"]):r for r in read("confirmation/Numerical_Paired_Comparison.csv")}
native=cf["guarded","b3"]
direct=cf["trf_jac","b3"]
change=cf["guarded","trf_jac"]
broy=cf["broyden","b3"]
vsperiod=cf["broyden","periodic"]
hard=cf["broyden","hard_b3"]
raw=read("confirmation/Numerical_Raw_Arms.csv")
max_res=max(float(r["residual_relative_err"]) for r in raw if r["residual_relative_err"])
proxy=read("confirmation/External_Proxy_Pairs.csv")
px={a:[max(abs(float(r[k])) for r in proxy if r["arm"]==a) for k in
    ("diff_P0_eV_per_atom","diff_ALIGNN_eform_eV_per_atom","diff_ALIGNN_gap_eV")]
    for a in ("trf_jac","guarded","periodic","broyden")}
lm=read("pilot/lm/composition_metrics.csv")
lms=read("pilot/lm/summary.csv")
L={(r["method"],r["arm"]):r for r in lms}
def lnll(a):
    method,arm=a
    return float(L[method,arm]["mean_composition_nll"])
base=lnll(("A0","frozen_c2"))
def nll_change(a,b):
    A={r["composition"]:float(r["nll"]) for r in lm if (r["method"],r["arm"])==a}
    B={r["composition"]:float(r["nll"]) for r in lm if (r["method"],r["arm"])==b}
    assert A.keys()==B.keys()
    y=np.array([A[k]-B[k] for k in sorted(A)])
    idx=np.random.default_rng(4462026).integers(0,len(y),size=(20000,len(y)))
    l,h=np.quantile(y[idx].mean(-1),[.025,.975])
    return mean(y),f"{l:+.4f} 至 {h:+.4f}"

caps={r["phase"]:sum(k["reserved_wall_s"] for k in gpu if k["phase"]==r["phase"]) for r in gpu}
n18=read("pilot/n18/torchsim_force_batch.csv")
n18_s=median(float(r["wall_s"]) for r in n18 if r["batched"]=="False")
n18_b=median(float(r["wall_s"]) for r in n18 if r["batched"]=="True")
relax=js("pilot/n18/torchsim_relax_probe.json")
g20=read("pilot/n20/paired_b2_mask.csv")
g20_ratio=lambda batch: 1-sum(float(r["wall_s"]) for r in g20 if r["batch"]==str(batch) and r["mask"]=="device_cache")/sum(float(r["wall_s"]) for r in g20 if r["batch"]==str(batch) and r["mask"]=="b2_cpu_mask")
vr=[js(str(p.relative_to(e))) for p in (e/"pilot/varpro").glob("*/receipt.json")]
eligible=sum(bool((r["stages"] or [{}])[0].get("separable_metric_eligible")) for r in vr)
cg=read("pilot/n17/paired_cg.csv")
cgit={a:sum(int(x["iterations"]) for x in cg if x["arm"]==a) for a in ("topology","diagonal")}
ms=read("pilot/n19/linear_solve_microbench.csv")
mix={a:median(float(r["wall_s"]) for r in ms if r["arm"]==a and r["batch"]=="128") for a in ("gpu_fp64","gpu_fp32_guarded")}
mix_fb=sum(int(r["fallback_lanes"]) for r in ms if r["arm"]=="gpu_fp32_guarded" and r["batch"]=="128")
n08=[js(str(p.relative_to(e))) for p in (e/"pilot/n08").glob("*/receipt.json")]
n08_status=Counter(r["result"]["status"] for r in n08)
finite=js("pilot/n09/exact_finite_state.json")
moves={a:mean(r["movement_rate"] for r in finite["results"] if r["arm"]==a) for a in ("PG","PGAS")}
short=read("pilot/n10/finite_future_probe.csv")
templates=read("pilot/n11/template_admission.csv")
template_count=sum(r["native_admitted"]=="True" for r in templates if r["arm"]=="joint_property_cost")
cgate=js("pilot/n12/calibration_gate.json")
pwtm=lambda name:f"{wtm(name)[1]:.3f} 核秒" if wtm(name) else "见资源台账"
gpu_wall=lambda name:f"{wtm(name)[0]:.2f} 秒" if wtm(name) else "—"
def gp_resources(s):
    return f"{sum(i['reserved_wall_s'] for i in gpu if s in i['receipt']):.2f} 秒"
def cpu_for(dir_):
    vals=[t[1] for p in (e/dir_).glob("*.time") if (t:=tm(p)) is not None]
    return f"{sum(vals):.2f} 核秒"
def lm_scope(mid,arm):
    return f"{float(L[mid,arm]['wall_s']):.3f} 秒；共享特征另计"
def lm_cpu(mid,arm):
    return f"{float(L[mid,arm]['cpu_core_s']):.3f} 核秒"
r={}
def register(i,ref,actual,interval,gpu_,cpu_,quality,decision,detail):
    r[i]=dict(reference_reproduction=ref,measured=actual,ci95=interval,gpu_wall=gpu_,cpu_cost=cpu_,
              guardrails=quality,decision=decision,why=detail)
lm_arms=[
    ("N01","topology_knn","N01","ordinary_knn","普通 kNN-LM","STOP_DEVELOPMENT","拓扑重排与 kNN 均未改善冻结开发 NLL。"),
    ("N02","stage_film","N02","film","标准 FiLM，等参数分阶段对照","HOLD","分阶段相对普通 FiLM 的增量未确认。"),
    ("N03","dynamic_lora","N03","static_lora","静态低秩读出","STOP_DEVELOPMENT","动态门控与静态增量相近。"),
    ("N04","stage_weak_attr","N04","fixed_weak_attr","固定弱属性对比","HOLD","均值替代弱属性，没有训练空属性模型。"),
    ("N05","topology_dro","N05","group_dro","Group DRO 的指数权重更新","HOLD","单种子轻量读出，缺困难组生成终点。"),
    ("N06","phase_prior","N06","global_prior","全局先验 logit 调整","STOP_DEVELOPMENT","阶段先验未改善配对读出。"),
    ("N07","rdrop_legal","N07","rdrop_all","全域双 dropout 对称 KL","STOP_DEVELOPMENT","合法域 KL 未改善普通 R-Drop。")]
for id,arm,base_id,base_arm,ref,dec,detail in lm_arms:
    d,intv=nll_change((id,arm),(base_id,base_arm))
    from_c2=lnll((id,arm))-base
    register(id,ref,f"开发 NLL 相对参考 {d:+.4f}，相对 C2 {from_c2:+.4f}",intv,
             lm_scope(id,arm),lm_cpu(id,arm),"32 个开发组成，960 个位置，冻结 C2 支持集；未测生成终点",dec,detail)
register("N08","真实失败源审计；训练 NOT_RUN",f"另 8 条完成 {n08_status['UNIQUE_CIF']} 份合理 CIF，{n08_status['PARAMETERIZED_FAMILY']} 条为拓扑分量族",
         "—","0",cpu_for("pilot/n08"),"无配对归因 Token 标签","BLOCKED_ATTRIBUTION","可用失败无法作因果 Token 分配，未启动负监督。")
register("N09","条件粒子 Gibbs 与 PGAS 有限状态",f"移动率 {moves['PG']:.2%} → {moves['PGAS']:.2%}；非法质量 0",
         "—","0",pwtm("pilot/n09.time"),"枚举有限状态和 3 个随机种子；未使用晶体 LM","HOLD_TOY","替代方向通过有限分布检查，未验证实际 CIF 预算。")
register("N10","原模型输出精确两步未来",f"{len(short)} 条真实前缀的局部原生质量均为 1.00","—",gpu_wall("pilot/n10/resource.time"),
         pwtm("pilot/n10/resource.time"),"窗口限制为最后边标签和 EOS；未测完整重建","STOP_LOCAL","这个窗口中拓扑乘子未带来新增可行性。")
register("N11","完整模板化学计量匹配与重新标记",f"组成和联合属性检索均有 {template_count}/16 个原生通过",
         "—","0",pwtm("pilot/n11.time"),"开发、检索库化学组成和筛查结构族隔离；融合未跑","HOLD","覆盖足够，缺自回归融合的实际收益。")
register("N12","有限样本风险校准公式",f"{cgate['calibration_compositions']} 个校准组成，已配完整候选池 {cgate['complete_labeled_candidate_pools']}",
         "—","0",pwtm("pilot/n12.time"),"α=0.10，零观测损失也要求至少 9 个校准池","BLOCKED_CALIBRATION","可靠退回全重建。")
register("N13","有界 TRF 有限差分与分析 Jacobian",f"分支法较 B3 降时 {speed(native)}；较分析 TRF {speed(change)}",
         ci(native),"0",f"{float(native['candidate_cpu_s']):.2f} 核秒",f"19/19 合理；18/19 结构匹配；回退 {native['fallback_n']} 次",
         "HOLD_ENGINEERING","普通分析 TRF 速度优势更稳定；分支机制增量和几何护栏未过。")
register("N14","固定周期刷新及矩形 Jacobian 割线",f"较 B3 {speed(broy)}；较周期刷新 {speed(vsperiod)}",
         ci(broy),"0",f"{float(broy['candidate_cpu_s']):.2f} 核秒",f"19/19 结构匹配；回退 {broy['fallback_n']} 次；{broy['branch_changes']} 次分支变化",
         "HOLD_ENGINEERING","强基线消融 CI 跨零；优先保留作为后续研究。")
q=dev["schur","b3"]
register("N15","实残差分块 GN 与稠密和去耦对照",f"8 个开发组成较 B3 降时 {speed(q)}",
         ci(q),"0",f"{float(q['candidate_cpu_s']):.2f} 核秒","8/8 合理且结构匹配；开发证据","HOLD","未证明 Schur 耦合比同目标稠密求解更优。")
register("N16","有界内层最小二乘及 TRF 回退",f"精确度量消元 {eligible}/{len(vr)} 例适用",
         "—","0",cpu_for("pilot/varpro"),"保留非可分离情形的原残差；内循环开销高","STOP_PILOT","适用例的重复线性内层抵消局部降维。")
register("N17","CG、对角条件和周期非对角预条件",f"CG 迭代 {cgit['diagonal']} → {cgit['topology']}，实测增加局部时间",
         "—","0",pwtm("pilot/n17.time"),"6 个真实 P96 雅可比；校验 FP64 线性系统","STOP_PILOT","稠密准备成本过高。")
register("N18","官方 OAM-S 权重及 TorchSim 批量与 FIRE",f"八晶体力评估 {n18_s*1000:.2f} → {n18_b*1000:.2f} ms；动态首轮 {relax[1]['time_s']:.2f} s",
         "—",gp_resources("pilot/n18"),pwtm("pilot/n18/batch_adapter.time"),
         f"批量最大力差 {float(n18[0]['max_abs_forces']):.2g} eV/Å；仅短程 FIRE",
         "HOLD_SYSTEM","批量算子有效，自动估算冷启动代价明显；正式 P96 的 BFGS 流程没有同资源替换证据。")
register("N19","RTX4090 FP32 解算和 FP64 检查/回退",f"B128 {mix['gpu_fp64']*1000:.2f} → {mix['gpu_fp32_guarded']*1000:.2f} ms；回退 {mix_fb}/640",
         "—",gpu_wall("pilot/n19/resource.time"),pwtm("pilot/n19/resource.time"),"6 个真实线性化；FP64 正规方程残差",
         "STOP_PILOT","当前护栏下回退抵消 FP32 优势，完整 P96 未运行。")
register("N20","冻结 SlotKV/B2 对照和 GPU 掩码缓存",f"批量 16 解码循环降时 {g20_ratio(16):+.2%}",
         "—",gpu_wall("pilot/n20/resource.time"),pwtm("pilot/n20/resource.time"),"12 个批次配对，同带 token 与终止逐条相同",
         "HOLD_SYSTEM","局部收益未达到固定资源全流水线的放行依据。")

all_rows=[]
cn=[]
for p,i in enumerate(registry,446):
    index=i["id"]
    x=r[index]
    all_rows.append(dict(id=index,experiment=f"P{p}",method=i["method"],history=i["history"],
                         novelty=i["project_delta"],**x))
    cn.append({"编号":index,"方法":i["method"],"历史":i["history"],"参考实现":x["reference_reproduction"],
               "新增机制":i["project_delta"],"实测收益":x["measured"],"95% CI":x["ci95"],
               "GPU":x["gpu_wall"],"CPU":x["cpu_cost"],"质量护栏":x["guardrails"],"裁决":x["decision"]})
assert len(all_rows)==20
write("N01_N20_Pilot_Results.csv",all_rows)
write("N01_N20_Decision_Matrix.csv",cn)
report("N01_N20_Research_Table.md",
       "# 第二创新点 20 项研究总表\n\n表中的区间与该行报告的主要对照对应。生成模型的区间是开发组成的 NLL 差值。数值候选 N13/N14 报相对 Native B3 的区间，消融区间见[外部验证](Top2_Independent_Confirmation.md)。\n\n"
       + mdtable(cn,list(cn[0])))
for item,x in zip(registry,all_rows):
    mid=x["id"]
    dest=e/"methods"/mid
    report(dest/"decision.md",f"# {mid} · {x['decision']}\n\n{x['measured']}。{x['guardrails']}。{x['why']}\n\n[总表](../../N01_N20_Research_Table.md)")
    report(dest/"configs"/"protocol.md",f"# {mid} 实验配置索引\n\n实验编号 {x['experiment']}，按全局协议处理数据准入、计时与护栏。\n\n[实验协议](../../../Experiment_Protocol.md) · [精确执行记录](../../../CPU_Resource_Ledger.csv) · [GPU 台账](../../../GPU_Resource_Ledger.csv)")
    write(dest/"results"/"observed_status.csv",[x])
    if mid in {m[0] for m in lm_arms}:
        write(dest/"ablation"/"readout_arms.csv",[v for v in lms if v["method"]==mid])
        write(dest/"results"/"composition_readout.csv",[v for v in lm if v["method"]==mid])
        report(dest/"source"/"implementation.md","[共享开发实现](../../../scripts/pilot_lm.py)\n\n基于真实冻结读出。训练型轻量头使用 40 步、单种子。")
    if mid in ("N13","N14","N15","N16","N17","N19"):
        report(dest/"ablation"/"geometry_arms.md","[首检配对](../../../pilot/Numerical_Paired_Comparison.csv) · [开发配对](../../../development/Numerical_Paired_Comparison.csv) · [外部配对](../../../confirmation/Numerical_Paired_Comparison.csv)")
    if mid in ("N13","N14","N15","N16"):
        report(dest/"source"/"p96_launcher.md","[P96 独立进程](../../../scripts/run_p96.py) · [残差与解析 Jacobian](../../N13/source/stage2_residual.py) · [求解及割线](../../N13/source/trust_steps.py)")
    raw_map={"N08":"pilot/n08","N09":"pilot/n09","N10":"pilot/n10","N11":"pilot/n11","N12":"pilot/n12",
             "N16":"pilot/varpro","N17":"pilot/n17","N18":"pilot/n18","N19":"pilot/n19","N20":"pilot/n20"}
    origin=raw_map.get(mid,"pilot/lm" if mid in {m[0] for m in lm_arms} else "confirmation")
    report(dest/"logs"/"index.md",f"[运行目录](../../../{origin})。")
report("Top5_Development_Report.md",f"""
# 最值得保留的五个方向

| 排序 | 方法 | 本轮证据 | 开发判断 |
| --- | --- | --- | --- |
| 1 | N14 分支感知 Broyden | 外部较 B3 {speed(broy)}，{broy['structure_matches']}/{broy['structure_matches_n']} 匹配 | 暂保留工程候选。固定周期刷新消融见外部报告。 |
| 2 | N13 残差信赖域 | 8 开发组成较 B3 {speed(dev['guarded','b3'])}；外部普通分析 TRF {speed(direct)} | 完整残差路线成立，优先用普通分析 TRF 做机制对照。 |
| 3 | N18 同权重 TorchSim 批量 | 八晶体力评估降时 {1-n18_b/n18_s:.1%}；动态冷启动 {relax[1]['time_s']:.2f} 秒 | 有局部收益，需在冻结 P96 优化器合同下测端到端。 |
| 4 | N15 分块 Gauss–Newton | 8 个开发组成较 B3 {speed(q)}，结构全部匹配 | 耦合消融证据有限，结果和统一残差共同归档。 |
| 5 | N20 C2 设备掩码 | 批量 16 较 B2 局部降时 {g20_ratio(16):.2%}；12 个批次配对 token 相同 | 可作为工程调优，尚缺完整吞吐收益。 |

N01 的拓扑检索在 32 个开发组成没有优于普通 kNN 或冻结 C2。N02 的分阶段 FiLM 使用相同参数量和步数对照，普通 FiLM 已获得同等开发似然，未晋级。训练型方向都没有达到三种子和独立生成验收。完整表包含筛查、开发和同环境配对的范围。

[开发对照](development/Numerical_Paired_Comparison.csv) · [20 项实测](N01_N20_Research_Table.md)
""")
report("Top2_Independent_Confirmation.md",f"""
# N13 与 N14 外部验证

32 个组成用相同具有来源记录的 SLICES 输入完成六臂配对。B3 得到 19 份合理 CIF，10 条数值失败，3 条为未确定的结构族。所有失败进入固定分母。候选降时指标只扣除共同诊断，另有原始墙钟和冷启动列。残差一致性检查相对误差上限为 {max_res:.3g}。两优化器守卫实际调用回退，各 {native['fallback_n']} 和 {broy['fallback_n']} 次。目标护栏检查在到达求解器且参考目标可比较的组成上执行。

| 对照 | 完整 P96 降时 | 95% CI | 结构匹配 |
| --- | --- | --- | --- |
| 分析 TRF 对 Native B3 | {speed(direct)} | {ci(direct)} | {direct['structure_matches']}/{direct['structure_matches_n']} |
| 分支信赖域对 Native B3 | {speed(native)} | {ci(native)} | {native['structure_matches']}/{native['structure_matches_n']} |
| 分支信赖域对分析 TRF | {speed(change)} | {ci(change)} | {change['structure_matches']}/{change['structure_matches_n']} |
| 分支 Broyden 对 Native B3 | {speed(broy)} | {ci(broy)} | {broy['structure_matches']}/{broy['structure_matches_n']} |
| 分支 Broyden 对固定周期刷新 | {speed(vsperiod)} | {ci(vsperiod)} | {vsperiod['structure_matches']}/{vsperiod['structure_matches_n']} |
| 分支 Broyden 对 Hard B3 | {speed(hard)} | {ci(hard)} | {hard['structure_matches']}/{hard['structure_matches_n']} |

N13 的分支信赖域与分析 TRF 对同一外部 MC3D 晶体给出了与 B3 双向 StructureMatcher 不同的终点。它的原目标仍然通过容差。其 ALIGNN 带隙代理最大绝对差为 {px['guarded'][2]:.3f} eV。N14 最大带隙代理差为 {px['broyden'][2]:.3f} eV，最大形成能代理差为 {px['broyden'][1]:.3f} eV/原子。代理差异用于端点比较。

首次执行识别到外部编码器的尾随空格使旧 P96 评估入口无法通过语法检查。修复后使用原 32 条输入的相同令牌序列、预注册门槛与臂顺序复跑。保留首次记录，并单列资源。作者完整 Alex-20 原始包缺认证副本，提供可获得集合的严格组成、项目源结构族检查及对应限制。 

[冻结协议](confirmation/Independent_Protocol.md) · [配对结果](confirmation/Numerical_Paired_Comparison.csv) · [代理结果](confirmation/External_Proxy_Pairs.csv) · [准入清单](datasets/external/External_Geometry_Admissions.csv)
""")
baseline=js("baselines/baseline_summary.json")
online_result=e/"baselines/online/baselines/pipeline/pipeline_result.json"
online_time=wtm("baselines/online/continuous_pipeline.time")
if online_result.is_file() and online_time and online_time[-1]==0:
    online=json.loads(online_result.read_text())
    online_statement=f"连续八请求运行 {online_time[0]:.2f} 秒，得到 {online['reasonable_cifs']} 份合理 CIF 和 {online['unique_reasonable']} 个唯一结构，吞吐 {60*online['unique_reasonable']/online_time[0]:.2f} 个合理唯一 CIF/min，计入进程启动和模型加载。"
else:
    online_statement="连续八请求计时的最终记录未就绪。"
report("RTX4090_Baseline_Profile.md",f"""
# RTX 4090 本机基线

RTX 4090 有 24,564 MiB 设备显存，驱动 620.73.04，CUDA 运行驱动 13.5；冻结 Torch 构建为 2.9.0+cu128。i9‑14900K 为 24 物理核心、32 逻辑线程，内存 62 GiB，启动时工作盘约 3.4 TiB 可用。CPU 环境 Python 3.10.22、SciPy 1.15.3、OpenBLAS 0.3.29、GCC 13.3。异构性能实测最高 16 批，每个冻结权重严格载入 51,370,496 个参数。主要批量实测用种子 9301。

| 批大小 | token/s | 请求/s | EOS/原生解析 |
| --- | ---: | ---: | ---: |
"""+ "\n".join(f"| {r['batch']} | {float(r['tokens_per_s']):.1f} | {float(r['requests_per_s']):.2f} | {r['eos']}/{r['native']} |"
                 for r in read("baselines/dense_gpu_batch.csv"))+
f"""

GPU 读取和 CPU 调度区间有重叠，逐项时间不加总。Dense 基线无 KV cache。对照采用 P107 SlotKV，驻留量在本次批量试跑为 545,259,520 字节。设备 mask 的局部收益报告在 N20。

本轮 8 条真实 C2 请求得到 8 份合理 CIF、8 个唯一结构，D4 选出 3 个不同结构。形成能、带隙和联合代理命中均为 8/8；三个 D4 入选项联合代理均通过。入选两两指纹距离 {min(baseline['selected_pairwise_distances']):.3f} 至 {max(baseline['selected_pairwise_distances']):.3f}。P96 入口中位 {baseline['p96_median_s']:.3f} 秒，冻结 NequIP 精修区间合计约占 {baseline['nequip_share']:.1%}。Stage 2 B3 求解器内部计时约占 {baseline['stage2_share']:.1%}，本比例不含 B3 包装和首次准备。CIF 读回有独立计时，写出与几何判定共用冻结旧后处理区间。

{online_statement} P410 的 **70.50 → 52.92** 为历史固定资源重放值，计时范围和输入队列单列。 

[本机逐阶段记录](RTX4090_Stage_Breakdown.csv) · [模型实测参数](MatterGPT_Model_Profile.csv) · [连续流水线结果](baselines/online/baselines/pipeline/pipeline_result.json)
""")
report("Innovation_Comparison_with_B3.md",f"""
# 与冻结 B3 的比较

P406 在旧机的 58 个组成上给出 Native +7.05% 和 Hard +5.14% 降时，两个协议均保留 51/51 的求解轨迹和 CIF 字节。新机在外部队列上直接测了同一 B3 的 Native 和 Hard。Hard 相对 Native 的差异为 {speed(cf['hard_b3','b3'])}，95% CI {ci(cf['hard_b3','b3'])}。

普通分析 TRF 对 Native B3 的完整 P96 降时 {speed(direct)}，95% CI {ci(direct)}，相比 B3 出现一个结构和代理差异。N14 保持 19/19 匹配，完整 P96 降时 {speed(broy)}，95% CI {ci(broy)}，其分析 Jacobian 共享了残差求解收益。相较固定周期刷新只有 {speed(vsperiod)}，95% CI {ci(vsperiod)}。N13 新增分支控制相对分析 TRF 为 {speed(change)}，95% CI {ci(change)}。后续研究应使用同目标的直接分析 TRF 和固定周期刷新作为主消融控制，重点解释边界分支的收益和不同局部极小值的几何影响。

[外部验证](Top2_Independent_Confirmation.md) · [开发配对](development/Numerical_Paired_Comparison.csv)
""")
report("Final_Second_Innovation_Decision.md",f"""
# 第二创新点最终裁决

**RETAIN_B3。** 本轮 20 个编号已逐项登记，按真实证据给出首检、继续研发、停止或阻塞状态。N09 已替换历史失败的等价 GFlowNet 路径处罚方案，粒子 Gibbs 的结果限于有限状态。

最值得继续的论文方向是 N14 和 N13。N14 在外部 32 个组成上较 Native B3 降时 **{speed(broy)}**，95% CI **{ci(broy)}**。19 份成功结构全部匹配。与固定周期更新的新增差异为 **{speed(vsperiod)}**，95% CI **{ci(vsperiod)}**。N13 的直接残差 TRF 较 B3 降时 **{speed(direct)}**，95% CI **{ci(direct)}**；新增分支守卫法相较直接 TRF 为 **{speed(change)}**，两路线各有 1 份外部端点和 B3 不匹配。独立结果支持相同 P96 目标的残差求解路线，下一轮优先围绕可证明的守卫或更有效的 Jacobian 更新建立增量证据。

| 交付 | 结果 |
| --- | --- |
| 冻结环境 | 原仓库 C2、B3 和论文 R2 哈希复验通过 |
| 外部验证 | 32 个组成，192 臂次，首轮语法适配失败和修正另存 |
| 冷启动基线 | {online_statement} |
| 本机 GPU 使用 | 保守以 GPU 工作进程占用墙钟计 {gpu_total:.2f} 秒，约 {gpu_total/3600:.4f} GPU·小时，包含失败及编译 |
| CPU | 已计量进程累计 {cpu_total:.1f} 核秒，含首轮错误及回退。独立适配和文献人工审计不在进程表内 |
| 论文 | 继续采用 C2+B3，论文 R2 未修改 |

最值得继续深入的五项为 N14、N13、N18、N15、N20。N01、N03、N06、N07、N10、N16、N17、N19 的当前机制在各自首检停止。N08 缺少可归因的真实失败对，N12 缺有完整端点的校准候选池。N02、N04、N05、N09、N11 只保留相应的开发、有限状态或准入证据。其余方法的停止或保留原因见 20 项表。若论文以当前证据交付，无需为本次研究替换 B3。若继续攻关，优先补 N14 的固定周期消融与多分支难例，另行补关键资产的可认证完整训练快照。

[20 项研究总表](N01_N20_Research_Table.md) · [Top 5](Top5_Development_Report.md) · [外部确认](Top2_Independent_Confirmation.md) · [热冷基线](RTX4090_Baseline_Profile.md) · [GPU 台账](GPU_Resource_Ledger.csv)
""")
print(f"20 rows · GPU {gpu_total:.2f} s · CPU {cpu_total:.2f} core-s")
