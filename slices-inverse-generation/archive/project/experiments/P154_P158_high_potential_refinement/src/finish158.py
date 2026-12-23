"""Build results and evidence inventory after the frozen backends have all returned."""
from collections import Counter
from pathlib import Path
import shutil
import numpy as np
from core158 import DATA, MAN, ROOT, P153, SEC, csv_rows, read, table, sha
from analyse158 import paired

s154,s155,s156,s157,s158=(SEC[i] for i in range(154,159))


def emit(path, text):
    with path.open("x") as f:f.write(text.strip()+"\n")


def report(name,text):
    emit(ROOT/name,text)


def md(d,name,text):
    emit(d/(name+".md"),text)


def copy(p,q):
    if q.exists():return
    shutil.copyfile(p,q)


def tab(d,name,rows):
    table(d/(name+".csv"),rows)


def percent(x):
    return f"{100*float(x):.2f}%"


def interval(x,field="ci95"):
    return f'[{percent(x[field+"_low"])}, {percent(x[field+"_high"])}]'


def hh(r):
    return sum(x["gpu_h"] for x in r)


def cost():
    result=[]
    for p in sorted(MAN.glob("*_lease_receipt.json")):
        x=read(p)
        result.append(dict(phase=p.name.removesuffix("_lease_receipt.json"),**x))
    assert 0<hh(result)<16 and all(not r["after"] for r in result)
    table(MAN/"GPU_Cost_Ledger.csv",result)
    return result


def reading_time(stage):
    d=DATA/stage
    p=d/"evaluation/work"
    g=read(p/"geometry_receipt.json")
    p0=read(p/"p0/receipt.json")
    al=read(p/"alignn/receipt.json")
    met=read(d/"metric_receipt.json")
    return dict(n=g["input"],jobs=g["unique_jobs"],rec=g["seconds"],p0=p0["wall_s"],al=al["wall_s"],
                metrics=met["seconds"],p0_fails=p0["failed"],al_fails=al["failed"],
                est_mix=g["seconds"]+max(p0["wall_s"],al["wall_s"])+met["seconds"])


def finish():
    directions={
        s154:"STOP · 独立样本上 A5 对 A2 未达 +5%，A4 联合区间未过；自由生成未放行。",
        s155:"CONDITIONAL GO · 纯事件方向有真实解码速度收益，独立训练 Seed 与所有质量护栏尚未闭合。",
        s156:"STOP（前置门未放行） · 纯事件经续训后恢复结构产出的点估计，缺少路由能修复确定剩余损失的证据。",
        s157:"STOP · 晚期仍可干预，固定预算的全知上限也没有超过独立采样。",
        s158:"当前无正式第二创新点，只有纯事件固定粒度值得保留为条件性候选。"
    }
    a=read(s154/"new_cohort_admission.json")
    v=list(csv_rows(s154/"Validation_Results.csv"))
    comp=list(csv_rows(s155/"Paired_Generation_Comparisons.csv"))
    hist=list(csv_rows(s155/"historical_failure_rows.csv"))
    curves=list(csv_rows(s155/"Training_Curves.csv"))
    tr={arm:next(r for r in curves if r["arm"]==arm and r["additional_epochs"]=="16") for arm in ("bpe","event")}
    cg=list(csv_rows(s155/"Generation_Compute.csv"))
    genesis={r["arm"]:r for r in cg}
    ev=genesis["event_p16"]
    bp=genesis["bpe_p16"]
    d4={r["metric"]:r for r in comp if r["selection"]=="D4" and r["arm"]=="event_p16"}
    raw={r["metric"]:r for r in comp if r["selection"]=="RAW" and r["arm"]=="event_p16"}
    d_0={r["metric"]:r for r in comp if r["selection"]=="RAW" and r["arm"]=="event_p00"}
    c2=read(s155/"C2_State_Equivalence.json")
    inter=read(s157/"intervention_summary.json")
    branch=list(csv_rows(s157/"Budget_Oracle_Comparison.csv"))
    acc=list(csv_rows(s157/"Historical_Value_Calibration.csv"))
    costs=cost()
    pc,bc=(reading_time(st) for st in ("extended_codec","late_branch"))
    cmp_late=list(csv_rows(s157/"Paired_Generation_Comparisons.csv"))
    branch_raw=[]
    for name in ("S0","S2"):
        prof=list(csv_rows(DATA/"late_branch"/(name+"_profile.csv")))
        branch_raw.append(dict(arm=name,**{k:sum(float(x[k]) for x in prof) for k in prof[0] if k not in ("arm","target")}))
    tab(s157,"Generation_Compute",branch_raw)

    def dec_reduction(k):
        return 1-float(ev[k])/float(bp[k])
    def training_proxy():
        return 1-float(tr["event"]["estimated_train_flops"])/float(tr["bpe"]["estimated_train_flops"])
    def s032():
        return branch_raw[1]["wall_s"]/branch_raw[0]["wall_s"]-1
    stage_a=DATA/"extended_codec"
    aa=list(csv_rows(stage_a/"bpe_p16_timing.csv"))
    bb=list(csv_rows(stage_a/"event_p16_timing.csv"))
    assert [x["target"] for x in aa]==[x["target"] for x in bb]
    timing_comps=[paired([x[k] for x in aa],[x[k] for x in bb],k,True,tests=2)
                  for k in ("total_s","main_after_prefill")]
    tab(s155,"Paired_Speed_Comparisons",timing_comps)
    tablestr="\n".join(f'| {r["baseline"]} | {percent(r["relative_reduction"])} | {interval(r)} | {interval(r,"family_ci")} | {r["passed"]} |' for r in v)
    rep=f'''# N05 · 固定 96 标签的独立复验

**STOP。** 已直接核查同一官方 MP-20 发布 val/test 的原始 CIF 与原数值。本次重新认证了 {a["accepted"]} 个组成，{a["acquire_pairs"]} 个可获取差分对来自 {a["acquire_groups"]} 个组成。独立评价有 {a["independent_groups"]} 个组成、{a["independent_pairs"]} 个差分对。使用三个配对采样 Seed，覆盖全部 A0–A7。锚点标签另记，逐原始 DFT 任务参数不可查。

| A5 对照 | 归一化误差相对下降 | 配对 95% CI | 三比较联合区间 | 过门 |
| --- | ---: | --- | --- | --- |
{tablestr}

历史 +8.60% [5.01%,12.64%] 在预定强对照上没有独立复现。A6 的组内可辨识性项消融有小增量。普通不确定性或混合采样仍不足以被算法判为落后。A7 是提前知道未获取标签的一次 Oracle 获取策略。它未求数学最优，也不作为上线对照。'''
    report("P158_N05_Independent_Replication.md",rep)
    report("P158_N05_Free_Generation_Transfer.md",'''# N05 自由生成迁移

预测阶段门槛未过。实际 MatterGPT 自由生成训练、固定组成条件响应和 CIF 收益均未执行。标签效率不能外推到自由生成。候选初始化 checkpoint 的预训练样本历史曝光也未形成可用于新标签声明的审计证明。''')
    md(s154,"Algorithm_Design","""# 获取函数

A5 用已获取标签拟合 Ridge，候选杠杆为 xᵀ(XᵀX+10I)⁻¹x，残差幅度由模型预测，覆盖项为有界最近距离。分数为 [√杠杆×(.2+预测幅度)+.2×覆盖]/(1+组成已获次数)。A6 删除预测幅度，保留其他项，A4 使用平均尺度归一化的杠杆与覆盖。所有方法共享同一 64 初始带。""")
    md(s154,"Ablation_Results",rep)
    md(s154,"Unit_Test_Results",f"""# 数据与标签合同测试

发布三份 SHA 对照、源行 CIF 与 material ID 对照、全 A 组成排除和全 P116 B 排除通过。128 个候选差分对及 32 个评价组成的最低准入通过，实测 {a["acquire_pairs"]}/{a["independent_groups"]}。原生图检查拒绝、E3 重复和其他错误保留在 Admission_Failures.csv。第一次 A 内直接断言的失败日志保留。按照获取策略的实际代码，A0–A6 只读取已获取 y，A7 显式 Oracle。""")
    md(s154,"Compute_Cost","# 成本\n\nCPU 复验，GPU·h = 0。环境导入、图认证、线性回归及 bootstrap 用时见 logs/n05_replication.resources.txt。")
    tab(s154,"Training_Curves",[dict(stage="Ridge",status="固定 96 标签终点、跟踪 32 次采集；无 Transformer 训练",trace="Acquisition_Trace.csv")])
    tab(s154,"Free_Generation_Results",[dict(status="NOT_RUN_PREDICTION_GATE_FAILED",generated=0)])

    stop3=f'''# P157 · 晚期前缀真实干预

**STOP。** {inter["multiple_e3"]}/64 个前缀的四次续写能生成至少两个 E3 结构，{inter["mixed_quality"]}/64 同时有合格和不合格续写，{inter["multiple_e2_upper"]}/64 出现至少两个周期图类（本轮的比较没有 UNKNOWN）。同前缀仍具备干预空间。

| 固定预算分析 | 独立采样，每目标 | 同前缀分支，每目标 | 相对差 | 95% CI |
| --- | ---: | ---: | ---: | --- |
'''+"\n".join(f'| {r["metric"]} | {float(r["base"]):.3f} | {float(r["candidate"]):.3f} | {percent(r["delta"])} | {interval(r)} |' for r in branch)+f'''

已评价候选为 256/臂，八个槽 per target，R3。相同近似原词预算的 Oracle 对事后已选的子集收费，真实试探八个槽另计，不能当作可部署吞吐。固定 8 槽 Oracle 的总体理论上限为 96 个，S0 已达 90/96，至多还有 6.67% 相对空间，低于预注册 +10%。S2 对照模型推理墙钟 {branch_raw[0]["wall_s"]:.2f}→{branch_raw[1]["wall_s"]:.2f} 秒（{percent(s032())}），但合格唯一绝对数从 87 变为 82，且联合质量非劣未闭合。可干预性不能补偿这项缺口。

D4 的合理率为 98.96%→100%，双代理联合命中 90.63%→91.67%，有效唯一率 98.96%→96.88%，同组成结构距离 0.14648→0.14297。后两项对应的不确定度见配对总表。冻结强基线 S0 和固定分支 S2、Oracle S7 已测试；温度/Top-p S1、普通置信 S3、价值 S4、延迟价值 S5、可编辑性 S6 按门停止。'''
    report("P158_Late_Prefix_Intervention_Analysis.md",stop3)
    md(s157,"Historical_Audit","""# 历史状态

历史 24/48/72 的测试集聚合 AUC 对分别为 0.548/0.627、0.539/0.715、0.523/0.679。按组成内部平均，48/72 的前缀 AUC 为 0.677/0.684，基础组成常量为 0.5。AP、Brier、十分箱 ECE 一并复算。历史未保存完整在线置信度序列，因此不能确认超越普通模型置信度。新 P157 目标仍用历史 P116，真实分支的预测带全部新建。""")
    md(s157,"Unit_Test_Results","""# 缓存与状态验收

真实 FP32 权重上三个目标，合计 1800 个后缀位置对比独立重新填充与共享 cache。最大 logit 绝对差 4.30×10⁻⁶，合法集合、终止和最终原词逐项一致。每目标 6 个实际 K/V 副本。每分支的词串、边键和覆盖 set 为独立拷贝，位置内随机带身份核对。S0 256 与 S2 256 无遗漏。""")
    md(s157,"Ablation_Results",stop3)
    md(s157,"Compute_Cost",f"# 成本\n\nGPU 持卡 {hh([x for x in costs if x['phase']=='branch']):.5f} GPU·h。两臂模型阶段批调用、缓存字节和墙钟见 Generation_Compute.csv。两臂混合实际 CIF CPU 重建 {bc['rec']:.2f}s，P0 {bc['p0']:.2f}s，ALIGNN {bc['al']:.2f}s，同阶段并行，后续指标 {bc['metrics']:.2f}s。没有按臂隔离重建，故不声称端到端实测增速。")
    tab(s157,"Training_Curves",[dict(status="NOT_RUN",note="只读 checkpoint，新策略被 Oracle 门阻止")])
    copy(MAN/"branch_plan.json",s157/"Branch_Plan_Frozen.json")
    tab(s157,"Data_Manifest",
        [dict(target=t["target_id"],composition=t["composition"],checkpoint="P93 MLE seed9301",**{k:p[k] for k in ("source","n","missing","prefix_sha256")})
         for t in read(MAN/"branch_plan.json")["targets"] for p in t["prefixes"]])
    copy(s157/"Paired_Generation_Comparisons.csv",s157/"Free_Generation_Results.csv")
    copy(s157/"Budget_Oracle_Comparison.csv",s157/"Strong_Baseline_Comparison.csv")
    copy(s157/"Historical_Value_Calibration.csv",s157/"Validation_Results.csv")
    copy(s157/"Budget_Oracle_By_Target.csv",ROOT/"P158_Branching_Search_Results.csv")

    qual_table="\n".join(f'| {k} | {percent(r["base"]) if k!="geometry" else float(r["base"]):} | {percent(r["candidate"]) if k!="geometry" else float(r["candidate"]):} | {interval(r)} | {interval(r,"family_ci")} | {r["guard_pass"]} |'
                        for k,r in d4.items())
    audit=f'''# N07 · 真实失败、续训与端点

旧 P153 的成败差异在本轮新发展面板复现。+0 epoch 时 RAW 合理 CIF：BPE 238/256，事件 177/256，差 −23.83pp，95% CI {interval(d_0["valid"])}（百分点）。事件 EOS 缺失 27 条，对比 BPE 3 条。+16 epoch 后变为 233/256 对 232/256，差 −0.39pp，95% CI {interval(raw["valid"])}（百分点）；缺 EOS 0 对 1。RAW 合理性非劣尚未闭合。D4 的合理结构两臂各 96/96，五项 D4 二元指标通过本面板联合区间护栏，距离下界 {percent(d4["geometry"]["family_ci_low"])}，刚未过 −5% 护栏。全为冻结评价器代理信号。

| D4 指标 | BPE +16 | 事件 +16 | 差 95% CI | 联合区间 | 过护栏 |
| --- | ---: | ---: | --- | --- | --- |
{qual_table}

除 geometry 为相对差，其他区间以百分点解读。固定 32 个组成推断，仅有一个网络初始化 Seed。

**机制。** 相同结构曝光、相同训练规则、无换评估器时，事件 NLL/序列 194.77 降至 116.55，BPE 147.90→128.85。事件参考完整边准确率 28.43%→46.13%。续训使初始差距大幅收缩，支持原训练不充分，不能证明是唯一原因。按前缀可见合法端点宽度分组，≤6 结构的 gold 第二端点正确率 94.38%，>6 结构 39.36%。但把 argmax 上游字段换成真实字段后，整体第二端点改善仅 +0.065pp（组成均权），区间跨零。难组参考推断更难，未证明混合粒度可改善同一个自由生成终点。

在 {c2["codec_pilot_rows"]+c2["extended_codec_rows"]} 个历史与新序列、{c2["codec_pilot_positions"]+c2["extended_codec_positions"]:,} 个 token 上用冻结原始允许集合独立复算，无非法扩展。历史 Python 浅复制会共享辅助的词列表和边键容器，实际允许集合只读独立标量/位集合。本轮未改冻结代码。该行为不能支持对任何外部事务式解析器的全面等价结论。'''
    report("P158_N07_Failure_Mechanism_Analysis.md",audit)
    md(s155,"Ablation_Results",audit)
    md(s155,"Unit_Test_Results",f'''# C2 合法展开

原生和位索引掩码对比 {c2["codec_pilot_positions"]+c2["extended_codec_positions"]:,} 个观测位置，接受集合、节点数、覆盖、阶段、边键一致。不同子词的非法转移会中止，先前运行日志保留。该检查是冻结实现的有限实测，不是生成空间的形式化安全证明。''')
    md(s155,"Experiment_Protocol",'''# P155 续训合同

复用已核验 P153 BPE 和纯事件最佳 epoch 8 权重。相同新 AdamW，16 个追加 epoch，固定带 Seed 1580155。保存 +0/4/8/12/16 Checkpoint 身份，+0/+8/+16 各自用 32 个与过去 N07 不重合的组成生成 8 条。两种模型共 1536 请求，保持原始 P0 / ALIGNN / P96 与 C2、D4。两臂都用相同 512 条验证结构。缺失端点进入分母。''')
    tab(s155,"Data_Manifest",read(MAN/"extend_data_identity.json")["panel"])
    copy(s155/"Training_Curves.csv",s155/"Validation_Results.csv")
    copy(s155/"Paired_Generation_Comparisons.csv",s155/"Strong_Baseline_Comparison.csv")
    copy(DATA/"extended_codec/all_arm_summary.csv",s155/"Free_Generation_Results.csv")
    copy(s155/"Training_Curves.csv",ROOT/"P158_Hybrid_Granularity_Training_Efficiency.csv")
    gen=list(csv_rows(DATA/"extended_codec/all_arm_summary.csv"))
    tab(ROOT,"P158_Hybrid_Granularity_Generation_Results",[dict(method_scope="P155 pure codec controls only; P156 not trained",**x) for x in gen])
    md(s155,"Compute_Cost",f'''# 周期事件成本

+16 的 312,128 条结构曝光、44,985,648 原词、4,880 更新两臂相等。名义训练计算代理（BPE 438.22 T、事件 264.33 T）下降 {percent(training_proxy())}。实际训练循环为 {float(tr["bpe"]["train_wall_s"]):.2f}s 对 {float(tr["event"]["train_wall_s"]):.2f}s，事件耗时增加 {percent(float(tr["event"]["train_wall_s"])/float(tr["bpe"]["train_wall_s"])-1)}，说明计算代理不能替代 GPU 实耗。按相近实际训练时间比较事件 +14（44.60s、NLL 116.39）与 BPE +16（44.16s、NLL 128.85），仅验证集 NLL，+14 无独立自由生成实测。

256 条续训终点：BPE→事件实际 suffix 批级主干调用 3601→1936（−{percent(dec_reduction("main_after_prefill"))}），含预填充 4028→2529（−{percent(1-(1936+593)/(3601+427))}）。活动请求的后缀单位之和 23974→12044，和物理调用不同。串行解码阶段 16.36s→5.32s（−{percent(dec_reduction("total_s"))}，配对普通 95% CI {interval(timing_comps[0])}，区间按事件减 BPE 定义）。GPU 模型阶段计入 C2、采样、字段处理和同步，用时不能作为纯 CUDA 核时间。

P96 生成后重建 1536 请求（1485 个作业）混合共 {pc["rec"]:.2f}s；代理 P0 {pc["p0"]:.2f}s，ALIGNN {pc["al"]:.2f}s 彼此并行，后接指标 {pc["metrics"]:.2f}s。仅用混合 CPU 平均摊销时，+16 两臂的串行用时估计分别 {float(bp["total_s"])+pc["est_mix"]/6:.2f}s 和 {float(ev["total_s"])+pc["est_mix"]/6:.2f}s，属于估算，非独立端到端测量。新路由没有训练，FLOPs、显存和速度均无实测数据。''')

    hybrid='''# P156 · 混合粒度架构门

**未训练。** P155 的真实结构缺口随续训消退。保留了按端点合法支持宽度定义的可见分层机制，以及外加“细粒度回退”的假设；现有诊断不能证明它有自由生成净增量。距离护栏的不确定性不足以证明存在待回退修复的缺陷。

若将来获得这一证据，可在边起点分选择单原词或完整 (u,v,n)，合法展开函数仍对每个原词调用 C2。Transformer 仅纳入已经提交的表示，族内条件头顺序处理 3 字段。用固定粒度、随机、普通 confidence、状态路由控制粒度频率，用配对真实延续找证据，再隔离训练和墙钟进行验证。此处是未执行设计，纯事件的解码幅度不得归到该架构。'''
    report("P158_Hybrid_Granularity_Architecture.md",hybrid)
    report("P158_Router_Ablation_Results.md","""# P156 路由消融

固定、随机粒度、置信度或学习路由均未训练与评估。现有唯一对比是 P155 的 BPE 与纯事件。P155 的 Gold/预测上游字段对照只说明同一事件模型的误差形态。""")
    for key,body in {
        "Historical_Audit":hybrid,"Algorithm_Design":hybrid,"Unit_Test_Results":"# P156\n\n门控未放行。P155 的冻结展开检查不能代替 P156 主干 KV 交接测试。",
        "Ablation_Results":"# P156\n\n路由消融未运行。", "Compute_Cost":"# P156\n\nGPU·h = 0。"
    }.items():md(s156,key,body)
    for key in ("Data_Manifest","Training_Curves","Validation_Results","Free_Generation_Results","Strong_Baseline_Comparison"):
        tab(s156,key,[dict(status="NOT_RUN_P155_NO_DEMONSTRATED_ROUTABLE_RESIDUAL",observations=0)])
    for d,msg in directions.items():md(d,"GO_STOP_Decision","# 裁决\n\n"+msg)

    report("P158_Quality_Diversity_Comparison.md",f'''# 质量与多样性

## P155 纯事件（仅此处为相同权重架构的独立训练臂）
{qual_table}

P155 独立指标按组成、RAW/D2/D4 分开展示，全部失效样本进入原请求分母。五项 D4 质量门的稳健性只限该面板。RAW 合理 CIF 的点估计差 −0.39pp，95% CI {interval(raw["valid"])}。未开展独立势、外部重建器或 DFT 验证。

## P157 固定阶段分支
合格且唯一结构（P0 资格、两项代理命中、E3 去重）D4 由 2.719 降到 2.562/目标。结构距离 −2.40%，95% CI [−21.26%, +16.37%]，不足以确认非劣。详细 CI 见 P157 配对总表。形成能和带隙使用同一冻结代理作并行测量，P116 目标形成能输入、带隙仅评价。''')
    report("P158_Compute_Cost_Summary.md",f'''# 计算成本与设备资源

| 作业 | 主机/物理卡 | 墙钟 | 持卡 GPU·h | 状态 |
| --- | --- | ---: | ---: | --- |
'''+ "\n".join(f'| {r["phase"]} | {r["host"]} / {r["index"]} | {r["wall_s"]:.3f}s | {r["gpu_h"]:.6f} | {"PASS" if r["exit"]==0 else "STARTUP_STOP"} |' for r in costs)+f'''

总 {hh(costs):.6f} / 16 GPU·h。同一实际空闲 H20 UUID 为 {costs[0]["uuid"]}，各次开头三次都没有既有进程，结束 CUDA 进程表为空。第一次入口在 CPU 派生记录尚未存在时做了 GPU 设备身份检查，随后断言退出，没有模型训练、生成。保留初次错误和资源耗用。修正缺字段读取并核验原始门后，另记一次有效执行。

| CPU 混合阶段 | 全请求 | P96 重建 | P0 | ALIGNN | 指纹/配对选择指标 |
| --- | ---: | ---: | ---: | ---: | ---: |
| P155 | {pc["n"]} | {pc["rec"]:.2f}s | {pc["p0"]:.2f}s | {pc["al"]:.2f}s | {pc["metrics"]:.2f}s |
| P157 | {bc["n"]} | {bc["rec"]:.2f}s | {bc["p0"]:.2f}s | {bc["al"]:.2f}s | {bc["metrics"]:.2f}s |

P0 与 ALIGNN 并行，不能直接把两列相加成端到端墙钟。P96 已是比 GPU 推理更长的关键阶段。将共享 CPU 成本逐臂摊销只能给出估算。缓存镜像、参数、实际执行、CPU 预测和指标均可按 SHA 复查。''')
    decision="""# P158 综合裁决

**本轮没有路线通过两个研究门，没有路线获得正式三 Seed 确认资格。**

| 优先级 | 方向 | 裁决 | 根据 |
| --- | --- | --- | --- |
| 1 | N07 固定周期事件 | CONDITIONAL GO | 同曝光纯事件恢复合理率和联合代理命中率的点估计，实际解码约快 3.07 倍。端到端未分臂测定，RAW 合理率和 D4 距离的联合区间未闭合，新路由没有独立贡献证据。 |
| 2 | N05 可辨识性选样 | STOP | 113 个新组成同发布复验，相对 A2 的 95% CI 上端仍低于 5% 门槛。A6 消融的小增量保留。 |
| 3 | N03-L 晚期分支 | STOP | 可干预，但同 8 槽及相同近似原词行预算的 Oracle 均低于独立采样。 |
| — | N07-H 动态混合粒度 | 前置门未放行 | 暂无经证实且可由粒度路由解决的剩余缺口。 |

C2 继续冻结。D4 继续以原有结论记录。本轮新增最强计算机方向是固定周期事件表示与真实推理计算节约的可重复性，当前证据限于单初始化 Pilot 与冻结代理。未纳入第二创新点定稿。"""
    report("P158_GO_STOP_Decision.md",decision)
    report("P158_Final_Innovation_Ranking.md",decision+"""

按照用户规定，25% 独立机制、25% 实际收益、20% 可靠性、15% 计算机原创性、5% 可行性、10% 与 C2 衔接的评分只用于过门候选。本轮没有可评分候选。表中的顺序给出已有证据下的后续价值。""")
    report("P158_Optional_Formal_Confirmation_Protocol.md","""# 后续确认的可选协议

目前未放行，也未开放旧 160 个 Final。若用户下一阶段只选一条，先在全新目标上按原 C2/P0/ALIGNN/D4 比较固定粒度 BPE 与纯事件，同时纳入原生词第三臂作系统参照。训练面板和固定组必须隔离，三臂固定架构与采样条件，按等曝光和近似等实训时间分别预锁。继续冻结原始窗口。先用一个 Seed 和 64–128 组独立目标估计配对方差和各目标完成时长，再根据 RAW 合理率 −2pp 和 D4 距离 −5%的非劣效功效决定正式规模。记录单臂独立端到端 CPU+GPU、独立结构数及合格唯一结构/小时。三 Seed 只在新批准和此前门通过后开展。无需增加动态路由来收集这条证据。

N05 和分支搜索当前停止，只有真正新、独立可信的量测可以生成下一阶段异议合同。所有早停规则按预写门。""")
    report("P158_Claim_Evidence_Matrix.md","""# 证据与允许表述

| 拟声称内容 | 等级 | 本轮允许表述 |
| --- | --- | --- |
| 原 P153 8.60% 可重复 | 独立反驳当前门 | 96 标签主效应 1.60%，未独立确认大幅收益 |
| N05 的幅度项有一点信息 | 直接核查的回归任务 | A6 降阶后损失增加；尚未超越 A2 与 A4 |
| 周期事件的旧模型训练不足 | 由训练与终点推断 | 同曝光续训后 NLL 和 CIF 差距同步改善，普通少训练是可验证原因之一 |
| 完整边强制过程导致全部历史质量下降 | 未核查 | 只能归档 EOS 窗口、重建与几何出口错误，不能归因上游特定字段 |
| 纯事件加速 | 直接核查单 Seed 模型时间 | +16 实测模型阶段约 −67.45%，主干调用 −46.24%（后缀）；全链路未实测 |
| 动态粒度新架构 | 未执行 | 暂无混合路由或假设增益数据 |
| 晚期价值/可编辑性足以提高产出 | 直接审计的前置失败 | 同前缀可产生不同晶体，固定预算 Oracle 没有收益 |
| 实际真实属性更准或普适 | 无法核查 | 单模型/有限组成，ALIGNN、P0 均代理；未跑 DFT |
| 硕士论文第二创新点 | 不足 | 固定周期事件可作为测试方向，尚未定稿 |
""")
    report("P158_All_3_Directions_Results.md",f'''# P154–P158 总览

{decision}

数据来自实际重新认证的 113 个组成留出（N05），新增 1536 个周期事件或 BPE 自由生成请求（P155），及 512 个晚期分支/独立真实生成请求（P157）。总 GPU 使用 {hh(costs):.6f} GPU·h。三 Seed 正式确认不运行。

[历史与权重封存核验](logs/P153_hash_check.txt) · [前置协议](manifests/prereg.md) · [判定](P158_GO_STOP_Decision.md) · [质量](P158_Quality_Diversity_Comparison.md) · [耗时](P158_Compute_Cost_Summary.md)。''')
    summarizers={
        "Historical_Audit":"P158_All_3_Directions_Results.md","Algorithm_Design":"P158_Final_Innovation_Ranking.md",
        "Experiment_Protocol":"P158_Optional_Formal_Confirmation_Protocol.md","Unit_Test_Results":"P158_Claim_Evidence_Matrix.md",
        "Ablation_Results":"P158_Router_Ablation_Results.md","Compute_Cost":"P158_Compute_Cost_Summary.md"
    }
    for k,p in summarizers.items():
        md(s158,k,f"# P158\n\n见 [完整报告](../{p})。")
    for key,rows in {
        "Data_Manifest":[dict(stage=154,manifest="../P154_N05_independent_active_learning/Independent_Exact_Manifest.csv"),dict(stage=155,manifest="../manifests/extend_data_identity.json"),dict(stage=157,manifest="../manifests/branch_plan.json")],
        "Training_Curves":curves,
        "Validation_Results":v,
        "Free_Generation_Results":gen,
        "Strong_Baseline_Comparison":branch
    }.items():tab(s158,key,rows)


if __name__=="__main__":
    finish()
