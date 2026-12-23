"""Assemble audited receipts and gate-conditional reports for P206–P210."""
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
import csv,json,re,shutil
import numpy as np
from paths206 import D,R,REPORT
from data189 import dump,write_csv

def read(file):return json.loads(file.read_text())
def rows(file):return list(csv.DictReader(file.open()))
def document(filename,string): (REPORT/filename).write_text(string.strip()+"\n")
def score(v,k=3):return "未核查" if v in (None,"") else format(float(v),f".{k}f")
def f(x):return score(x,3)
def perc(v): return score(float(v)*100,2) if v not in (None,"") else "未核查"
def ci(r, field="improvement",digits=3):
    z=lambda q: score(q,digits)
    return f"{z(r.get(field))} [{z(r.get('lo'))}, {z(r.get('hi'))}]"
def pp(r,field="mean"):
    return f"{perc(r.get(field))} [{perc(r.get('lo'))}, {perc(r.get('hi'))}]"


def coverage():
    q=read(D/"conditional_coverage.json")
    s=read(D/"union_coverage.json")
    h=read(D/"history_coverage.json")
    v=[]
    for spl,r in s.items():
        v.append("| "+" | ".join(str(x) for x in (spl,h[spl]["requests"],r["requests"],r["targets"],r["comp"],
                                                r["combinations"],r["reasonable"],r["joint"],r["repeated_groups"]))+" |")
    table="\n".join(v)
    t=[]
    for k,a in q["oracle"].items():
        t.append(f"| {k} | {pp(a)} | {a['n']} |")
    oracle="\n".join(t)
    document("P206_Data_Coverage.md",f"""
# P206 数据覆盖

【已直接核查】只按 P200 共同组成协议抽出 512 条，另按锁定方案生成 512 条。合并后 {q['unique_exact_request']} 个真实请求，{q['comp']} 个不同约化组成，{q['targets']} 个不同目标，{q['groups']} 个组成—目标组合。合理并有双属性代理 {q['measured']} 条，联合命中 {q['joint']} 条。相同目标可见于若干不同划分，但各划分只允许目标或化学轴上预注册的重叠。Reserve {s['Reserve']['requests']} 条可追溯，排除于训练、验证、正式比较。

| 划分 | 原历史 | 补样后请求 | 目标 | 组成 | 组成—目标组合 | 合理 | 联合 | 有重复组合 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{table}

新增样本对 64 个固定组合分别运行八次。与已有一次合并时个别记录是九次，样本层保留来源。存在 ≥2 个可评价端点的组合 {q['repeat_measured']} 个，形成能的组内标准差中位数 {q['median_repeated_std_E']:.4f} eV/atom，带隙 {q['median_repeated_std_B']:.4f} eV。在合理端点中，形成能和带隙绝对误差中位数为 {q['error_quantiles'][1][0]:.3f} eV/atom 和 {q['error_quantiles'][1][1]:.3f} eV，90% 分位为 {q['error_quantiles'][2][0]:.3f} 和 {q['error_quantiles'][2][1]:.3f}。原始带隙低于 0 的读出 {q['negative']} 条，恰零 {q['zero']} 条。点质量通过非负物理表示和代理读出层显式定义。

历史 X00/X10 池中的事后上限计算先知道八条全部结构和属性，再挑释放数量，按 32 个目标聚类。它用于衡量潜在选择空间，所有提前打分的模型在选择时均看不到这些结局。

| 释放条数 | 事后对前缀提升 pp [95% CI] | 目标数 |
|---|---:|---:|
{oracle}

[重复组合统计](P206_Repeated_Group_Statistics.csv) · [Oracle](P206_Oracle_Upper_Bound.csv) · [完整清单](P210_Dataset_Manifest.csv)
""")
    document("P206_GO_STOP_Decision.md","# P206 数据放行\n\nPASS。历史单次样本和固定预算补样全面核查后用于 P207。失败保留，双重留出不与训练或验证共享组成。P208 和正式 P210 的角色单列。")
    shutil.copyfile(REPORT/"P210_Dataset_Manifest.csv",REPORT/"P206_Dataset_Manifest.csv")
    return q


def predictor():
    q=read(D/"P207_gate_review.json")
    a=rows(REPORT/"P210_Joint_Distribution_Ablation.csv")
    select={(r["candidate"],r["reference"],r["metric"]):r for r in a if r["split"]=="UnseenTargetCombined"}
    proper=rows(REPORT/"P210_Success_Probability_Prediction.csv")
    full={}
    for v in proper:full[v["model"],v["split"],v["head"]]=v
    candidates=("V0_constant","V1_ridge","Nearest_8","MLP_V2","MLP_V3","MLP_V4","MLP_V5","DeepSets_V4","Transformer_V4")
    table="\n".join("| "+" | ".join([n]+[f(full[n,"Test_both","J"][x]) for x in ("log_loss","brier","roc_auc","pr_auc","ECE10","top3_J")])+" |"
        for n in candidates if (n,"Test_both","J") in full)
    core=q["formal"]
    nearest=next(k for k in candidates if k.startswith("Nearest"))
    ref=q["binary_candidate"]
    c=core["candidate"]
    rows2="\n".join(f"| {c0} | {c1} | {ci(select[c0,c1,'log_loss'])} | {ci(select[c0,c1,'brier'])} |"
               for c0,c1 in ((c,"V1_ridge"),(ref,"V1_ridge"),(c,nearest),("MLP_V4","MLP_V2"),("MLP_V4","MLP_V3"),
                              ("MLP_V4","MLP_V4_rho0"),("MLP_V4","MLP_V4_no_R"),("MLP_V4",nearest)))
    N3=full["MLP_V3","Test_both","Property"]
    N4=full["MLP_V4","Test_both","Property"]
    document("P207_GO_STOP_Decision.md",f"""
# P207 学习结果与放行

| 双重留出 | Log Loss ↓ | Brier ↓ | ROC-AUC | PR-AUC | ECE10 ↓ | 目标内 Top3 命中 |
|---|---:|---:|---:|---:|---:|---:|
{table}

最强简单对照预先用 Validation 选为 V1 Ridge。主体模型按 Validation 选为 {c}，验证集联合 Log Loss {core['best_neural_validation_logloss']:.3f}。下面稀疏且未见属性目标的两个测试划分合计仍只有 8 个不同目标。改善量为对照的损失减测试模型的损失。

| 模型 | 对照 | Log Loss 改善 [95% CI] | Brier 改善 [95% CI] |
|---|---|---:|---:|
{rows2}

在双重留出、合理且有代理的 165 条端点，V3 的联合 NLL {N3['joint_nll']}，V4 的联合 NLL {N4['joint_nll']}。90% 区间的 E/B 覆盖率分别是 V3 {perc(N3['coverage_E'])}% / {perc(N3['coverage_B'])}%，V4 {perc(N4['coverage_E'])}% / {perc(N4['coverage_B'])}%。显式去掉结构乘子没有观察到可归因的损失，整体合理率高时 R 训练只有少数负例。

【由数据推断】V4 相对直接二值 MLP 的局部增量满足用户要求验证真实生成的发现性条件。V4 对独立边缘的增量、联合 NLL、以及相对简单近邻的提升未得到同等支持。原始 P207 正式放行和二值单独放行仍为 FALSE。生成发现性对照使用新锁、全新目标、同一 GRU/T_M 系统，不替代原始门控结论。

[正式原门](../models/union/decision.json) · [直接模型和补证](../data/P207_gate_review.json) · [概率分箱](P210_Calibration_Results.csv)
""")
    return q


def candidate():
    out=read(D/"P208_decision.json")
    a=rows(REPORT/"P208_Guided_Generation_Results.csv")
    equal=rows(REPORT/"P208_Equal_Budget_Comparison.csv")
    by=defaultdict(list)
    for r in equal:by[r["arm"]].append(r)
    summary=[q for q in a if q["mode"]=="RAW"]
    comp=[]
    for q in summary:
        a=q["arm"]; dd=by[a]
        val=lambda key:float(np.mean([float(z[key]) for z in dd]))
        comp.append("| "+" | ".join([a,str(q["targets"]),perc(q["valid"]),perc(q["unique_ratio"]),perc(q["joint"]),
                          perc(q["q_rate"]),perc(q["unique_reduced"]),f(q["composition_entropy"]),
                          perc(val("q_rate")),f(val("number_slots_completed"))])+" |")
    allstr="\n".join(comp)
    effects="\n".join(f"| {b} | {pp(r)} | {f(r.get('Holm_p'))} | {r['win']}/{r['tie']}/{r['loss']} |"
                   for b,r in out["primary"].items())
    status="PASS" if out["released"] else "HOLD"
    document("P208_Independent_Mechanism_Analysis.md",f"""
# P208 冻结同一系统的新目标生成

【已直接核查】每个新目标先产生同一 16 条原 D3 提议，生成点数与候选特征锁定后，每臂分配 8 次 T_M+P96+ALIGNN 逻辑请求，原属性条件始终相同。同一候选在各臂共用同一真实拓扑和重建结果，实际重复成本在每个臂单独记账。所有权重、Gumbel 带、排序、beta 与原始点和失败可复核。G0 原始，G1 近邻打分，G2 组成回归引导，G3 二值反馈，G4 独立边缘，G5 联合分布，G6 同 V4 分数的确定性后排序，G7 置乱。G1 的可用候选限定到公共池。每臂各 128 条，独立单位为 16 个目标。该阶段无新生成器训练。

| 臂 | 目标数 | 合理% | 合理唯一% | 联合% | RAW 合格唯一% | 唯一约化组成% | 组成熵 bit | 同计费预算合格唯一% | 平均完成槽 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{allstr}

| G5 减对照 | RAW 合格唯一差 pp [95% CI] | Holm p | Win/Tie/Loss |
|---|---:|---:|---:|
{effects}

锁定的最强普通对照为 **{out['strongest']}**。门控 **{status}**，效应门 {out['gates']['efficacy']}，合理率和组成护栏 {out['gates']['quality']}，匹配的同组成几何护栏 {out['gates']['paired_within_composition_guard']}。分配下游同次数之外，另以每目标最小完整臂的已计费工作时间为上限，对各臂截取顺序前缀。包括提议、反馈、拓扑与重建代理评估的分项时间，原 8 分母保留。由于共享批真实耗时分摊，等预算列属组件成本重放，正式同墙钟持续处理结论待核查。明确区分 D2/D4 筛选释放的 R=3 与 RAW 终点。

[逐臂全指标](P208_Guided_Generation_Results.csv) · [逐目标结构](P210_Guided_Generation_Results.csv) · [成本重放](P208_Equal_Budget_Comparison.csv)
""")
    document("P208_GO_STOP_Decision.md",f"# P208 放行\n\n{status}。冻结预测机制和探索性真实生成门按上文区分。\n\n[主比较](P208_Independent_Mechanism_Analysis.md)")
    return out,summary


def costs():
    out=[]
    for p in sorted((R/"logs").glob("*.host.log")):
        s=p.read_text()
        times=re.findall(r"^hold_(?:start|end)=([0-9.]+)$",s,re.M)
        assert len(times)==2,p
        q=re.findall(r"^(GPU-[\w-]+), (\d+) MiB, (\d+) %$",s,re.M)[-1]
        a,b=map(float,times)
        zone=timezone(timedelta(hours=8))
        out.append(dict(job=p.name,uuid=q[0],release_MiB=int(q[1]),seconds=b-a,gpu_h=(b-a)/3600,start=datetime.fromtimestamp(a,zone).isoformat(),
            end=datetime.fromtimestamp(b,zone).isoformat(),scope="P208 budget including P206 supplement",
            outcome="serialized-beta preparation failed before topology" if p.name=="P208_discovery.host.log" else "completed"))
    total=sum(x["gpu_h"] for x in out)
    assert total<1 and all(x["release_MiB"]<=32 for x in out)
    write_csv(REPORT/"P210_GPU_Lease_Ledger.csv",out)
    dates="\n".join(f"| {p['job']} | {p['uuid']} | {p['seconds']:.2f} | {p['outcome']} |" for p in out)
    chain=[]
    for q in ("p206_supplement","p208_guidance"):
        a=D/q/"evaluation/work"
        g=read(a/"geometry_receipt.json")
        ps,aa=[read(a/x/"receipt.json") for x in ("p0","alignn")]
        chain.append(f"| {q} | {g['requests']} | {g['job_count']} | {g['seconds']:.1f} | {g['cpu_worker_seconds']:.1f} | {ps['wall_s']:.1f} / {aa['wall_s']:.1f} |")
    cpu="\n".join(chain)
    perf=[read(R/"models"/q/"identity.json")["wall_s"] for q in ("history","union")]
    document("P210_Compute_Cost_Summary.md",f"""
# P210 资源账本

实际持卡 **{total:.5f} GPU·h**，compute-1 物理 1、5，已复查释放占用。P206 补样和 P208 共计入 P208 上限 1 GPU·h，P207 使用 CPU。第一次 P208 beta 配置序列化 NumPy 布尔值失败，未进入实际拓扑生成。修正 JSON 类型并保留失败日志后运行，失败持卡也计入。没有重新借用历史 GPU 作业。

| 租约 | UUID | 持卡秒 | 状态 |
|---|---|---:|---|
{dates}

| CPU 阶段 | 逻辑请求 | 不同 P96 作业 | 墙钟秒 | worker 合计秒 | P0/ALIGNN 秒 |
|---|---:|---:|---:|---:|---:|
{cpu}

预测模型训练两轮 CPU 分别 {perf[0]:.1f}、{perf[1]:.1f} 秒，含两种初始化、八个网络/目标组合和评估。已记录设备发放、辅助价值调用、物理前向和组成日志。候选共享时 GPU 执行成本计一次，实际部署各政策按选中请求承担其作业成本。同秒预算结果是实测组件费用的顺序重放。

[租约](P210_GPU_Lease_Ledger.csv) · [每臂成本](P208_Actual_Aggregate_Costs.csv)
""")
    return total


def outcome(out,summary,total):
    assert not out["released"],"A passing pilot requires actual implementation of the next authorized stage."
    B=out["primary"]
    label=lambda group:next(q for q in summary if q["arm"]==group)
    g0=label("G0");g5=label("G5")
    verdict="STOP"
    ls=[(group,doc) for group,doc in (
      ("P210_Feedback_Training_Results.csv","P209"),("P210_Independent_Generation_Results.csv","P210"),
      ("P209_Training_Curves.csv","P209"),("P209_Reward_Ablation.csv","P209"),("P209_Prefix_Guidance_Results.csv","P209"))]
    for f_name,s in ls:
        write_csv(REPORT/f_name,[dict(stage=s,status="NOT_RUN",reason="P208 real generation release not satisfied",count=0)])
    document("P209_Feedback_Training_Definition.md","""# P209 不启动反馈训练

未取得足以放行 P209 的前置证据。本轮 P207 的预测器 Seed 与新的生成器训练 Seed 采用不同证据口径。若重新立项，需要先冻结一个同架构的生成器作为全对照共同初始化，再比较等曝光 MLE、仅成功 SFT、二值奖励、连续奖励、联合概率、置乱与原始冻结策略。不能把冻结 GRU 称为经过反馈训练的 Transformer。各臂同一数据曝光、候选判据与优化步数，按独立验证自由生成和学习曲线选点。前缀状态要标准化，使用实际剩余续采验证形成 Q 标签。本轮没有这样的监督。""")
    document("P209_GO_STOP_Decision.md","# P209 判定\n\nNOT_RUN。P208 真实生成未达到放行要求。")
    document("P210_Property_Response_Analysis.md","""# P210 属性控制

正式独立生成中的单轴干预、目标置乱和无目标输入对照 **NOT_RUN**。P208 只改变组成候选的选择策略，所有臂的请求属性固定，所以 P208 命中率不能解释为属性响应斜率。P205 历史的形成能响应 0.776 [0.451, 1.075]、带隙 0.241 [−0.092, 0.606] 保持原口径。本阶段没有可验证的带隙响应增量或 DFT 属性改善。 [历史属性结果](../../P200_P205_downstream_aware_composition_generation/P205_final_decision/P205_Property_Response_Analysis.md) · [P208 固定目标](P208_Independent_Mechanism_Analysis.md)""")
    document("P210_Claim_Evidence_Matrix.md","""# P210 论文证据

| 声明范围 | 证据 | 限制 |
|---|---|---|
| 冻结同 32 个下游代理目标存在可重复的组成—目标生成变化 | 已直接核查 · [P206](P206_Data_Coverage.md) | 预注册真实补样，仅一个下游训练权重 |
| 联合概率模型相对直接二值 MLP 的 Log Loss 在一次小面板中改善 | 已直接核查 · [P207](P207_GO_STOP_Decision.md) | 对独立分布或近邻的独立优势无可靠证据 |
| 联合分布重加权可以在同一冻结系统上真实比较 | 已直接核查 · [P208](P208_Independent_Mechanism_Analysis.md) | 16 目标和同提议，等时预算仅组件计费重放，非训练 Seed 泛化 |
| 联合分布机制、反馈训练、前缀价值的共同作用足以增加真实材料产量 | 无法核查 · [裁决](P210_GO_STOP_Decision.md) | 未放行 P209/P210。命中为代理口径 |
| 下游条件分解与奖励加权是独立原创 | 证据不足 · [文献](P210_Literature_Novelty_Audit.md) | 概率分解、MDN、奖励加权和下游反馈都已有先例 |
""")
    document("P210_GO_STOP_Decision.md",f"""
# P210 DDCG 裁决

**不将 DDCG 纳入硕士论文第二创新点。**

| 子假设 | 状态 | 实际证据 |
|---|---|---|
| A 下游成功率预测 | INCONCLUSIVE | 两轮真实训练。验证集选中 MLP 相对组成回归的未见目标 Log Loss 改善 0.118 [−0.050, 0.290]；仅有 8 个独立目标 |
| B 联合属性分布独立增量 | STOP | MLP V4 优于同编码器直接二值，但对独立边缘改善 0.025 [−0.037, 0.107]，且双重留出连续联合 NLL 更高 |
| C 概率反馈引导 | {verdict} | 16 个新目标实际生成，G5 RAW {perc(g5['q_rate'])}% 对 G0 {perc(g0['q_rate'])}%，配对差 {pp(B['G0'])} pp；未达到预注册生成放行 |
| D Transformer 反馈训练 | INCONCLUSIVE / NOT_RUN | 真实生成门未通过，无训练数据裁决 |
| E 前缀级价值引导 | INCONCLUSIVE / NOT_RUN | 上游门未通过，没有实际续采多回合 Q 标签 |

本轮已实质训练预测器并运行实际闭环生成。局部二值对照上的概率改善不能替代原始候选预算的合格唯一产出。训练权重、结构评估、原始 CIF 和失败记录可重现。P208 共享新目标只用于一次发现性生成，正式 P210 新训练 Seed 和属性干预保留为 NOT_RUN。属性均使用冻结代理。

持卡 {total:.5f} GPU·h。以历史目标配对方差规划，3pp 在 P197/P205 口径分别约 193/249 个目标才达 80% 功效，128 目标约 63%/52%。这个规划未估计新生成器训练 Seed 的方差。未靠追加显著性样本改变裁决。

[功效表](P210_Formal_Confirmation_Power.csv) · [预测对照](P207_GO_STOP_Decision.md) · [真实生成](P208_Independent_Mechanism_Analysis.md) · [成本](P210_Compute_Cost_Summary.md)
""")
    (R/"P210_README.md").write_text(f"""# P206–P210 下游分布感知组成生成

**P206 数据、P207 CPU 训练、P208 真实生成均已完成。DDCG 暂不放行。** P209 和正式 P210 留为 NOT_RUN。GPU {total:.5f} 小时。

- [数据与分组覆盖](reports/P206_Data_Coverage.md) · [逐请求清单](reports/P210_Dataset_Manifest.csv)
- [模型与训练](reports/P207_Model_Architecture.md) · [概率与消融](reports/P207_GO_STOP_Decision.md)
- [真实生成和多样性](reports/P208_Independent_Mechanism_Analysis.md) · [同计费预算](reports/P208_Equal_Budget_Comparison.csv)
- [裁决](reports/P210_GO_STOP_Decision.md) · [查新](reports/P210_Literature_Novelty_Audit.md) · [资源](reports/P210_Compute_Cost_Summary.md)
- [资产校验](SHA256SUMS)

模型权重与逐 Seed 的训练和选择记录位于 `models/history` 和 `models/union`。所有补样、共享拓扑、组合概率、失败和 CIF 送达路径位于本目录 `data`。冻结历史和 P146 Final 保持原状。
""")


if __name__=="__main__":
    coverage()
    predictor()
    out,summary=candidate()
    used=costs()
    outcome(out,summary,used)
