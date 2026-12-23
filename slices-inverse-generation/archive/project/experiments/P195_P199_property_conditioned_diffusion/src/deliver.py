"""Generate the evidence tables and conservative final decision from completed receipts."""
import csv
import json
import re
from collections import defaultdict,Counter
from pathlib import Path
from datetime import datetime
from analyze import D,R,REPORT,read,rows,interval
from data189 import dump,sha,write_csv


def m(v, digits=3):
    return "未核查" if v is None or v=="" else f"{float(v):.{digits}f}"


def pp(v):
    return "未核查" if v is None or v=="" else f"{100*float(v):.2f}%"


def ci_s(a,lo,hi,percent=False):
    f=pp if percent else m
    return f"{f(a)} [{f(lo)}, {f(hi)}]"


def markdown(path,msg):
    (REPORT/path).write_text(msg.rstrip()+"\n")


def costs():
    host=[]
    phase={195:0.,196:0.,197:0.,198:0.,199:0.}
    for f in sorted((R/"logs").glob("*.host.log")):
        s=f.read_text()
        hits=re.findall(r"^hold_(?:start|end)=([\d.]+)$",s,re.M)
        assert len(hits)==2,f
        u=re.findall(r"^(GPU-[\w-]+), (\d+) MiB, (\d+) %$",s,re.M)[-1]
        local=int(re.match(r"P(\d+)_",f.name)[1])
        seconds=float(hits[1])-float(hits[0])
        phase[local]+=seconds
        host.append(dict(phase=local,log=str(f.relative_to(R)),hostname=s.splitlines()[0],GPU_UUID=u[0],
            gpu_index={ "GPU-REDACTED":1,
                        "GPU-REDACTED":5}[u[0]],
            seconds=seconds,start=datetime.fromtimestamp(float(hits[0])).astimezone().isoformat(),
            end=datetime.fromtimestamp(float(hits[1])).astimezone().isoformat(),
            GPU_h=seconds/3600,release_mem_MiB=int(u[1]),
            status="PRECHECK_FAILED" if f.name=="P196_D1.host.log" else "COMPLETED"))
    total=sum(phase.values())/3600
    caps={195:.5,196:3.5,197:2.,198:4.,199:2.}
    assert total<=12 and all(phase[k]/3600<=caps[k] for k in phase)
    write_csv(REPORT/"P199_GPU_Lease_Ledger.csv",host)
    table="\n".join(f"| P{k} | {phase[k]:.2f} | {phase[k]/3600:.5f} | {caps[k]:.1f} |" for k in phase)
    conv=[]
    for t in ("p196_val","p197_ar","p197_diff","p197_d0eq","p198_time_all","p199_response"):
        d=D/t/"evaluation/work"
        gg=read(d/"geometry_receipt.json")
        prims=[read(d/n/"receipt.json")["wall_s"] for n in ("p0","alignn") if (d/n/"receipt.json").is_file()]
        conv.append(f"| {t} | {gg['requests']} | {gg['job_count']} | {gg['seconds']:.1f} | {gg['warm_s']:.1f} | {' / '.join(f'{v:.1f}' for v in prims)} |")
    fields="\n".join(conv)
    markdown("P199_Compute_Cost_Summary.md",f"""# P199 计算账本

【已直接核查】本轮 GPU 持卡合计 **{total:.5f} GPU·h**。使用 compute-1 的物理 GPU1、GPU5，逐次预检空闲、记录 UUID、启动及退出。所有 GPU 作业退出后读数均为 4 MiB。日志保留 D1 首次等价预检失败；修正两侧 eval 模式一致后通过原零容差，首次失败耗时纳入台账。没有预占共享设备。

| 阶段 | 持卡秒数 | GPU·h | 上限 GPU·h |
|---|---:|---:|---:|
{table}

| CPU 评价 | 全部请求 | 实际不同重建作业 | 重建墙钟秒 | 其中 worker 冷启动秒 | P0 / ALIGNN 墙钟秒，按实跑 |
|---|---:|---:|---:|---:|---:|
{fields}

【已直接核查】每个重建最多 90 秒，失败继续留在分母。推理每个扩散池 16 次物理图前向，D2 用合并批 16 计算两分支，D3 另有条件 GRU 的实际前向。自回归按实际 Token 步记前向。CUDA 同步点和图读出包含在阶段运行时间。

【由数据推断】P197 的单臂分钟产出使用实测单臂生成及顺序重建墙钟，按已记录的单次代理运行时间分摊并行代理阶段和几何统计时间。热 worker 冷启动单独记录，代理阶段的整段总耗时单独可见。固定 K=8、R=3 对照使用同样候选数量，实际端到端估计随着失败路径、生成快慢与重建作业数变化。等时段持续生成未运行。合并的计时不能宣称固定 GPU·h 或固定 CPU+GPU 时间下的正式优效。

[逐次持卡](P199_GPU_Lease_Ledger.csv) · [输入工时与组别成本](../data/P197_MatterGPT_Fair_Comparison_compute.json)
""")
    return total


def fair():
    items=list(csv.DictReader((REPORT/"P197_MatterGPT_Fair_Comparison.csv").open()))
    table=[]
    for q in items:
        if q["selection"]!="RAW":
            continue
        vals=[pp(q[k]) for k in ("valid","unique_ratio","eform_hit","gap_hit","joint","qualified_unique")]
        table.append("| "+" | ".join([q["task"],q["arm"],*vals,m(q["qual_unique_per_min_est"],2)])+" |")
    table="\n".join(table)
    pair=list(csv.DictReader((REPORT/"P197_MatterGPT_Fair_Comparison_paired.csv").open()))
    subset={(q["task"],q["test"],q["control"],q["selection"],q["metric"]):q for q in pair}
    contrast=["| "+" | ".join([a,b,c,d,ci_s(q["delta"],q["lo"],q["hi"],True),q["pairs"]])+" |"
        for (a,b,c,d,e),q in subset.items() if e=="qualified_unique" and
        (b,c) in (("D1","D0eq"),("D1","AR_C2"),("D2","AR_C2"),("D3","AR_C2"))]
    comparison="\n".join(contrast)
    markdown("P197_Comparison_Readout.md",f"""# P197 同条件 MatterGPT 生成对照

【已直接核查】16 个未用于 checkpoint 选择的公开验证目标，每臂每任务 128 条请求。两路都从同一认证图/标签划分训练。A 同时提供相同的有序原子列表与大小给两路。B 的 AR 从 BOS 开始，D3 从双属性生成原子列表和大小，两路均未输入目标真实组成、大小或晶系。AR 用官方 v4.0.2 双支路、183 Token 词表与 415 Token 上下文。它是按本任务同条件训练的 318,720 参数对照，不应引用为作者发布模型成绩。两类模型架构、初始化历史和实际成本均单独披露。扩散为历史 C1 暖启动，AR 为随机初始化。

| 任务 | 生成器 | 合理 CIF | 合理唯一 | 能量命中 | 带隙命中 | 联合命中 | 合格唯一 | 合格唯一/min 估计 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
{table}

全部上表比例以每臂全部 RAW 请求为分母。以重建成功为条件的命中率、MAE、几何多样性、D2/D4 的释放数及 95% 区间见 CSV。合理唯一按目标内冻结 StructureMatcher 组计数。合格唯一要求同一合理结构同时达到 ALIGNN 形成能 ≤0.35 eV/atom 绝对误差及带隙 ≤0.50 eV 绝对误差。D2/D4 选择使用 P0，不使用 ALIGNN 作选择分数。缺失预测或重建失败均保留为该请求的未成功。

| 任务 | 测试 | 对照 | 选择 | 合格唯一绝对率差及95%CI | 目标配对 |
|---|---|---|---|---:|---:|
{comparison}

【由数据推断】已知组成可带来较高的 RAW 或联合代理命中。真正测属性可控性需固定组成后改变一个属性，由 P199 给出响应。若同组成有效配对不足，几何距离只对可计算的组报告，并保留实际配对数。本次终点区间只覆盖目标/采样方差，训练 Seed 只有 19501。D0eq 是事先单列的相同更新数补证，不接管已锁定检查点 D0 的主比较。
""")
    return subset


def independent():
    data=D/"p199_response"
    s=list(csv.DictReader((data/"target_slopes.csv").open()))
    # All strata were locked from training neighborhoods before prediction.
    effect={}
    out=[]
    for a in ("E","B"):
        for support in ("all","interpolation","extrapolation","low_support"):
            subset=[r for r in s if r["axis"]==a and (support=="all" or r["support"]==support)]
            for name in ("own","cross"):
                result=interval([float(r[name]) for r in subset if r[name]])
                effect[(a,support,name)]=result
                out.append(dict(axis=a,support=support,quantity=name,mean=result[0],lo=result[1],hi=result[2],
                                targets=result[3],compatible_draw_pairs=sum(int(r["pair_count"]) for r in subset)))
    write_csv(REPORT/"P199_Response_Slopes.csv",out)
    metrics=read(D/"P199_Independent_Generation_Results_pool_stats.json")
    strat=defaultdict(list)
    for r in metrics:
        for k in ("all",r["support"]):
            strat[r["axis"],k,r["selection"]].append(r)
    p=[]
    for (axis,support,mode),rs in sorted(strat.items()):
        q=dict(axis=axis,support=support,selection=mode,requests=sum(v["n_out"] for v in rs),targets=len(rs))
        for f in ("valid","unique_ratio","eform_hit","gap_hit","joint","qualified_unique",
                  "within_composition_diversity","eform_mae","gap_mae"):
            v=interval([r[f] for r in rs if r[f] is not None])
            q.update({f:v[0],f+"_lo":v[1],f+"_hi":v[2],f+"_targets":v[3]})
        p.append(q)
    write_csv(REPORT/"P199_Independent_Generation_Results_All_Interventions.csv",p)
    tbl="\n".join(f"| {a} | {k} | {name} | {ci_s(*v[:3])} | {v[3]} |" for (a,k,name),v in effect.items())
    markdown("P199_Property_Response_Analysis.md",f"""# P199 独立组成和双属性响应

【已直接核查】冻结 D1@12000 在单独的公开 Calibration 中使用前 16 个锁定的新组成。每组成 8 条同随机带的原目标、形成能单轴、带隙单轴及联合目标，共 512 条。不与验证结果池混合。核对 P184、P189、P190 既有组成名单交集为 0。旧 P146 Final 继续封存。目标支持分类来自训练邻域，前 16 个组成带隙插值扰动仅 3 个。

斜率为代理输出变化除以预先锁定的属性目标变化。own 为同属性响应，cross 为另一属性的串扰。只在同请求编号的两端均成功预测时计算，所有结构、命中和合格唯一产出指标仍使用全请求分母。区间按组成配对 Bootstrap 20,000 次，Seed 195199。

| 干预属性 | 训练支持 | 量 | 斜率及95%CI | 组成数 |
|---|---|---|---:|---:|
{tbl}

【由数据推断】固定组成后的代理响应远小于一致跟随目标所需的单位斜率。方向与不确定性须联合解读，尤其是带隙支持子集太小。原目标和干预目标有联合命中也只能证明落入代理容差。冻结 P146 的重复组校验报告给出同组成参考对的带隙差值预测误差，当前响应量无法排除代理偏差。所有新方法的独立收益复验为 NOT_RUN，这一队列评的是已验证的普通基线，不将其改称候选算法检验。

[全目标 RAW/D2/D4](P199_Independent_Generation_Results_All_Interventions.csv) · [逐组斜率](../data/p199_response/target_slopes.csv) · [新旧组成交集审计](../data/independent_historical_overlap.json)
""")
    return effect


def p196():
    lock=read(D/"generation_checkpoint_lock.json")
    data=read(D/"data_receipt.json")
    curves=[]
    for name in ("D0","D1","composition"):
        hist=rows(D/"training"/name/"learning.jsonl")
        r0=next(r for r in hist if r["stage"]=="overfit32" and r["step"]==240)
        r1=hist[-1]
        curves.append(f"| {name} | {r0['baseline']['loss']:.5f} → {r0['eval']['loss']:.5f} | {r1['baseline']['loss']:.5f} → {r1['eval']['loss']:.5f} | {r1['step']:,} |")
    curves="\n".join(curves)
    values=lock["selections"]
    val="\n".join(f"| {x['step']} | {ci_s(*x['E'][:3])} | {ci_s(*x['B'][:3])} | {m(x['score'])} |" for x in lock["measured"])
    markdown("P196_Conditional_Diffusion_Baseline.md",f"""# P196 普通双属性条件扩散

【已直接核查】24,324 条周期图与同一 CDVAE MP-20/P81 发布快照逐条匹配，键为 ID、CIF SHA、序列 SHA、规约组成、划分。Train / Validation / Calibration 分别 19,508 / 2,368 / 2,448，按约化组成分组互斥。标签是快照发布的形成能与带隙，未获得逐条 DFT task、泛函和修正身份。标准化只使用 Train。形成能均值/标准差 {data['mean'][0]:.5f}/{data['scale'][0]:.5f} eV/atom，带隙 {data['mean'][1]:.5f}/{data['scale'][1]:.5f} eV。

D0 与 D1 共享历史 C1 初值、348,343 个参数和原二元图通道。展开固定 20 节点三角上端点对，27 类期移增益各为一个二元变量。以 \(t\) 的概率独立掩盖变量，模型在掩码处优化 BCE。已揭示通道在该反向过程中保持。D1 条件为 \([y\odot m,m]\) 的普通 MLP，15% 完全丢弃双属性，并在剩余样本中 10% 丢弃一个。D2 同一 D1 权重用 \(\ell_u+2(\ell_c-\ell_u)\) 的二元 logits 反向抽样。无条件分支指保留组成而丢弃属性。D3 在独立 GRU 上从两个属性采样真实未知的有序元素列表、EOS 和隐含原子数，再运行 D1，无输入平均公式或真值组成。

| 模型 | 32 结构过拟合损失 | 持出损失首末 | 正式更新 |
|---|---:|---:|---:|
{curves}

| 候选更新数 | 能量验证斜率及95%CI | 带隙验证斜率及95%CI | 等权选择分 |
|---:|---:|---:|---:|
{val}

在 16 个验证组成的全基线自由采样上，D0 三检查点合理图读出为 126/128、127/128、126/128，D1 为 125/128、126/128、126/128。随后用六个验证组成的 P96 和同一 ALIGNN 属性响应完成选择。最终 D0 取 {values['D0']}，D1/D2/D3 图模型取 {values['D1']}，D3 组成模型取 6000。D0 另外保留 12000 检查点用于有同等训练更新数的对照。一个训练 Seed 和少量验证响应构成 Pilot。选择分是验证读数，泛化由新目标结果单独判断。

【已直接核查】本轮 CPU 冒烟核对补齐原子后的掩码、条件梯度、同随机带重放、训练组成 EOS 与有限输出。D1 首次 GPU 等价比对把新模型留在 train mode、父模型置 eval，触发逐位预检 STOP；两侧同为 eval 后通过原零容差，然后进入真实训练。测试和优化参数口径保留。

[数据验收](../data/data_receipt.json) · [锁定选择](../data/generation_checkpoint_lock.json) · [D1 训练曲线](../data/training/D1/learning.jsonl) · [模型实现](../src/conditional.py)
""")


def decisions(sub,effects,total):
    b=read(D/"P198_timestep_gate.json")
    assert not b["eligible"],"B candidate needs next-step evaluation before finalizing"
    summary=list(csv.DictReader((REPORT/"P197_MatterGPT_Fair_Comparison.csv").open()))
    key={(r["task"],r["arm"],r["selection"]):r for r in summary}
    a1=key["A","D1","RAW"]
    a0=key["A","AR_C2","RAW"]
    b1=key["B","D3","RAW"]
    b0=key["B","AR_C2","RAW"]
    e=effects["E","all","own"]
    gap=effects["B","all","own"]
    table=f"""| A 组成—拓扑残差条件扩散 | DATA_BLOCKED | 147 个同组成验证对无正向图残差预测，形成能差值方差解释 −16.56，带隙 −0.87 | A3 训练与独立生成 NOT_RUN |
| B 时间步双属性控制 | INCONCLUSIVE | 完成 864 条冻结干预，六个插值配对对照 Holm 后均未过门槛 | B4 训练与独立生成 NOT_RUN |
| C Rollout-aware 去噪 | DATA_BLOCKED | 匹配揭示带的真实反向状态和加噪状态确有差异，所配真实参考在最后揭示级仅 7/64 兼容 | C4 训练与独立生成 NOT_RUN |"""
    markdown("P199_GO_STOP_Decision.md",f"""# P195–P199 结论

**第二创新点暂不放行。普通双属性条件扩散和同条件 MatterGPT 对照均完成 Pilot。**

| 候选 | 决策 | 主要证据 | 后续执行 |
|---|---|---|---|
{table}

【已直接核查】固定组成 Task A 的 RAW 合格唯一率，D1 {pp(a1['qualified_unique'])}，MatterGPT+C2 {pp(a0['qualified_unique'])}。自由组成 Task B 的 D3 {pp(b1['qualified_unique'])}，MatterGPT+C2 {pp(b0['qualified_unique'])}。每组 16 个目标、128 条请求。强基线同条件且共享评估。候选比较的 3pp 和 10% 门槛未转用于事后挑选基础模型。

【已直接核查】16 个独立组成的单轴响应，形成能 {ci_s(*e[:3])}、带隙 {ci_s(*gap[:3])}。训练阴性与代理读数不能推广为其他数据或更强科学评价下的上限。原有 C2、D4、P96 和 P146 Final 未改动。本轮新 GPU 持卡 {total:.5f} GPU·h。

【由数据推断】论文可以报告同条件基线、已知组成与真正属性控制的差别、两类采样器在同候选预算上的比较，以及负结果的具体淘汰条件。本轮没有独立算法通过 P199 实际收益与质量护栏，当前证据不足以确认第二创新点。

[主比较](P197_MatterGPT_Fair_Comparison.csv) · [独立响应](P199_Property_Response_Analysis.md) · [论文证据矩阵](P199_Claim_Evidence_Matrix.md)
""")
    markdown("P199_Claim_Evidence_Matrix.md","""# 论文证据矩阵

| 可以报告的结论 | 证据 | 边界 |
|---|---|---|
| 在冻结反向预算和分支表示内，续训 B1 在新面板上再次出现更多有限提议耗尽 | 已直接核查 · [P195](P195_Proposal_Exhaustion_Diagnosis.md) | 更新历史、优化器和 rollout 状态不能独立归因 |
| 24,324 个已认证双标签输入足以训练普通双属性扩散、固定组成和自由组成的同信息对照 | 已直接核查 · [P196](P196_Conditional_Diffusion_Baseline.md)、[P197](P197_Comparison_Readout.md) | 标明快照、结构约束、模型参数及初始化差别 |
| RAW、D2、D4 的合格唯一率可按一套冻结代理比较 | 已直接核查 · [配对结果](P197_MatterGPT_Fair_Comparison_paired.csv) | 一个训练 Seed，固定候选数，实际耗时不同 |
| 原目标高代理命中与固定组成的属性响应是不同证据 | 由数据推断 · [独立干预](P199_Property_Response_Analysis.md) | 成功配对的响应斜率不能补回失败端点，生成产出率仍以全请求计 |
| 当前残差预测、阶段选择、原样真实 rollout 三条路线均未过新算法准入 | 已核查冻结筛选 · [最终决策](P199_GO_STOP_Decision.md) | 仅适用于所测候选结构、数据与代理。不能据此推断所有新算法均无效 |
| 生成端点的真实 DFT 命中、稳定性与未见目标泛化 | 无法核查 | 本轮是代理和单训练 Seed，不具备用于该声明的样本或独立验证 |
""")
    (R/"README.md").write_text(f"""# P195–P199 多属性条件离散扩散

**P196/P197 完成。A 与 C 数据受限，B 证据不足。当前不放行第二创新点。** 本轮使用新 GPU 持卡 {total:.5f} GPU·h。

- [P195 提议耗尽诊断](reports/P195_Proposal_Exhaustion_Diagnosis.md)
- [P196 条件扩散训练与验证](reports/P196_Conditional_Diffusion_Baseline.md)
- [P197 双任务公平比较](reports/P197_Comparison_Readout.md)
- [P198 残差、时间引导和 rollout 证据](reports/P199_GO_STOP_Decision.md)
- [P199 独立属性响应](reports/P199_Property_Response_Analysis.md)
- [成本与持卡记录](reports/P199_Compute_Cost_Summary.md)
- [文献查新](reports/P199_Literature_Novelty_Audit.md)
- [来源哈希](data/historical_assets.json) · [SHA256SUMS](SHA256SUMS)

原始生成 Token 与图、每条推理及失败状态在 `data/*/raw.jsonl`。P96 的 CIF、结构和进程回执在各臂 `evaluation/work`。学习曲线、配置与权重在 `data/training`。所有候选的计划放行门槛及未运行项一并保留。
""")


if __name__=="__main__":
    total=costs()
    sub=fair()
    effects=independent()
    p196()
    decisions(sub,effects,total)
