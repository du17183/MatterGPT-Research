"""P141 audited corpus, controls and frozen response summaries."""
from collections import Counter, defaultdict
from pathlib import Path
import re

import numpy as np

from p141core import DATA, EXP, MAN, P, ROOT, SUB, V4, composition, csv_rows, gzip_rows, read, sha, table
from stats141 import compare, to_rows

D=SUB[141]


def write(base,n,s):
    (base/n).write_text(s.strip()+"\n")


def pct(x):
    return f"{100*x:.2f}%"


def mdtable(head,rows):
    buf=["| "+" | ".join(head)+" |","| "+" | ".join("---" for _ in head)+" |"]
    buf+=["| "+" | ".join(map(str,r))+" |" for r in rows]
    return "\n".join(buf)


def intro(h,s):
    return f"# {h}\n\n{s}"


def fmt(r,field,dec=3):
    return f"{float(r[field]):.{dec}f}" if r.get(field) else "未报告"


def relative(path):
    return str(Path(path).relative_to(EXP)) if str(path).startswith(str(EXP)+"/") else str(path)


def history():
    named={14:"原生单双条件",17:"Cross-Attention/条件 Gate",18:"Graph Bias",19:"合法集合辅助损失",
           20:"等价视图对比",21:"条件编码和课程",22:"RBF",29:"等价视图、CFG",30:"C2",
           42:"同组成残差",45:"MTP",53:"关系辅助",54:"增量关系",55:"K2 归因",69:"结构解码",
           76:"结构-属性双向",82:"属性响应/大数据",83:"等算力 K2",88:"AdaMTP",97:"PRA-K2",
           98:"PRA",109:"前缀预测漂移",110:"自由完成",111:"D4",116:"独立评价和三 Seed",
           135:"D408/D409/D410"}
    phases={}
    for q in sorted(EXP.iterdir()):
        m=re.match(r"^P(\d+)",q.name)
        if not m or not q.is_dir() or int(m[1])>=141:
            continue
        no=int(m[1])
        files=[]
        for folder in (q,q/"manifests",q/"reports"):
            if not folder.is_dir():continue
            files.extend(p for p in folder.iterdir() if p.is_file() and
                        any(k in p.name.lower() for k in ("decision","registry","ranking","status","outcomes")))
        for f in sorted(files):
            if f.stat().st_size>2_000_000:continue
            text=f.read_text(errors="replace").replace(chr(0),"�")
            key=tuple(k for k in ("K2","PRA","C2","D4","条件","形成能","带隙","DPO","MT","STOP","NO-GO","DRIFT") if k in text)
            if key or no in named:
                phases.setdefault(no,[]).append(dict(phase=no,scope=named.get(no,"历史登记"),path=str(f),sha256=sha(f),
                    hits=" / ".join(key),opening=" ".join(text.splitlines()[:5])[:360]))
    table(D/"Historical_Experiment_Index.csv",(r for group in phases.values() for r in group))
    return phases


def main():
    idx=history()
    ck=read(MAN/"baseline_checkpoints.json")
    manifest=read(DATA/"corpus_receipt.json")
    c=read(DATA/"C_receipt_v2.json")
    smoke=read(MAN/"engineering_gate.json")
    response=read(D/"response_receipt.json")
    shift=list(csv_rows(D/"paired_dual_condition_logits.csv"))
    quality=list(csv_rows(DATA/"baseline_response/all_arm_summary.csv"))
    factorial=list(csv_rows(D/"factorial_free_response.csv"))
    power=list(csv_rows(MAN/"power_planning.csv"))
    final=read(MAN/"holdout_lock.json")
    defs={
      142:((17,21,22,42,76,82,109,135),
           "D408 的两个结构、同组成真实交叉对要求未满足。本轮逐一保留真实晶体，只交换查询条件，使用连续距离定 margin，同训练数据有普通条件对比和固定 margin 两个直接对照。此前 BSP 回归与条件读出不同于此排序。"),
      143:((19,29,45,53,54,55,83,88,97,98,135),
           "P53/P54 的关系预测着重当前片段的关系类别；P83 是固定距离 MTP；PRA 直接改变主端点读出；D407 是采样时惩罚。T02 将完整未来周期边用作训练标签，主头无结构新词表，训练后卸除辅助头。"),
      144:((31,34,69,76,111,116,135),
           "早年 DPO 因供给有限，D409 改变集合上下文但无显著生成增量。本轮不依赖集合项，只用同条件连续目标误差，匹配候选对、普通 DPO、SFT、RWSFT；代理依赖边界显式保留。")
    }
    for no,(seeds,note) in defs.items():
        records=[]
        for stage in seeds:
            candidates=idx.get(stage,[])
            if candidates:
                p=next((x for x in candidates if x["path"].lower().endswith("decision.md")),candidates[0])
                records.append((stage,p["scope"],relative(p["path"]),p["sha256"]))
        write(SUB[no],"Historical_Audit.md",intro("历史可比性核查",note+"\n\n"+mdtable(("历史阶段","任务","出处","SHA256"),records)+
              "\n\n逐条判定、扫描关键字和范围见 [统一索引](../P141_data_and_condition_response/Historical_Experiment_Index.csv)。"))
    sf=[(r["seed"],r["parameters"],r["params"]["num_props"],r["sha256"]) for r in ck["dual"]]
    write(D,"P141_MatterGPT_Architecture_Audit.md",f"""
# P141 · MatterGPT 源码与权重

P14 双条件是有身份的原生模型，8 层/流、两个独立因果流共 16 个 Block，hidden 512、8 个 head、183 token、415 序列位置，条件沿两个独立分支各增加一个位置。源码 `{V4 / "model.py"}:178` 的 `MatterGPT.__init__` 与 `:267` 的 `forward`。仓库示例 ini 的 hidden 256 不是本轮运行配置。

{mdtable(("原训练 Seed","参数","属性输入维数","Checkpoint SHA256"),sf)}

属性顺序由 P14 config 固定为形成能（eV/atom）、PBE 带隙（eV）。默认读 CSV 原数值，无 zscore，也没有可用的缺失位掩码；本地 `scripts/baseline.py` 读取属性列，`dataset.py:58` 组成张量。请求必须给两个有限数。形成能、带隙一同线性投影为属性首槽，晶系为另一分支 7 维浮点 one-hot。组成由强制 SLICES 的原子头部声明和首端点编码，数值条件 stem 中没有单独的组成向量。

两分支融合为 concat→线性→LayerNorm→183 类无偏 linear，切掉首个条件位置后预测下一个 Token。历史 MLE 为 `F.cross_entropy`；本轮对齐真实 Token 与 EOS，padding 用 −100，CPU 上手算同损失逐位通过。训练-only K2 对融合的 h_t 作残差 Block 和共享词表输出。历史 PRA 在 P92 源码 `models92.py` 注入引用读出，不能直接替换 C2 mask。

P116 当前系统沿用 9301–9303 单形成能主干和外部带隙参考。对照源在 [双与单条件锁](../manifests/baseline_checkpoints.json)。CPU 用真实 checkpoint 比较了 Native dense 与本轮 2 维条件打包的 B2 的首生成位置，最大 logits 差 {read(D/'B2_native_dual_equivalence.json')['max_abs_logit_error']:.3g}。C2 位掩码与生成边界文件保持原 SHA，当步分布经 C2→温度→top-k/top-p→独立 tape。
""")
    rows=[]
    for k,v in (("A",manifest["A"]),("B",manifest["B"]),("C",c["counts"]),("T01",manifest["T01"])):
        for f,s in v.items():rows.append((k,f,s["rows"],s["groups"]))
    write(D,"P141_Data_Audit.md",f"""
# P141 · 数据身份、单位与风险

{mdtable(("来源","本轮角色","记录","约化组成组"),rows)}

P26-A 的 {manifest['legacy_A']:,} 条中 {manifest['legacy_A_dual_finite']:,} 条双属性有限且 CIF 内容 SHA 核验通过。逐 DFT task 与修正方法严格闭合为 {manifest['legacy_A_strict']} 条。主 A 采用 P81 单一认证 CDVAE-MP20 发布快照，逐原始 CIF SHA、material_id 和两属性字段比对。排除保护组成 {manifest['A_admission']['PROTECTED_COMPOSITION']} 条以及原有 source reject {manifest['A_admission']['SOURCE_REJECTED']} 条。不同标签口径保存在诊断表，未合并成同一训练属性量。B 逐结构用冻结 C2 重放到 EOS，由训练 corpus 的 canonical 真实序列构成。

C 第一版将 P26 历史监督留出组成也排除出 C，4,160 池无准入。保留原始空审计。经 [前置来源补充](../manifests/C_source_scope_addendum.md)，历史 MLE 代理候选按新组成角色划分并与本轮 P116 诊断、Discovery 和 Final 全部隔离。同池 E3 去重，优先选择一个来源池/组成，检查完整 C2 suffix、同 seed、同条件。冲突候选对 {c['pair_categories']['CONFLICT']:,}，模糊 {c['pair_categories']['AMBIGUOUS']:,}，Pareto {c['pair_categories']['PARETO']:,}，进一步要求 P0 形成能方向支持和误差差。最终没有独立于 ALIGNN 的带隙评价器，因此只报告带隙代理。

Cohort B 即旧 P116 外部可准入、旧正式队列未生成的来源快照。Final {final['n']} 个不同组成，封存 SHA `{final['sha256']}`，无属性预测、未用于参数选择。用户不可见的外部预训练资产未提供完整成员清单，相关泛化断言限定为本轮训练组成与已审计的历史角色。

[来源 SHA](../manifests/corpus_source_sha.csv) · [组隔离](../manifests/disjointness_proof.json) · [P26-A 审计](../data/A_P26_snapshot_identity_audit.csv) · [C 候选审核](../data/C_preference_audit_v2.csv)。
""")
    abc=[]
    for name,pth in (("A","dataset_A_snapshot.jsonl.gz"),("B","dataset_B_events.jsonl.gz"),("C","dataset_C_preferences_v2.jsonl.gz")):
        for r in gzip_rows(DATA/pth):
            abc.append(dict(dataset=name,role=r.get("split",r.get("fold")),composition=r.get("composition",r.get("comp")),
                            record_id=r.get("id",r.get("chosen")),pool_id=r.get("pool_id"),complement=r.get("rejected"),
                            source_identity=r.get("cif_sha",r.get("source_cif_sha",r.get("chosen_sha"))),
                            sequence_sha=r.get("seq_sha"),source_file=pth))
    for role,k in (("Validation_target","validation_targets"),("Discovery","discovery_targets")):
        for r in read(MAN/(k+".json")):
            abc.append(dict(dataset="target",role=role,composition=r["composition"],record_id=r["target_id"],source_identity=r["cif_sha256"],
                            sequence_sha=r["reference_slices_sha256"],source_file=k+".json"))
    table(D/"P141_Data_Split_Manifest.csv",abc)
    vals=defaultdict(list)
    for r in shift:vals[(r["intervention"],r["role"])].append(float(r["mean_TV"]))
    orders=[]
    for v,x in sorted(vals.items()):
        orders.append((*v,len(x),f"{np.mean(x):.6f}"))
    fa=[]
    for lvl in ("RAW","D2","D4"):
        for term in ("E_axis_to_eform_mean","Gap_axis_to_gap_mean","E_axis_to_gap_mean","Gap_axis_to_eform_mean","interaction_eform_mean","interaction_gap_mean"):
            s=np.array([float(x[term]) for x in factorial if x["selection"]==lvl and x.get(term)])
            rng=np.random.default_rng(141145)
            z=s[rng.integers(len(s),size=(20000,len(s)))].mean(1)
            fa.append((lvl,term,len(s),f"{s.mean():+.4f}",str(np.round(np.quantile(z,[.025,.975]),4).tolist()),int((s>0).sum())))
    qw=[(r["arm"],r["selection"],r["slots"],pct(float(r["valid"])),pct(float(r["joint"])),
         fmt(r,"eform_error_MAE"),fmt(r,"gap_error_MAE")) for r in quality]
    write(D,"P141_Condition_Response_Results.md",f"""
# P141 · 真实条件响应

{response['targets']} 份来自历史认证来源的固定组成/晶系序列。每个位置重新计算两个轴各取高低的 4 个条件和中心，按同一 C2 合法支持归一。每个固定位置在观测到相同完整前缀的条件下比较。形成能/带隙目标分别为匹配窗口内的 ±0.35 eV/atom 或 ±0.50 eV 截断。单一结构的全范围相邻条件未有独立可实现性认证，这组仅为机制干预。

{mdtable(("干预","角色","目标簇","平均合法分布 TV"),orders)}

真实自由生成用同一赋值 RNG，六臂各 96，请求包含失败。中心使用原始目标，LL/LH/HL/HH 的命中是相对其自身目标计算。C2 单条件系统只在中心运行，其帶隙参考未输入。

{mdtable(("臂","分母","有效槽数（总）","合理率","联合命中","形成能 MAE","带隙 MAE"),qw)}

配对目标均值模型以高 − 低构成主效应，交互式为 HH−HL−LH+LL。连续属性只使用有限、可读端点，样本选择受到后端可重构性约束，置信区间以组成/目标配对 bootstrap。

{mdtable(("阶段","干预→输出","目标组","均差","95% CI","正向组"),fa)}

完整原始分布与端点 [条件角色](paired_dual_condition_logits.csv) · [串扰逐目标](factorial_free_response.csv) · [所有指标](../data/baseline_response/all_arm_summary.csv)。两项均为 proxy。
""")
    write(D,"P141_Property_Support_Analysis.md",f"""
# P141 · 连续属性数据支持

形成能 / 带隙按原物理单位读取和同时比较，允许带隙真实零值。近邻查询来源于训练组观测属性，保留同组成且同晶系和同元素化学系统且同晶系两档。以形成能 0.35 eV/atom、带隙 0.50 eV 标准化。只保留真实间隔 [1.05,2.60] 且至少一个属性越过容差的同方向中/远对。真实条件始终在同一个结构上保持。这验证局部化学支持，不能据跨化学计量的记录证明完全同组成支持。

获得 {sum(v['rows'] for v in manifest['T01'].values())} 个可用训练/验证/校准查询组。按范围与主轴计数为 `{manifest['T01_support']}`。Train 有 136 个组成组，Validation 与 Calibration 的更有限样本支持真实但较弱。没有将原快照标签解释为新计算 DFT。

[P141 查询记录](../data/T01_queries.jsonl.gz) · [功效](../manifests/power_planning.csv)。以原历史 C2–C0 的成对 SD {float(power[0]['paired_sd']):.4f} 作为粗情景。12 组完全方差时 80% MDE {100*float(power[0]['MDE80']):.1f}pp；方差减四倍对应 SD 系数 0.5，MDE 仍 {100*float(power[1]['MDE80']):.1f}pp。小效应的置信区间宽，需要三独立 Seed 与目标不重叠复验；模拟与实际效应分开。
""")
    d=read(MAN/"disjointness_proof.json")
    write(D,"P141_Target_Benchmark_Protocol.md",f"""
# P141 · 目标与功效合同

历史发现面板按 P116 C2 未筛合理性及形成能、带隙、联合命中选择难度层。一共 50 个组成，12 个诊断验证、38 个发现备选，实际首 12 个固定为 Pilot，共 96 条请求/臂。难度划分使用历史与真值目标，不读取本轮新模型。P140 的饱和目标没有作为唯一面板。每个候选仍保留失败，Raw/D2/D4 分开报。Final {final['n']} 个外部 PBE 参考条件经过源文件 SHA、旧靶标 / 约化组成、CIF/序列重新认证。已审查后历史登记 {d['additional_records_read']} 文件，Final 匹配命中 {len(d['hits'])}，新三 Seed 前需重新核对。P116 时代此数据只进入过几何/数据准入的来源清点，未进入其生成报告。

验证先固定常规 NLL 选档，独立生成 Pilot 用于效应。正式推断单位至少是训练 Seed，组成与推理 tape 是嵌套重复。按照已记录 MDE 选择至 125 个目标/1000 条请求上限，三 Seed 不是 300 独立模型。原先合同优先微小模型的实际 GPU 训练，无需新的大规模 DFT。
""")
    write(D,"P141_Training_Release_Decision.md","""
# P141 · 训练准入

T01 有单一来源的双属性认证快照、局部支持，且 CPU 原生 MLE、排序符号、梯度通过。T02 已有真实 C2 回放、字段槽位配对、因果性和主干梯度，允许比较 MLE、K2、固定跨度与事件场。T03 有 118 个训练组成、36 个验证与校准组成，并核对同 C2 合法 support 和 log2 零差边界。未校准的连续权重仅作定值加权，T03-B6/B7 需更可靠标签再决定。

P14 原生双条件与 P116 单条件系统共用全程评估资产。训练在锁定后于 compute-2 GPU0 开始，全部持卡与停止使用项目台账，旧条件正反例保留。P145 只依据当前 Pilot 两道门放行，不凭 CPU 工程结果。
""")

if __name__=="__main__":main()
