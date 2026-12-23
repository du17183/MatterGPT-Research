"""Archive the preregistered decision without inventing results for unopened stages."""
from collections import Counter
from pathlib import Path
import csv
import json
import shutil
import hashlib

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
A=ROOT/"P247_i16_reproduction_and_prefix_audit"
B=ROOT/"P248_future_graph_prediction_training"
C=ROOT/"P249_generation_validation"
F=ROOT/"P250_independent_confirmation"
H=E/"P225_P246_twenty_algorithm_discovery"
TARGETS={"edge_count":"独立周期边数","parallel_excess":"端点平行边盈余","self_images":"自镜像边数",
    "finite_components":"有限商图分量数","rank_max":"最大分量的周期秩"}

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while part:=f.read(1048576):
            h.update(part)
    return h.hexdigest()

def read(path):
    return json.loads(path.read_text())

def write(path,t):
    with path.open("x") as f:
        f.write(t.strip()+"\n")

def copy(src,dst):
    assert not dst.exists()
    shutil.copyfile(src,dst)

def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def tab(headers,data):
    return "\n".join(["| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |"]+
        ["| "+" | ".join(str(v).replace("|","｜") for v in row)+" |" for row in data])

def csv_out(path,data):
    with path.open("x",newline="") as f:
        enc=csv.DictWriter(f,fieldnames=list(data[0]))
        enc.writeheader()
        enc.writerows(data)

def main():
    a=read(A/"p247_receipt.json")
    i16=read(A/"i16_replay_receipt.json")
    x=read(A/"p247_graph_auxiliary_contracts.json")
    hypotheses=rows(A/"P247_Composition_Control_Results.csv")
    props=rows(A/"P247_Invariant_Distributions.csv")
    old=rows(A/"P247_Historical_Graph_Associations.csv")
    assert sha(ROOT/"prereg.md")== (ROOT/"prereg.sha256").read_text().split()[0]
    assert i16["fully_reproduced"] and not a["passes"]
    assert a["structures"]==1152 and a["prefixes"]==4608
    contrasts=[q for q in hypotheses if q["label"] in list(TARGETS)[:3] and q["candidate"]=="P4"]
    note=tab(["预测对照","变量","基线 MAE","P4 MAE","相对改善","配对 MAE 改善 95% CI","Holm p"],[
        (q["candidate"]+"−"+q["reference"],TARGETS[q["label"]],f"{float(q['maebase']):.4f}",
         f"{float(q['maenew']):.4f}",f"{float(q['rel_gain']):+.2%}",
         f"[{float(q['lo']):+.4f}, {float(q['hi']):+.4f}]",f"{float(q['holm']):.4f}" if q["holm"] else "描述性") for q in contrasts])
    repro=tab(["旧产物","新旧 SHA 完全一致","张量或 CSV 逐位一致"],
              [(k,v["exact_files"],v["equivalent"]) for k,v in i16["files"].items()])
    write(A/"P247_I16_Reproduction.md",f"""# P247 冻结 I16 重演

I16 在 P246 已经执行前缀条件预测。真实实现先由完整目标图的边数选择一个位置，n_atoms + 3⌊E_raw/2⌋，再用 MatterGPT 的 ln_f 隐状态预测六维完整图统计。用到 log1p 原始边数、有限商图分量数、最大分量 winding 秩、最大端点多重边重数的 log1p、平均度、度≥6 的比例。它没有显式剩余量标签、在线阶段抽取或者多阶段损失，完整目标图只用于监督和决定读出位置。等参数负控在长度桶内置乱六维标签。

旧代码在钩子的条件槽仍存在时直接用 pos 取索引，因此读到的是少消费一个 SLICES Token 的真实状态。由完整边数选位还会泄露读出时点的选择信息。例如当节点块已知时，位置给出原始边数的两值区间。旧结果保留并逐位复现。新探针用在线事件选点，按 [BOS＋已消费 Token] 的最后一个元素取模型输出，计入额外条件槽。第一次新探针索引对齐失败已留痕，修复后未改 3e-5 数值门。

主头与辅助线性头共享可训练骨干。辅助头独有 96×6+6=582 个参数。训练损失为 L_AR+0.1·标准化 MSE，各分量用训练样本均值和方差，标准差下限 .05。P246 两臂用同 128 更新、每臂 136,362 有效 Token。推理只加载骨干和 AR 头，辅助头在生成之前卸除。按一次乘加为 2 FLOP，辅助头每样本读出前向约 1,152 FLOP，另有标准化目标构造和反传，未做系统 FLOP profiler。

{repro}

I16 端点 93/96，置乱 88/96，合理唯一差 +5.21 pp，配对 95% CI [0.00,+10.42] pp。对同 Token 普通 MLE 为 93/96 对 92/96，+1.04 pp，区间 [0.00,+3.13] pp。只重演两臂梯度训练和历史逐目标统计。本次没有重生成旧端点。历史 768 条包含主比较的 576 条和 I16 补测的 192 条，重建、属性及失败证据按两批保留。

[I16 源码](../../P225_P246_twenty_algorithm_discovery/src/invariant_pilot.py) · [P246 端点报告](../../P225_P246_twenty_algorithm_discovery/P246_final_decision/P246_GO_STOP_Decision.md) · [身份清单](i16_replay_receipt.json) · [时序修复失败日志](../logs/prefix_audit.log)
""")
    write(A/"P247_Invariant_Definitions.md",f"""# 不变量定义与范围

令 T⊆V×V×ℤ³ 是显式完整三元组组成的周期商图，周期边取 (u,v,t) 与 (v,u,−t) 的同一等价类。P123 effective 基于同一有效边类合并同边及方向镜像，并移除零增益自环。平行边用端点相同且增益不同保留。等价性适用于同一个有限周期商图在节点换序、边方向、规约和 unimodular 换基下的表示，不把原胞与任意超胞的绝对计数等同。

| 候选 | 严格定义和类型 | 自镜像与多重边 | 变换检查与用途 |
| --- | --- | --- | --- |
| 节点度分布 | 无序整数直方图；d(v) 为边关联数 | 每个自镜像给同节点贡献 2，平行边独立计 | 节点重编号只置换单节点的度。完整图作诊断 |
| 度统计 | 度均值、分位数或度≥6 比例；连续/比例 | 同上 | 从当前已声明节点与完成边算，节点数改变时比例非可加 |
| 周期边数量 | E=有效的独立边类数；整数 | ± 自镜像合并一次，零增益自环排除。多重边保留 | 主标签，可算剩余 |
| 多重边 | P=E−不同无向端点对数；整数。多重端点组数、最大重数另报，三者含义不同 | 自镜像作为其所在端点对的边；去方向重复后计算 | P 为主标签，新增边至已有端点对时增一 |
| 自镜像边 | S=Σ1[u=v]；有效周期边整数 | 自镜像电压 t 和 −t 表示同一无向边，零电压不计 | 主标签，可算剩余 |
| 周期标签分布 | 字符频数仅在固定图表与方向约定中有意义 | 自镜像在节点规约下抵消，但原符号可翻，基变换仍会改 | 96/96 规范变换随机负控改变裸平移频数，淘汰 |
| 周期秩 | 每个商图分量的整数绕行子格的秩，本报采用分量最大秩；整数类 0–3 | 自镜像一边构成循环，多重边可以构成两边环。用 P124 HNF/Smith | 完整图诊断，不用逐值相减 |
| 有限商图分量 | 忽略绕行标签，在声明节点及已完成边上算连通分量；整数 | 自镜像无法合并不同节点，平行边不增加连通性 | 无向商图量，不代表无限展开的分量数 |
| 局部配位 | 此处只指拓扑边关联度；不将其称为三维距离或配位化学真值 | 基于已明确定义的有效边 | 可按元素或计数分箱，本轮留诊断 |
| 周期绕行子格 | 固定基比较 HNF，可逆整数换基后比较 Smith 因子 | 同周期秩 | 精确整数签名。分量不同必须分开计算，不用混合循环子格取代最大分量秩 |

三个主计数的部分量在合法结构完成过程中只能保持或增加。未完整的端点或方向三元组不算边。只有已被声明的节点才能定义剩余度，节点未声明不给度标签。分量和秩不使用数值相减。

{tab(["开发集量","n","中位数","四分位范围","众数计数","序列长 Spearman","形成能 Spearman","带隙 Spearman"],[
    (TARGETS[r["label"]],r["n"],r["median"],r["p25"]+"–"+r["p75"],r["mode_count"],r["rho_length"],r["rho_e"],r["rho_gap"])
    for r in props if r["split"]=="Validation"])}

[完整分布](P247_Invariant_Distributions.csv) · [原始生成的图质量关联](P247_Historical_Graph_Associations.csv)
""")
    write(A/"P247_Periodic_Graph_Canonicalization.md",f"""# P124 周期规约复核

边约定取 d=(f_v+t−f_u)H。节点切换 f'_i=f_i+k_i 对应 t'=t+k_u−k_v。换基 H'=UH 时令行向量 t'=tU⁻¹。任意闭环内节点规约项相消。复用 P123 effective 和 P124 wind_info，再与 P179 整数绕行 HNF/Smith 分量结果交叉核验。没有用“非零电压边条数”替代绕行秩。无穷展开图的组间连通依赖生成的子格和陪集指数，有限商图分量只由端点图决定。

- 1,152 条认证完整图逐条检查原始 Token、端点和整数电压一致。
- 96 张真实图组合变换通过。附加 {x['real_transforms']} 个分开施加的变换全部通过，分别为节点重编号、边乱序、反边、switching、整数换基。
- 单节点 ±2 自镜像与零环的合并合同通过。双分量例验证最大分量秩与有限商图分量分列。
- 4,608 个前缀由实际 C2 Prefix/Masks 抽取。训练 768、开发 384，每个组成只取一结构，两侧无 CIF SHA 与规范组成交叠。三个主标签和阶段记录零缺失。本轮只认证已给出的等价变换，不将摘要视为完整图同构证明。
- 固定因果检查的完整序列与截断输入最大隐藏层绝对误差 {a['causal_truncation_max_error']:.3g}，通过 3e-5。完整图身份和全图统计只作监督或分析列。

[P124 原始规约](../../P124_gauge_consistent_multi_edge_geometry/P124_Coordinate_Gauge_Audit.md) · [新前缀清单](P247_Prefix_Dataset_Manifest.csv) · [逐结构不变量检查](P247_Separate_Invariance_Transforms.csv)
""")
    write(A/"P247_Literature_Audit.md",'''# 原论文与作者代码 · 2026-12-06

- GraphRNN 将图生成分解为已生成图上的节点与边序列预测。代码 model.py 的循环读出直接参数化邻接动作。论文中的全图统计用于生成评价，所读实现没有 SLICES prefix 到周期标签的辅助头。[论文](https://proceedings.mlr.press/v80/you18a.html) · [代码](https://github.com/snap-stanford/GraphRNN/blob/master/model.py)
- GRAN 从部分图逐块生成边，重点是对待生成邻接的相关性建模。作者实现的 GRANMixtureBernoulli 是下一块概率，不是本实验的全图计数辅助监督。[论文](https://arxiv.org/abs/1910.00760) · [代码](https://github.com/lrjconan/GRAN/blob/master/model/gran_mixture_bernoulli.py)
- GraphGen 用 minimum DFS code 连接序列模型与图。选定序列方式和似然本身已有先例。[论文](https://arxiv.org/abs/2001.08184) · [代码](https://github.com/idea-iitd/graphgen)
- EDGE 显式建模未来度约束，按已知目标度与当前度的差处理稀疏去噪。剩余结构量作为建模信号已有直接先例。EDGE 属于已知或先抽目标度的条件去噪，本实验拟从 SLICES 前缀估计未知的最终统计。[论文](https://proceedings.mlr.press/v202/chen23k.html) · [作者实现](https://github.com/tufts-ml/graph-generation-EDGE)
- GraphMAE 的 encoder/decoder 恢复被遮掩节点特征。未来结构与掩码重建不是同一个监督变量，多任务或图辅助学习都已存在。[论文](https://arxiv.org/abs/2205.10803) · [模型源码](https://github.com/THUDM/GraphMAE/blob/main/graphmae/models/edcoder.py)
- CPC 用上下文预测未来表示。MTP 从同一前缀监督多个未来 Token。它们界定了未来预测及联合辅助头的近邻。本次不将改变辅助读出内容或改名主张为通用原创。MTP 作者代码链接未核实。[CPC](https://arxiv.org/abs/1807.03748) · [MTP 原文 §2, §5](https://arxiv.org/html/2404.19737)
- PICARD 在前缀解析时限制合法续写，基础模型不变。MatterGPT 原生 SLICES 和双属性接口已有源码。这里拟议改变的是训练目标，冻结 C2 仍是统一推理后端。[PICARD](https://aclanthology.org/2021.emnlp-main.779/) · [代码](https://github.com/ServiceNow/picard) · [MatterGPT](https://arxiv.org/abs/2408.07608) · [SLICES/原代码](https://github.com/xiaohang007/SLICES)

直接本地最接近的是 I16：同一主干从单一半程前缀预测完整周期图统计。P53/P54 对齐前缀后预测哪些具体关系、周期边尚未出现，属于更细的增量监督。PFGP 本轮区别限于在线可选的多语义点、已确立的非负剩余计数与验证更强的简单前缀对照。图统计辅助、预测未来、动态语法限制均已有先例。未在本轮来源中核实完全相同的多阶段周期计数训练，也没有足够证据声称首次或训练机制独立创新。

[P53](../../P53_periodic_graph_relation_prediction/reports/P53_decision.md) · [P54](../../P54_incremental_periodic_relation/reports/P54_decision.md) · [I16 逐位重演](P247_I16_Reproduction.md)
''')
    write(A/"P247_GO_STOP_Decision.md",f"""# P247 STOP 当前 PFGP 实例

I16 训练重演、冻结权重身份、标签与 CIF/序列连接、图不变量、因果等价和分组均通过。真实前缀能提供信号，但隐状态的边际信息未通过预注册强对照。所有早期比较以 384 个互异开发组作为配对单位。

{note}

P3 对 P2 的边数收益仅 1.45%，区间 [−0.1114,+0.3407] 条边。P4 相比 P5 改善边数 6.94%，说明真实匹配优于置乱。P4 对 P6 只减少 0.1594 条边的 MAE，2.06%，区间 [−0.0674,+0.3904] 条边，Holm p 0.2611。平行边、自镜像也未通过双门。只用组成的 P0 能说明问题有信号，不能建立 Transformer 隐层相对部分图的净增量。

没有结果表明任一计数同时通过 P5、P6。未启动完整图预测、剩余量或阶段化训练。没有 P248/P249 新生成、P250 独立确认。上述结果不否定非线性预测器或更强模型的可能，只决定这套冻结表示与前缀任务不放行。
""")
    finalize(a,i16,x,note,props,old)

def finalize(a,i16,x,note,props,old):
    algorithm="""# PFGP 预案 · NOT_RUN

使用冻结 C2 下的真实事件相位。t₀ 是首次声明原子后，t₁ 是首个完整周期边后，t₂ 是首边之后首次消费下个边的第一端点，t₃ 是首次出现 C2 允许 EOS 的已完成边状态。第二端点和图表标签未来尚未出现时保持未知。阶段读出索引受模型内部条件槽偏移约束。缺阶段单列并在辅助损失中屏蔽。结构只计一个身份。

在每可用 t 上令 h_t=Transformer(x≤t,y) 并从已完成三元组计算 q_t=(E_t,P_t,S_t)。拟议 M2 用软正链接的计数头 μ_t=softplus(g(h_t,q_t))，以目标 y=I*(G) 最小化 Σ(μ−y log μ) 的适当归一形式。M3 仅对三个严格单调整数改用 y=I*−I_t，输出可加还原。每结构相位权重和为 1。M4 单独给阶段信息（轻量 Embedding 或等容量残差）。M4 区分阶段后须用同参数的普通位置对照。若研究秩和连通分量，则必须对完整结果采用分类，不给它们定义“差值标签”。

原 AR CE 不变。L_total=L_AR+λ·L_future，λ 初始锁 .1。多相位监督不能将 Token 计数翻倍当成等预算。辅助头只拟供训练，推理保持原模型头、C2 和现有缓存路径。M7 若增加一致性只能以适当置信度与时序校准为前提，信息开放不意味着条件分布应完全相同。

对照预案为 M0 MLE，M1 冻结 I16 原机制，M2 全图计数，M3 剩余，M4 阶段，M5 置乱，M6 等参数普通位置辅助。共同 P195 起点和训练更新合同，无完整未来图输入。只有逐条使用同训练样本与更新、记录计算、通过端点才可谈阶段及剩余的独立贡献。

实际只实现并运行 P247 的已认证前缀读取、不变量计算与冻结表示探针。P247 未过强对照，训练头、32/128 过拟合、384 更新、验证自由生成及三 seed 未执行。不得将本设计文档冒充实现成功。
"""
    write(B/"P248_PFGP_Architecture.md",algorithm)
    write(F/"P250_PFGP_Algorithm.md",algorithm)
    conf=dict(status="NOT_RUN",blocker="P247 P4 vs P6 gate failed for all pre-specified indicators",
              frozen_initial_sha="11b05527f4438ef111a6754b725e60a7fab49f664ee66de55364b838281aab2f",
              planned_arms=["M0","M1","M2","M3","M4","M5","M6"],planned_updates=384,
              planned_snapshots=[64,128,384],planned_optimizer="AdamW",planned_lr=2e-4,planned_batch=8,
              planned_aux_lambda=.1,actual_updates=0,actual_new_training_seeds=0,actual_pfgp_requests=0,
              historical_reproduction_audit=dict(arms=2,steps_per_arm=128,exposure_per_arm=136362,
              device="CPU",new_generation=0),prereg_sha=sha(ROOT/"prereg.md"))
    write(B/"P248_Training_Configuration.json",json.dumps(conf,indent=2,ensure_ascii=False))
    copy(B/"P248_Training_Configuration.json",F/"P250_Training_Configuration.json")
    for stem in ("Training_Curves","Invariant_Prediction_Results","Phase_Comparison",
                 "Residual_Prediction","Parameter_FLOPs_Comparison"):
        csv_out(B/f"P248_{stem}.csv",[dict(arm=m,status="NOT_RUN",updates=0,split="None",
           reason="P247 P4 未优于具同一部分图特征的 P6",value="") for m in conf["planned_arms"]+["M7"]])
    for target,source in (("Training_Curves","Training_Curves"),("Invariant_Prediction_Results","Invariant_Prediction_Results"),
                          ("Residual_Prediction_Results","Residual_Prediction"),("Semantic_Phase_Results","Phase_Comparison")):
        copy(B/f"P248_{source}.csv",F/f"P250_{target}.csv")
    write(B/"P248_GO_STOP_Decision.md","# P248 NOT_RUN\n\nP247 仅显示相对组成和置乱的信号，早期真实前缀的 Transformer 隐状态未超过冻结强对照。未启动 PFGP 训练或自由生成。旧 I16 重演属于 P247。")
    for n in ("Generation_Results","Paired_Effects","Algorithm_Ablation","Quality_Guardrails"):
        labels=["G0","G1","G2","G3","G4","G5"] if n=="Generation_Results" else [
            "M2−M0","M2−M1","M3−M2","M4−M3","M2−M5","M4−M6"] if n in ("Paired_Effects","Algorithm_Ablation") else [
            "reasonable","unique","joint_proxy_hit","within_comp_distance","novelty","C2"]
        csv_out(C/f"P249_{n}.csv",[dict(arm_or_metric=m,status="NOT_RUN",request_n=0,target_n=0,
               value="",ci95="",reason="P248 未获得后续资格") for m in labels])
        copy(C/f"P249_{n}.csv",F/f"P250_{n}.csv")
    write(C/"P249_GO_STOP_Decision.md","# P249 NOT_RUN\n\nP248 未启动，不解锁发现面板自由生成或 D4 对照。历史 P246 端点不归入这里。")
    write(C/"P249_Compute_Cost.md","# P249 成本\n\n新生成 0、新结构重建 0、新代理评估 0。GPU 0 GPU·h。")
    chosen=[r for r in old if r["arm"] in ("I16","I16_null","B3")]
    dist=tab(["历史臂","标签","可解析合格","可解析失败","缺解析","合格中位","失败中位","描述性 AUC"],
       [(r["arm"],TARGETS[r["label"]],r["geometry_pass_parseable"],r["geometry_fail_parseable"],r["parser_missing"],
         r["reasonable_median"] or "无样本",r["failed_median"] or "无样本",r["auc_descriptive"] or "未估计") for r in chosen])
    words=f"""# 周期图分布

P249 新采样和结构评价 NOT_RUN。本表只复用 P246 的真实结构记录和 raw SLICES。历史 768 条中 {a['historical']['parsing']} 条能提取有效图输入。对各臂无完整可用三元组的 66 条单列，未将缺解析当作零边。保留全部原始请求分母。

{dist}

AUC 只计算可解析队列上的图计数与旧 P96 合理标签关系，有解析后选择、目标组成与序列长度混杂。每臂失败例少，不能据此推出未来计数头能减少失败、改变复杂结构生成或防止模式坍塌。PFGP 新生成的性质仍将是代理，当前无新增端点值。

[历史逐请求图质量](../P247_i16_reproduction_and_prefix_audit/historical_generated_graph_quality.csv) · [全历史分臂描述](../P247_i16_reproduction_and_prefix_audit/P247_Historical_Graph_Associations.csv)"""
    write(C/"P249_Graph_Distribution_Analysis.md",words)
    write(F/"P250_Graph_Distribution_Analysis.md",words)
    for base,oldname,newfile in [(A,"P247_I16_Reproduction.md","P250_I16_Reproduction.md"),
        (A,"P247_Invariant_Definitions.md","P250_Invariant_Definitions.md"),(A,"P247_Prefix_Dataset_Manifest.csv","P250_Prefix_Data_Manifest.csv"),
        (A,"P247_Future_Invariant_Predictability.csv","P250_Future_Invariant_Predictability.csv"),
        (A,"P247_Composition_Control_Results.csv","P250_Composition_Control.csv"),
        (A,"P247_Literature_Audit.md","P250_Literature_Novelty_Audit.md")]:
        src=base/oldname
        if newfile.endswith(".csv"):
            copy(src,F/newfile)
        else:
            content=src.read_text()
            for oldp in ("i16_replay_receipt.json","P247_Invariant_Distributions.csv",
                         "P247_Historical_Graph_Associations.csv","P247_I16_Reproduction.md"):
                content=content.replace(f"]({oldp})",f"](../{A.name}/{oldp})")
            write(F/newfile,content)
    measurements=[]
    for p in sorted((ROOT/"logs").glob("*.resources.txt")):
        lines=[l.strip() for l in p.read_text().splitlines()]
        def val(prefix):
            return next((l.split(": ",1)[-1] for l in lines if l.startswith(prefix)),"未记录")
        measurements.append((p.name,val("Elapsed"),val("User time"),val("System time"),val("Maximum resident"),val("Exit status")))
    write(F/"P250_Compute_Cost_Summary.md",f"""# 资源

GPU·h **0**。两台 H20 主机有现有进程，未占用设备。P247 前缀审计和旧 I16 重演均走 CPU，均 4 PyTorch 线程。首轮因果索引错误留存，复跑通过。原 GPU 预算 4+4+4 GPU·h 没有动用。

{tab(["命令日志","墙钟","user s","system s","峰值 RSS KiB","退出"],measurements)}

旧 I16 两臂重演共 272,724 个训练 Token、256 更新。PFGP 0 训练 Token、0 新模型前向生成、0 新 CIF，未来头 FLOP、KV Cache、D4 和 GPU 端到端成本均未执行。P247 真实静态前缀前向见统计，不能算成 PFGP 独立生成。CIF 及属性均复用冻结 P246 端点。
""")
    write(F/"P250_Claim_Evidence_Matrix.md","""# 主张可用范围

| 主张 | 证据级别 | 文件 |
| --- | --- | --- |
| 冻结 I16 已经从单一前缀预测完整图统计 | 直接核查，旧模型和曲线逐位重演 | P247_I16_Reproduction 和 i16_replay_receipt |
| 原 I16 的预测位置由完整边数决定，且 ln_f 条件槽偏移一个位置 | 源码与截断验证直接核查 | P247_I16_Reproduction、原模型 model.py、原 invariant_pilot.py |
| 三类周期计数可按真实前缀严格累计 | 1,152 条逐行连接，96 组合和 480 分类变换 | P247 Invariant Definitions、Transforms |
| 隐状态对边数胜过置乱，但没有超过便宜的部分图基线 | 384 互异开发组成的配对推断 | P250_Composition_Control.csv |
| 该 PFGP 改善最终 CIF、性质、多样性或效率 | 未核查，P248–P250 未启动训练或新生成 | 各阶段 NOT_RUN |
| 周期图统计是该领域首次使用 | 未核查，原论文及 I16/P54 有相关先例 | P250_Literature_Novelty_Audit.md |
""")
    write(F/"P250_Thesis_Second_Contribution.md","""# 第二创新点定位

PFGP 当前不能作为已验证的第二创新点。可以在论文中保留探索性结果。覆盖到因果语义位置后，真实前缀对边数预测提供信息，而显式部分图能解释本轮大部分收益。相对强基线，冻结隐藏状态的新增预测价值不充分。PFGP 端点从未测过，不能写成“PFGP 对生成无效”。

C2 第一创新保留已有证据，D4 保持系统位置。冻结 P246 和之前章节不追溯重判。
""")
    write(F/"P250_GO_STOP_Decision.md",f"""# P250 STOP 当前 PFGP 开发路线

P247 前置门未通过，P248 训练、P249 新生成、P250 正式独立确认均 NOT_RUN。该裁决限当前 P195 隐状态、相位和预注册的预测器，不是训练过的 PFGP 发生阴性生成结果。

{note}

I16 的原始辅助是单前缀到完整图，本轮的可验证区别是在线可选的多个相位与三个合法剩余计数。区别本身通过定义和正确性核查，无法替代相对廉价前缀方法的新增信息。未达到 +5% 门且置信区间未支持，保持已封存。P146 Final 未访问。
""")
    write(F/"P250_README.md",f"""# P247–P250 结论

**STOP，停在 P247。** I16 两臂旧模型和训练曲线逐位复现。新审计完成 1,152 个真实结构、4,608 个合法前缀、384 个互异开发组成的配对预测。I16 已经做过单前缀到完整周期图的辅助学习。从真实前缀提取周期边数有信号，Transformer 隐状态对强对照未建立净收益。

| 开发基线 | P4 对独立周期边预测的 MAE 改善 |
| --- | --- |
| 只用组成 P0 | +12.94% |
| 显式部分图与置乱隐藏状态 P5 | +6.94% |
| 同样的组成、属性、Token 统计和显式部分图 P6 | +2.06%，绝对改善 0.1594 条，95% CI [−0.0674,+0.3904]，Holm p=0.2611 |

预注册要求同时超过 P5 与 P6。三个主标签均未过门。因此没有新 PFGP 训练、生成、独立确认或额外 GPU 调用。GPU 用量 0 GPU·h。没有新证据将该方法定为第二创新点。保留原 I16 不同索引的科学披露和新测试首次失败日志。

- [P247 完整裁决](../{A.name}/P247_GO_STOP_Decision.md)
- [冻结 I16 重演](P250_I16_Reproduction.md) · [不变量定义](P250_Invariant_Definitions.md) · [前缀清单](P250_Prefix_Data_Manifest.csv)
- [实际预测对照](P250_Composition_Control.csv) · [原论文](P250_Literature_Novelty_Audit.md)
- [P250 裁决](P250_GO_STOP_Decision.md) · [计算开销](P250_Compute_Cost_Summary.md) · [SHA256SUMS](SHA256SUMS)
- [预注册](../prereg.md) SHA256 {sha(ROOT/"prereg.md")}
""")
    write(ROOT/"README.md",f"# P247–P250\n\n[P250 完整报告]({F.name}/P250_README.md) · [P247 决策]({A.name}/P247_GO_STOP_Decision.md)")

if __name__=="__main__":
    main()
