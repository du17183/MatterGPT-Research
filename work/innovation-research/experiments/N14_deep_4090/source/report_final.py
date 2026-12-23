"""Finalize research decision from actual frozen and new external records."""
from collections import Counter
import json
from report_utils import lab,read,js,save,put,time,pct,ci,effect,sel,val,md

trial=read("Independent_Confirmation_Results.csv")
lock=js("confirmation/execution_lock.json")
raw=read("confirmation/Raw_P96_Arms.csv")
proxy=read("confirmation/Proxy_Paired_Deltas.csv")
matrix=read("N14_A_H_Pilot_Results.csv")
b1=read("development/mechanisms/Paired_Results.csv")
diag=js("development/report_values.json")
m=lock.get("strongest_end_to_end_mature","trf_jac")
fixed=lock.get("selected_fixed","deep_p2")
candidate=lock.get("new_arm","deep_trf_slots")
ab=lock.get("ablation","deep_full")
b3=sel(trial,candidate,"b3")
direct=sel(trial,candidate,m)
ablat=sel(trial,candidate,ab)
fixed_result=sel(trial,candidate,fixed)
model_previous=sel(trial,"broyden","b3")
strong_trf=sel(trial,"trf_jac","b3")
system=[]
for arm in ("b3","deep_trf_slots"):
    area=lab/"system"/arm/"baselines"
    result=js(f"system/{arm}/baselines/pipeline/pipeline_result.json")
    if not result:
        continue
    p_pool=js(f"system/{arm}/baselines/pipeline/pools.json")[0]
    ids=set(result["selected_ids"])
    distances=[p_pool["distance"][i][j] for i in range(8) for j in range(i+1,8)
               if p_pool["rows"][i]["id"] in ids and p_pool["rows"][j]["id"] in ids]
    s=sum(time(f)[0] for f in area.rglob("*.time") if time(f))
    generated=time(lab/"system/generation.time")[0]
    system.append(dict(arm=arm,reasonable=result["reasonable_cifs"],unique_cif=result["unique_reasonable"],d4_selected=len(ids),
        aggregate_cold_s=s+generated,work_s=s,shared_generation_s=generated,unique_cif_min=60*result["unique_reasonable"]/(s+generated),
        selected_min_fingerprint_dist=min(distances),joint_hits=sum(bool(x.get("joint")) for x in p_pool["rows"])))
put("system/Full_Pipeline_Stage_Summary.csv",system)
whole=time(lab/"system/continuous_run.time")
tab=md(("方案","合理 CIF","唯一 CIF","D4 入选","计费秒","唯一合理 CIF/min","D4 最小指纹距离"),
             [(r["arm"],r["reasonable"],r["unique_cif"],r["d4_selected"],f"{r['aggregate_cold_s']:.2f}",
                 f"{r['unique_cif_min']:.2f}",f"{r['selected_min_fingerprint_dist']:.3f}") for r in system])
save("Full_Pipeline_Performance_Report.md",f"""
# 真实八请求系统对照

冻结 RTX 4090 MatterGPT+C2 实际生成八条同带开发请求，两臂消费这一池。后续运行对应 Stage 2、冻结 NequIP、P0、ALIGNN、D4。表中每臂的计费秒是实测生成冷进程和该臂实际重建及属性评估阶段的总和。同一生成只在物理 GPU 账单记一次。双臂连续脚本墙钟 {whole[0]:.2f} 秒。试验为固定请求规模，未开展固定时间开放队列。

{tab}

数据范围为单开发组成，证据限于系统连通和小规模资源。槽内核试验不等同于最终外部筛选赢家，也不构成替换冻结 B3 的依据。旧 P410 固定资源重放未重复运行。

[系统流水线原始结果](system/Full_Pipeline_Stage_Summary.csv)
""")
px=[r for r in proxy if r["arm"]==candidate]
quality_proxy=bool(px) and all(x["property_guard"]=="True" for x in px)
quality_geometry=bool(b3 and int(b3["reasonable_loss"])==0 and int(b3["structural_matches"])==int(b3["structure_pair_n"])>=1 and
                   int(b3["graph_change"])==0 and int(b3["objective_violation"])==0)
quality_b3=bool(b3 and float(b3["effect"])>=.15 and float(b3["ci_low"])>0)
mature_gain=bool(direct and float(direct["effect"])>=.05 and float(direct["ci_low"])>0)
gate=lock.get("scope")=="FORMAL_CANDIDATE"
complete=bool(b3 and int(b3["n"])==lock["n"])
verdict="CONDITIONAL_GO" if (quality_proxy and quality_geometry and quality_b3 and mature_gain and gate and complete) else "RETAIN_B3"
by_state=Counter(r["status"] for r in raw if r["arm"]=="b3")
save("Geometry_Quality_Guard_Report.md",f"""
# 质量护栏

同批外部 B3 的状态为 {', '.join(f'{k} {v}' for k,v in sorted(by_state.items()))}。候选 {candidate} 与 B3 的双向 StructureMatcher 通过 {val(b3,'structural_matches')}/{val(b3,'structure_pair_n')}，合理端点损失 {val(b3,'reasonable_loss')}，超目标阈值 {val(b3,'objective_violation')}，输入周期拓扑身份变化 {val(b3,'graph_change')}。实际回退 {val(b3,'fallbacks')} 次，费用进入计时。失败与不唯一结构都保留在固定组成分母。

对候选有 {len(px)} 个冻结 P0/ALIGNN 性质配对，按事前界限通过 {sum(r['property_guard']=='True' for r in px)}。形成能和带隙差是代理差异，界限分别为 0.05 eV/原子和 0.15 eV。N13 专项重演表明，精修前可匹配的几何经过 NequIP 仍可能分叉，原标量目标的近似相等不足以确认结构等价。

[几何配对](confirmation/Paired_Requests.csv) · [代理差异](confirmation/Proxy_Paired_Deltas.csv) · [N13 专项回放](N13_Structure_Mismatch_Analysis.md)
""")
save("Full_P96_Performance_Report.md",f"""
# 完整 P96 性能

40 个新开发组成完整运行 D01、冻结 B3、原解析 TRF、逐步刷新、标准单步更新、2/4/8/16 期、上一轮 N14 和 rho 反馈。开发最强固定周期是 {fixed}，适用的成熟最强臂是 {m}。选定后才打开新外部队列。软件共同诊断和冷进程成本单列。冻结 B3 的标量计算数与解析 Jacobian 的次数维持不同量纲。

外部队列事前锁定 {lock.get('n')} 个，实际验证级别为 {lock.get('scope')}。以开发配对差异估计样本量 {lock.get('uncapped_power_sample')}，本次规模的可检测效应约 {pct(lock.get('smallest_detectable_at_n'))}。

"""+md(("比较","降时","95% CI","匹配","成功 CIF","B3 回退"),[(label,effect(r),ci(r),
       f"{val(r,'structural_matches')}/{val(r,'structure_pair_n')}",val(r,"candidate_cif_n"),val(r,"fallbacks"))
     for label,r in ((candidate+" / B3",b3),(candidate+" / "+m,direct),(candidate+" / "+fixed,fixed_result),(candidate+" / "+ab,ablat),
       ("上一轮 N14 / B3",model_previous),("直接 TRF / B3",strong_trf))])+"""

[开发强基线](N14_Strong_Baseline_Comparison.csv) · [独立配对](Independent_Confirmation_Results.csv) · [独立合同](Independent_Confirmation_Protocol.md)
""")
gpu_names=[("学习训练","logs/controller_training.time"),("首次设备探测","logs/controller_device_probe_initial.time"),
           ("设备复核","logs/controller_device_probe.time"),("实时系统生成","system/generation.time")]
gpu=[]
for label,n in gpu_names:
    if (t:=time(lab/n)):
        gpu.append(dict(task=label,device="RTX 4090",reserved_wall_s=t[0],gpu_h=t[0]/3600,cpu_core_s=t[1],exit=t[2],receipt=n))
put("GPU_Resource_Ledger.csv",gpu)
cpu=[]
special={n for _,n in gpu_names}
for f in sorted(lab.rglob("*.time")):
    r=str(f.relative_to(lab))
    if r in special or "_window" in f.name or f.name=="continuous_run.time":
        continue
    if (t:=time(f)):
        cpu.append(dict(task=r.removesuffix(".time"),scope="measured_process",wall_s=t[0],cpu_core_s=t[1],exit=t[2],receipt=r))
for f in sorted((lab/"development/replay").glob("resources*.csv"))+sorted((lab/"datasets/counterfactual").glob("resources*.csv")):
    name=str(f.relative_to(lab))
    for r in read(name):
        cpu.append(dict(task=r["case"],scope="counterfactual" if "counterfactual" in name else "replay",
                        wall_s=float(r["wall_s"]),cpu_core_s=float(r["cpu_core_s"]),exit=0,receipt=name))
put("CPU_Resource_Ledger.csv",cpu)
gpu_s=sum(x["reserved_wall_s"] for x in gpu)
cpu_s=sum(x["cpu_core_s"] for x in cpu)+sum(x["cpu_core_s"] for x in gpu)
save("N14_Research_Total_Table.md","# N14-DEEP 研究总表\n\n"+
    md(("方法","相对 B3 降时","相对成熟基线","95% CI","完整 Jacobian 次数","质量匹配","独立验证","裁决"),
       [(r["direction"],r["relative_B3"],r["relative_analytic_TRF"],r["CI95_vs_TRF"],r["jacobian_calls"],
         r["matched"],"开发证据",r["decision"]) for r in matrix]+
       [(candidate,effect(b3),effect(direct),ci(direct),val(direct,"full_jacobian_calls"),
         f"{val(b3,'structural_matches')}/{val(b3,'structure_pair_n')}",lock.get("scope"),verdict)]))
save("Proposed_Thesis_Chapter4.md",f"""
# 论文第四章处理决定

裁决为 {verdict}。保持 R2 第四章中的冻结 B3、保序有限差分、物理预算和历史证据。N14-DEEP 中受支持的残差导数结论和失败归因作为独立补充研究存档。正式替换应同时满足外部成熟基线增量、结构及代理护栏和系统条件。没有据本轮中间结果改写论文或预定新创新点名称。
""")
save("Final_Second_Innovation_Decision.md",f"""
# N14-DEEP 最终裁决

**{verdict}。** 继续采用冻结 C2+B3，原论文 R2 和上一轮裁决经校验保留。

旧 N14 的 2.03% 领先没有对应的 Stage 2 钩子收益，同样只有 5 个旧成功组成出现签名改变，回退均为 4 次。本轮的新开发对照中有 {diag['branch_positive']}/{diag['branch_cases']} 个组成出现切换，局部有实际导数省时，但尚需完整闭环来验证收益转换。三个模型各三训练种子的实际结果显示 Transformer 的闭环推理慢于 MLP 与 GRU，模型没有超过最强规则及成熟参照。

外部技术路线 {candidate} 相比 B3 的完整 P96 降时为 **{effect(b3)}**，相比成熟最强臂 {m} 为 **{effect(direct)}**，95% CI **{ci(direct)}**。相比固定期 {fixed} 为 **{effect(fixed_result)}**，95% CI **{ci(fixed_result)}**。结构匹配 {val(b3,'structural_matches')}/{val(b3,'structure_pair_n')}，代理护栏通过 {sum(r['property_guard']=='True' for r in px)}/{len(px)}。外部标签 {lock.get('scope')}。正式替换核查中的 B3 降时、成熟基线新增收益、结构、代理、开发晋级，状态依次为 {quality_b3}、{mature_gain}、{quality_geometry}、{quality_proxy}、{gate}。

本轮实际 GPU 进程累计占用 {gpu_s:.2f} 秒（{gpu_s/3600:.4f} GPU·小时），CPU 可核对合计 {cpu_s:.1f} 核秒，包括反事实轨迹、CPU 预处理、模型、真实 P96、失败及回退。环境整备等未单独计量项目不列入精确总和。完整 Alex-20 原始副本仍缺认证，已留存项目按组成与结构身份划分和外部准入限定。

若继续投入，优先用精修前后严格配对来分离 Stage 2 和 NequIP 分叉，再针对实际占比可见的槽内核成本优化。当前论文可保留 B3。

[研究总表](N14_Research_Total_Table.md) · [外部比较](Full_P96_Performance_Report.md) · [质量](Geometry_Quality_Guard_Report.md) · [冷系统复核](Full_Pipeline_Performance_Report.md)
""")
save("environment/Run_Accounting.json",json.dumps(dict(verdict=verdict,external_complete=complete,n_external=lock.get("n"),
    gpu_reserved_s=gpu_s,cpu_core_s=cpu_s,new_arm=candidate,reference=m,p96_b3=b3,p96_mature=direct,matching_ok=quality_geometry,
    proxy_pass=quality_proxy,development_admission=gate,system=system),ensure_ascii=False,indent=2))
print(verdict,"GPU seconds",round(gpu_s,2),"CPU core seconds",round(cpu_s,1),"scope",lock.get("scope"))
