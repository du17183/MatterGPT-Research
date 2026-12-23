"""Render the reports only after outcome and identity checks have completed."""
from collections import Counter
import csv
from pathlib import Path
import re
from datetime import datetime, timedelta, timezone
from data189 import dump,sha,write_csv
from prepare200 import R,D,OLD,read
from stats200 import P200,P201,P205

P202=R/"P202_downstream_success_dataset"
P203=R/"P203_DCSG_algorithm"
P204=R/"P204_independent_generation"


def write(dir,name,text):
    (dir/name).write_text(text.strip()+"\n")


def csvrows(file):
    return list(csv.DictReader(file.open()))


def pp(x):
    return "未核查" if x in (None,"") else f"{float(x)*100:.2f}"


def number(x):
    return "未核查" if x in (None,"") else f"{float(x):.3f}"


def ci(d,kind="pp",signed=False):
    f=pp if kind=="pp" else number
    if signed and d["mean"] not in ("",None) and float(d["mean"])>0:
        return f"+{f(d['mean'])} [{f(d['lo'])}, {f(d['hi'])}]"
    return f"{f(d['mean'])} [{f(d['lo'])}, {f(d['hi'])}]"


def fact():
    d=read(D/"P200_decision.json")
    arms=csvrows(P205/"P205_Composition_Topology_Factorial.csv")
    costs={(r["arm"],r["mode"]):r for r in csvrows(P200/"P200_Compute_Cost.csv")}
    idx={(r["arm"],r["mode"]):r for r in arms}
    gain=d["core"]
    effects={(r["contrast"],r["mode"],r["metric"]):r for r in csvrows(P200/"P200_Contrast_Effects.csv")}
    native_d4=effects["native_gain","D4","q_rate"]
    topo_valid=effects["topology_main","RAW","valid"]
    comp_diag={r["metric"]:r for r in csvrows(P200/"P200_Composition_Only_Sensitivity.csv")}
    val=read(D/"input_verification.json")
    repro=read(D/"historical_replay_receipt.json")
    assert repro["rows"]==256 and not repro["failures"]
    old="13.28 [+6.25, +20.31]"
    before="32 目标的新面板已复现同方向收益" if d["independent_native_replicated"] else "32 目标的新面板未确认稳定收益"
    write(P205,"P205_P197_Reproduction.md",f"""
# P197 工程复放与新目标复验

【已直接核查】P195–P199 的 7,768 项父清单全部通过 SHA 校验。使用原 16 个目标复放两个原生自由组成臂，256/256 条请求的 Token、实际组成、输出字符串、原生验证/C2 状态、seed 和 checkpoint SHA 与存档一致。相同字节与重建身份已存，复放队列沿用 P197 的既有端点读数。

| 队列 | 原生 MatterGPT+C2 | 原生 D3 | 目标配对差及95%CI | 目标数 |
|---|---:|---:|---:|---:|
| P197 冻结 | 43.75% | 57.03% | {old} pp | 16 |
| P200 新目标 N0/N1 | {pp(idx['N0','RAW']['q_rate'])}% | {pp(idx['N1','RAW']['q_rate'])}% | {ci(gain['native_gain'],signed=True)} pp | 32 |

【已直接核查】{before}。新队列来自公开 Calibration，同 P184/P189/P190/P197/P199 排除清单无组成或目标组合交叠，训练 Seed 与冻结 P197 相同。P146 Final 未打开。新增 32 个目标各 8 条，每臂 256 条，均用同一 P96 和 ALIGNN 代理。区间仅代表目标层面不确定度。

[复放原始请求](../data/p200_historical_replay.jsonl) · [复放身份核对](../data/historical_replay_receipt.json) · [独立目标锁](../data/targets_receipt.json)
""")
    t=[]
    for a in ("N0","N1","X00","X01","X10","X11"):
        r=idx[a,"RAW"]
        cost=costs[a,"RAW"]
        vals=[pp(r[k])+"%" for k in ("valid_composition","accepted_graph","valid","unique_ratio","eform_hit","gap_hit","joint","q_rate")]
        t.append("| "+" | ".join([a,*vals,number(cost["qualified_unique_per_min_est"])])+" |")
    table="\n".join(t)
    names={"native_gain":"原生 D3–AR","canonical_diag":"规范 X11–X00","composition_main":"组成主效应",
           "composition_given_TM":"固定 AR 拓扑，换组成 (X10–X00)",
           "composition_given_TD":"固定扩散拓扑，换组成 (X11–X01)",
           "topology_main":"拓扑主效应","topology_given_CM":"固定 AR 组成，换拓扑 (X01–X00)",
           "topology_given_CD":"固定 D3 组成，换拓扑 (X11–X10)","interaction":"交互",
           "canonical_transport":"规范对角线差减原生差"}
    differences=[]
    for k,v in names.items():
        x=gain[k]
        differences.append(f"| {v} | {ci(x,signed=True)} | {number(x.get('p_holm')) if 'p_holm' in x else '—'} | {x['win']}/{x['tie']}/{x['loss']} |")
    diff="\n".join(differences)
    write(P205,"P205_Source_of_Gain_Analysis.md",f"""
# P200 收益归因

【已直接核查】每个目标先抽 8 条组成，各给两路拓扑一条请求。原生 N0/N1 分开保持原生采样。X00、X01 的每条归一组成逐位相同，X10、X11 同理。两路拓扑接收同一绝对计量、同一元素顺序、同一总原子数和同一目标 E/B。256 对/来源全部验证。共 1,536 个新拓扑请求，组成在四臂中按来源共享 512 个真实提议。原生记录与 4,858 个完整 Token 概率向量关联。

| 组别 | 合法组成 | 可重建图读出 | 合理 CIF | 合理唯一 | 能量命中 | 带隙命中 | 联合命中 | 合格唯一 | 合格唯一/min 估计 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{table}

| 对比 | RAW 合格唯一差，pp [95% CI] | Holm p | Win/Tie/Loss |
|---|---:|---:|---:|
{diff}

同一目标八个请求的有效/合格唯一结构按 P197 冻结匹配口径分组。逐目标 CIF 失败、无标签和重复均保留在相应分母。形成能容差 0.35 eV/atom，带隙 0.50 eV，评价为冻结 ALIGNN 代理。每种方法的 RAW 和选择后 D2/D4 指标见表，D2/D4 仅释放三条，统计分母不同。

【已直接核查】D4 释放三个候选时，原生 D3 比 MatterGPT+C2 的合格唯一差为 {ci(native_d4,signed=True)} pp。主要 RAW 对照的请求分母仍为八。固定组成后替换扩散拓扑的平均合理 CIF 差为 {ci(topo_valid,signed=True)} pp。Train-only 组成诊断中，D3 提议平均多 {ci(comp_diag['atoms'],'atoms',signed=True)} 个原子，形成能绝对误差变化 {ci(comp_diag['E_error'],'eform',signed=True)} eV/atom、带隙绝对误差变化 {ci(comp_diag['B_error'],'gap',signed=True)} eV。代理误差和组成大小提供机制线索，均未改变放行判据。

【已直接核查】有 {val['p200_factorial']['canonically_reordered']}/512 个提议的原子顺序经接口调整。原生日志和规范化端点彼此独立保存。交互通过差中差得到。结构生成能力差异反映各自冻结模型加接口的整体效果，也包含历史模型训练差异。端到端分钟产出由阶段计时推算，固定八次请求本身并未固定相同秒数。

[作用量全表](../P200_composition_topology_factorial/P200_Contrast_Effects.csv) · [CIF 和完整逐目标数据](../P200_composition_topology_factorial/P200_Factorial_Experiment.csv) · [原始成本](../P200_composition_topology_factorial/P200_Compute_Cost.csv)
""")
    exc=lambda k:ci(gain[k],signed=True)
    write(P200,"P200_Composition_Effect_Analysis.md",f"""
# 组成生成器效应

以 D3 的组成提议替换 MatterGPT 提议后，固定 AR 拓扑差 {exc('composition_given_TM')} pp，固定条件扩散差 {exc('composition_given_TD')} pp。平均 {exc('composition_main')} pp，Holm p {number(gain['composition_main']['p_holm'])}。两种来源的原子顺序、绝对计量、提议有效性及冻结目标均见公共接口的原始审计。以上是对换组成模块的实现效应。

[归因全文](../P205_final_decision/P205_Source_of_Gain_Analysis.md)
""")
    write(P200,"P200_Topology_Effect_Analysis.md",f"""
# 拓扑生成器效应

在完全相同的 AR 组成池中，替换冻结拓扑差 {exc('topology_given_CM')} pp。在完全相同的 D3 组成池中差 {exc('topology_given_CD')} pp。平均 {exc('topology_main')} pp，Holm p {number(gain['topology_main']['p_holm'])}。历史训练曝光、初始化、生成架构和图表示是两个冻结拓扑包的组成部分。该差值无法单独辨认这些因素。

[归因全文](../P205_final_decision/P205_Source_of_Gain_Analysis.md)
""")
    write(P200,"P200_Interaction_Analysis.md",f"""
# 组成与拓扑交互

交互为 (X11−X10)−(X01−X00)，估计 {exc('interaction')} pp，Holm p {number(gain['interaction']['p_holm'])}。规范对角线效应与原生差的变化为 {exc('canonical_transport')} pp。运输敏感性按冻结的 3pp 及配对区间描述。仅某对角线较高无法证明统计交互。模型、目标、采样带和结构回执均可追溯。

[归因全文](../P205_final_decision/P205_Source_of_Gain_Analysis.md)
""")
    state="RELEASE" if d["P202_release"] else "HOLD"
    write(P200,"P200_GO_STOP_Decision.md",f"""
# P200 放行判定

**P202 {state}**。原生新目标差 {exc('native_gain')} pp，组成主效应 {exc('composition_main')} pp。按照冻结门同时检查原生复验、组成最小重要差、组间区间、两个简单效应及规范运输。完整的因果归因比较按固定目标和组成实施，试验仅包括一个历史训练 Seed。

[锁](../data/analysis_lock.md) · [机器可读决定](../data/P200_decision.json)
""")
    return d


def response():
    q=csvrows(P201/"P201_Composition_Response.csv")
    e=csvrows(P201/"P201_Control_Contrasts.csv")
    index={(r["case"],r["arm"],r["metric"]):r for r in q}
    dif={(r["case"],r["arm"],r["metric"]):r for r in e}
    evidence=read(D/"P201_stats_ready.json")
    tab=[]
    for c in ("Validation","Calibration","ALL"):
        for a in ("energy","gap","joint","rng_only","shuffle","mean","no_target"):
            x=index[c,a,"composition_changed"]
            tv=index[c,a,"composition_distribution_TV"]
            row=tuple(index.get((c,a,k)) for k in ("E_own_slope","B_own_slope"))
            tab.append("| "+" | ".join([c,a,ci(x),number(tv["mean"]),
                    *[ci(t,kind="slope") if t and t["n"]!="0" else "—" for t in row],x["n"]])+" |")
    table="\n".join(tab)
    controls="\n".join("| "+" | ".join([c,a,ci(dif[c,a,"q_rate"],signed=True),
                 ci(dif[c,a,"joint"],signed=True),ci(dif[c,a,"valid"],signed=True)])+" |"
                 for c in ("Validation","Calibration","ALL") for a in ("shuffle","mean","no_target"))
    p=read(D/"targets.json")["response"]
    detail=[]
    rosters=[]
    for r in p:
        for name,props in r["interventions"].items():
            row=dict(target=r["id"],cohort=r["cohort"],policy=name,e=props["y"][0],b=props["y"][1],**props["support"])
            rosters.append(row)
    write_csv(P201/"P201_Support_Density.csv",rosters)
    for case in ("Validation","Calibration"):
        count=Counter((r["policy"],r["category"]) for r in rosters if r["cohort"]==case)
        for policy in p[0]["interventions"]:
            detail.append(f"| {case} | {policy} | "+ " | ".join(str(count[policy,m]) for m in ("interpolation","boundary","sparse","exterior"))+" |")
    strata="\n".join(detail)
    write(P201,"P201_Support_Density_Analysis.md",f"""
# P201 条件支持密度

【已直接核查】在 19,508 条冻结训练标签的二维标准化空间中计数，无配方输入。半径 0.25，记录最近 64 距离。超出训练属性极值或 64 阶距离大于 1.0 归为外推，半径内少于 8 归低支持，少于 32 或超出 P1–P99 归边界，其余归插值。这是统计覆盖，真实热力学可实现性尚未验证。下表所有组每个 12 目标。无目标混合逐条来自训练标签。

| 队列 | 条件 | 插值 | 边界 | 低支持 | 外推 |
|---|---|---:|---:|---:|---:|
{strata}

[逐目标密度](P201_Support_Density.csv)
""")
    E=index["Calibration","energy","E_own_slope"]
    B=index["Calibration","gap","B_own_slope"]
    own_energy=E["lo"] not in (None,"") and float(E["lo"])>0
    own_gap=B["lo"] not in (None,"") and float(B["lo"])>0
    write(P205,"P205_Property_Response_Analysis.md",f"""
# P201 自由组成属性响应

【已直接核查】公开 Validation 和独立 Calibration 各 12 个目标，八种策略，各 8 请求，共 1,536。仅修改冻结 D3 的组成 GRU 所见属性，图扩散始终看到目标原属性。组成 intervention 和所有对照使用相同原始 RNG 带，只有 rng_only 单独改变组成 RNG。拓扑保持按目标和提议位次的配对随机带。随机控制有三项，打乱目标、训练均值、对训练标签分布做边际化。最后一项仅通过与请求目标无关的训练标签抽样产生组成，未使用一个未经训练的零嵌入。

| 队列 | 干预 | 绝对组成变化率 % [95% CI] | 元素边际 TV | 形成能自身斜率 [95% CI] | 带隙自身斜率 [95% CI] | 目标数 |
|---|---|---:|---:|---:|---:|---:|
{table}

| 队列 | 对照减正确目标 | 合格唯一差 pp | 联合命中差 pp | 合理结构率差 pp |
|---|---|---:|---:|---:|
{controls}

斜率以单轴目标变化作分母，仅用于同提议位次两侧 ALIGNN 均可用的组，完整响应覆盖数见 CSV。原始分母上的结果一起报告。显示的是双侧描述性区间，不能把多列事后挑出的非零当作正式确认。Train-only 组成诊断回归的验证 MAE 为形成能 {evidence['proxy_fit']['val_MAE'][0]:.3f} eV/atom、带隙 {evidence['proxy_fit']['val_MAE'][1]:.3f} eV，诊断与最终代理走独立字段，不参与候选筛选。

【已直接核查】代理版本与 P197 完全一致。P146 报告在 MP20 重复公式中，对无可匹配训练 ID 子集的形成能/带隙 MAE 是 0.0518 eV/atom / 0.1922 eV，带隙结构对差值的 MAE 为 0.3650 eV，这些来自历史参考。生成 CIF 尚未得到逐结构真实标签。ALIGNN 训练域与 MP 来源相关，生成候选是否复现代理权重见过的具体结构无法核查。当前只统计了候选是否落入 P196 的训练组成集合；无法把这一集合充作 ALIGNN 完整训练域或给外推不确定性下确证。

[P146 评价器来源](../../P146_mattergpt_learning_capacity_diagnosis/P146G_property_evaluator/P146G_Property_Evaluator_Audit.md) · [逐请求干预](../P201_property_response/P201_Target_Intervention.csv) · [目标支持密度](../P201_property_response/P201_Support_Density_Analysis.md) · [完整输出](P205_Property_Hit_Results.csv)
""")
    write(P201,"P201_Property_Response_Analysis.md","# P201 响应报告\n\n[阅读配对干预、分层结果及代理边界](../P205_final_decision/P205_Property_Response_Analysis.md)")
    write(P201,"P201_GO_STOP_Decision.md",f"""
# P201 判定

独立 Calibration 固定拓扑条件后，组成路径的形成能斜率 {ci(E,'slope')}，带隙斜率 {ci(B,'slope')}。即使组成分布改变，端点代理方向与命中仍需分别核查。两个轴的独立区间下界同为正的判据为 {'通过描述性检查' if own_energy and own_gap else '未达到'}。本阶段的信息定位为机制诊断。
""")
    return dict(E=E,B=B,both=own_energy and own_gap)


def cost():
    data=[]
    zone=timezone(timedelta(hours=8))
    for p in sorted((R/"logs").glob("*.host.log")):
        s=p.read_text()
        h=re.findall(r"^hold_(?:start|end)=([\d.]+)$",s,re.M)
        if len(h)!=2:
            raise ValueError(f"Missing GPU lease bounds: {p}")
        u=re.findall(r"^(GPU-[\w-]+), (\d+) MiB, (\d+) %$",s,re.M)[-1]
        a,b=map(float,h)
        t=int(p.name[1:4])
        data.append(dict(stage=t,host=s.splitlines()[0],uuid=u[0],release_mem_MiB=int(u[1]),
             start=datetime.fromtimestamp(a,zone).isoformat(),end=datetime.fromtimestamp(b,zone).isoformat(),
             seconds=b-a,gpu_h=(b-a)/3600,log=str(p.relative_to(R))))
    write_csv(P205/"P205_GPU_Lease_Ledger.csv",data)
    total=sum(x["gpu_h"] for x in data)
    assert total<=16 and all(x["release_mem_MiB"]<=32 for x in data)
    for stage,cap in ((200,5),(201,1),(202,1),(203,5),(204,4),(205,0)):
        assert sum(x["gpu_h"] for x in data if x["stage"]==stage)<=cap
    clocks=[]
    for tag in ("p200_factorial","p201_response"):
        q=D/tag
        g=read(q/"evaluation/work/geometry_receipt.json")
        paths=[q/f"evaluation/work/{k}/receipt.json" for k in ("p0","alignn")]
        p0,alignn=(read(p)["wall_s"] for p in paths)
        clocks.append(f"| {tag} | {g['requests']} | {g['job_count']} | {g['seconds']:.1f} | {g['warm_s']:.1f} | {p0:.1f} | {alignn:.1f} |")
    cpu="\n".join(clocks)
    v="\n".join(f"| P{p['stage']} | {p['seconds']:.2f} | {p['gpu_h']:.5f} | {p['uuid']} |" for p in data)
    write(P205,"P205_Compute_Cost_Summary.md",f"""
# P205 GPU 与 CPU 台账

【已直接核查】本轮持卡 **{total:.5f} GPU·h**，使用 compute-1 的空闲 GPU 1、5，CUDA 租约初始和释放均有日志。

| 阶段 | 秒 | GPU·h | UUID |
|---|---:|---:|---|
{v}

| 阶段 | 下游请求 | 不同重建作业 | CPU 重建墙钟秒 | 冷启动秒 | P0 秒 | ALIGNN 秒 |
|---|---:|---:|---:|---:|---:|---:|
{cpu}

候选数均为每目标八条。原生 MatterGPT 的一次调用同时属于一条联合原生序列，账本保持其总时间，另跑的组成边界观测计入 GPU 实际租约，不向原生组的部署路径重复计费。交叉组的组成推理与拓扑推理可分段记时，跨组共享组成物理作业在实验租约只计一次，模拟独立部署时在各组分别记费。CPU 费用区分冷启动、重建、实际每个代理任务和按调用时间分摊的公共池开销。每组合理唯一分钟产出是该分摊口径下的热启动估算。正式同墙钟实验仍待独立预算与种子确认。

[逐卡账本](P205_GPU_Lease_Ledger.csv) · [P200 逐臂费用](../P200_composition_topology_factorial/P200_Compute_Cost.csv) · [P201 逐臂费用](../P201_property_response/P201_Compute_Cost.csv)
""")
    return total


def pending(d):
    assert not d["P202_release"],"P202 released. Generate and validate repeated-label datasets before final assembly."
    why="P200 locked independent replication and composition attribution prerequisites were not both passed"
    for folder,names in {
       P202:("P202_Downstream_Success_Dataset.csv","P202_Data_Manifest.csv","P202_Success_Rate_Uncertainty.csv"),
       P203:("P203_Success_Prediction_Results.csv","P203_Composition_Reweighting.csv","P203_Search_Baseline_Comparison.csv"),
       P204:("P204_Independent_Target_Results.csv","P204_Free_Composition_Generation.csv","P204_Property_Hit_Results.csv",
             "P204_Composition_Diversity.csv","P204_Paired_Effects.csv","P204_Compute_Efficiency.csv"),
       P205:("P205_Success_Predictor_Results.csv","P205_Probability_Calibration.csv","P205_Composition_Reweighting_Results.csv",
             "P205_Prefix_Value_Model_Results.csv","P205_Independent_Generation_Results.csv")
    }.items():
        for n in names:
            write_csv(folder/n,[dict(status="NOT_RUN",reason=why,n=0)])
    for folder,names in {
       P202:("P202_Label_Definition.md","P202_Leakage_Audit.md","P202_Sampling_Coverage.md","P202_GO_STOP_Decision.md"),
       P203:("P203_Success_Predictor_Architecture.md","P203_Probability_Calibration.md","P203_Prefix_Value_Model.md",
             "P203_Prefix_Supervision_Audit.md","P203_Compute_Cost.md","P203_GO_STOP_Decision.md"),
       P204:("P204_GO_STOP_Decision.md",)
    }.items():
        for n in names:
            write(folder,n,f"# {Path(n).stem}\n\n**NOT_RUN**。P200 的原生独立复验与组成归因门未同时通过。本阶段实施和成本均为零。\n\n[实际裁决](../P205_final_decision/P205_GO_STOP_Decision.md) · [后续再立项的设计](../P205_final_decision/P205_Optional_Formal_Confirmation_Protocol.md)")
    write(P205,"P205_Downstream_Success_Dataset.md","""
# P202 重复下游成功率数据

**NOT_RUN**。本轮 P200 中每个提议只给各指定拓扑一次尝试。少数相同化学计量碰巧重复不具有锁定的八次预算或组成和目标双重独立划分。P201 重抽和干预也为成对的单请求端点，不能充作同一组成与目标的八次重复。未训练 V、校准器、重排或前缀模型。既有单次事件保存在原始账本。

候选标签条件为真实周期图通过、合理 CIF、目标内可匹配唯一和同时命中冻结代理容差。部署事件建议用每组成 8 次的命中计数 `k` 和预算内至少一次合格的二元量分别记。两种概率不存在无约束可替换关系。待正式放行后将同时冻结重复 RNG、可见特征、跨组成和目标划分以及完整失败计数。
""")
    write(P205,"P205_Claim_Evidence_Matrix.md","""
# 论文证据矩阵

| 说法 | 证据等级与材料 | 口径 |
|---|---|---|
| P197 两个原生自由生成臂可以被准确复放 | 已直接核查 · [复放](P205_P197_Reproduction.md) | 原来权重和原目标的工程等价 |
| 同预算请求数下可拆分并比较组成、拓扑冻结模块 | 已直接核查 · [归因分析](P205_Source_of_Gain_Analysis.md) | 通用接口限定域、固定同一训练 Seed，归因到实现 |
| 改变目标属性会改变部分组成提议，端点响应需检验方向 | 已直接核查 · [属性干预](P205_Property_Response_Analysis.md) | 共随机带，图区间是冻结组的代理诊断 |
| DCSG 的成功率预测或前缀引导已有真实增量 | 无法核查 · [最终判定](P205_GO_STOP_Decision.md) | 对应阶段未被上游门放行 |
| 大量新物性命中、材料稳定性与跨训练 Seed | 无法核查 | 本轮仅冻结代理与 19501 |
| 只有本研究把下游晶体结果用于改善组成生成 | 有近似先例 · [查新](P205_Literature_Novelty_Audit.md) | 证据不支持广义首创 |
""")


def conclusion(d,response_data,gpu):
    c=d["core"]
    done="STOP" if d["topology_effect_supported"] or (c["native_gain"]["hi"]<=0) else "INCONCLUSIVE"
    assert not d["P202_release"]
    case="原生两流程的新目标差区间含 0" if not d["independent_native_replicated"] else "原生收益在新目标上为正，但组成独立增量没有过门"
    write(P205,"P205_GO_STOP_Decision.md",f"""
# P205 下游成功率感知组成生成裁决

**{done}，本轮不放行第二创新点。** {case}，P202 未解锁。

- 原生 D3 相对 MatterGPT+C2 的 32 新目标差 **{ci(c['native_gain'],signed=True)} pp**；原 16 目标 256 条请求全部精确复放。
- 组成主效应 **{ci(c['composition_main'],signed=True)} pp**，拓扑主效应 **{ci(c['topology_main'],signed=True)} pp**，组成与拓扑交互 **{ci(c['interaction'],signed=True)} pp**。四臂共享真实组成接口。
- P201 固定图条件的独立组成响应，形成能 **{ci(response_data['E'],'slope')}**，带隙 **{ci(response_data['B'],'slope')}**。这是终点参考模型的代理斜率。
- P202 数据扩张、P203 成功率预测/重加权/前缀引导、P204 新训练 Seed 验证的状态均为 **NOT_RUN**。没有 V 的 AUC 或同预算 DCSG 生成结果可供裁决。
- 新持卡 **{gpu:.5f} GPU·h**。所有代理命中按照既有两属性容差，P146 Final 未使用。

【由数据推断】可写论文的计算机研究产物是可交换组成接口、原生复验和分解实验。仅有 D3 整体收益时可保留为强基线，组成前缀指数加权存在 FUDGE/RAD 级别的先例，需要独立机制和实证。一个冻结训练 Seed 的阴性或较弱结果无法排除其他数据条件下的收益。

[证据矩阵](P205_Claim_Evidence_Matrix.md) · [最相近先例](P205_Literature_Novelty_Audit.md)
""")
    write(R,"P205_README.md",f"""
# P200–P205 下游成功率感知组成生成

**{done}，DCSG 暂不进入论文第二创新点。** P200 原队列复放和 32 新目标交叉完成，P201 的两层属性响应与置乱完成。P202–P204 按最初门槛留为 NOT_RUN。训练 Seed 19501 保持冻结。本轮 GPU {gpu:.5f} 小时。

- [工程复放与新目标](P205_final_decision/P205_P197_Reproduction.md)
- [组成与拓扑交叉归因](P205_final_decision/P205_Source_of_Gain_Analysis.md) · [RAW/D2/D4 总表](P205_final_decision/P205_Composition_Topology_Factorial.csv)
- [自由组成条件响应](P205_final_decision/P205_Property_Response_Analysis.md) · [完整生成及评价](P205_final_decision/P205_Property_Hit_Results.csv)
- [最终判定](P205_final_decision/P205_GO_STOP_Decision.md) · [计算账本](P205_final_decision/P205_Compute_Cost_Summary.md)
- [查新](P205_final_decision/P205_Literature_Novelty_Audit.md) · [选做的正式验证设计](P205_final_decision/P205_Optional_Formal_Confirmation_Protocol.md)
- [全部组成概率和拓扑](data/) · [执行锁](data/prereg.md) · [验收证据](data/input_verification.json) · [SHA256 清单](SHA256SUMS)

每条组成和拓扑请求、CIF/代理输出和失败日志存放在 `data/p200_factorial` 与 `data/p201_response`。历史模型权重在原目录，`data/frozen_parent.json` 锁定资产身份。
""")


if __name__=="__main__":
    diversity=csvrows(P205/"P205_Composition_Diversity.csv")
    property_hits=csvrows(P205/"P205_Property_Hit_Results.csv")
    other=csvrows(P205/"P205_Composition_Topology_Factorial.csv")
    factor_group=csvrows(P200/"P200_Factorial_Experiment.csv")
    write_csv(P205/"P205_Composition_Diversity_Combined.csv",
        [dict(experiment="P200",**x) for x in other if x["mode"]=="RAW"]+
        [dict(experiment="P201",**x) for x in diversity])
    write_csv(P205/"P205_Property_Hit_Results_Combined.csv",
        [dict(experiment="P200",**x) for x in factor_group]+
        [dict(experiment="P201",**x) for x in property_hits])
    d=fact()
    a=response()
    b=cost()
    pending(d)
    conclusion(d,a,b)
