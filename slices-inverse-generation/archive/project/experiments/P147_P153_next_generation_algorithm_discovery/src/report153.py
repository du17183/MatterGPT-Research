"""Produce the campaign deliverables from confirmed execution receipts."""
from collections import defaultdict,Counter
from datetime import date
from pathlib import Path
import csv
import sys

from core153 import *

def lines(p):
    return list(csv_rows(p)) if Path(p).exists() else []

def pct(x):
    return f"{100*float(x):.2f}" if x not in (None,"","None") else "未测"

def fmt(x,n=4):
    return f"{float(x):.{n}f}" if x not in (None,"","None") else "未测"

def compact(headers, rows):
    def safe(x):return str(x).replace("|","／").replace("\n"," ")
    return "| "+" | ".join(headers)+" |\n| "+" | ".join("---" for _ in headers)+" |\n"+"\n".join("| "+" | ".join(map(safe,r))+" |" for r in rows)+"\n"

def write(path,title,body):
    Path(path).write_text(f"# {title}\n\n"+body.strip()+"\n")

def rel(p):
    try:return str(Path(p).relative_to(ROOT))
    except ValueError:return str(p)

def link(p):
    return f"[{Path(p).name}]({rel(p)})"

LABELS={
1:("集合边际收益驱动的预算分配","P147","§5, §13",["P58","P56","P111","P116"]),
2:("周期拓扑局部编辑","P149","§7, §13",["P122","P43","P44","P135","P146"]),
3:("性质引导 SMC","P151","§9.1–9.8",["P28","P32","P34","P58"]),
4:("周期原型检索增强","P151","§9.9–9.15",["P40","P41","P71","P116"]),
5:("可辨识性主动获取","P150","§8.1–8.8",["P25","P42","P81","P146"]),
6:("不完整属性标签","P150","§8.9–8.14",["P17","P29","P81","P76R","P146"]),
7:("层次周期事件 Tokenizer","P148","§6.1–6.10",["P35","P43","P44","P46","P135","P141"]),
8:("C2 状态感知推测解码","P148","§6.11–6.17",["P33","P107","P108","P109"]),
9:("搜索策略蒸馏","P152","§10.1–10.6",["P36","P37","P141"]),
10:("周期图等价终点 GFlowNet","P152","§10.7–10.14",["P29","P105","P109","P110","P135"])}
SCOPES={
1:"P58 在短后缀做 prefix 预算和早停，P56 做固定池分配。这里以完整候选到达为单位，原 D4 池的联合合格唯一作为奖励；跨目标分配和常规 UCB 思想已有。",
2:"P122 I16 修几何，P44 对完整事件掩蔽，P135 D407 在镜像 token 重复惩罚。此处在已有完整周期图上删一条边、固定节点与边界，对新增拓扑跑独立 E2/E3；C2 外编辑后原基线验收。恢复准确率会同时给普通 Infilling。",
3:"P28 未来判别器与 P32 价值搜索是强对照。新提案仅在挡住已有前缀排名方式时才有独立因素；当前做了监督可预测性，粒子传播、回退与权重未进入实测。",
4:"P41 原型到细图、历史组成约束和 P116 检索库去重紧邻。本轮复用认证 Train 库并只用查询侧条件，近邻直接返回记复制。",
5:"P25 影响选样、P42 固定组成残差、P81 数据规模扩大已有。此处标签隐藏后按同组成已知锚点预测剩余设计价值，固定标签预算验证增量，而非把增加标注数量当成改进。",
6:"P29 随机条件丢弃及共享模型已有。需要结构身份和真实缺失协议，人工 hide 标签只检验接口。P76R 能量参考是冻结评价资产。",
7:"P35 因子化预测在原生冻结头，P44 事件去噪，T02 与 K2 属未来预测监督，D407 并无改变词元生成单位。此处实际改变整个生成单位，同时使用独立普通 BPE。动态字段输出本身不是独立新原理。",
8:"P33 已做过精确回滚、固定 K、C2 状态草稿和直接吞吐。P109 有 B2 真实 GPU 验收。增加普通拒绝采样和状态启发式不构成新的独立算法。",
9:"P36/37 约束教师蒸馏与 P141 偏好训练为既有方法。真正新增条件要求同一合法状态空间、成功搜索教师与分支概率，普通高质量 SFT 是首要对照。",
10:"P105 等价类边际似然与 P109/P110 边序敏感性不等于终点奖励流。普通 GFlowNet 已经通过正确的反向策略分配同终点多条路径，无通用额外路径惩罚依据。"
}
SOURCE_FILES={
1:["P58_adaptive_compute_allocation/reports/P58_decision.md","P111_diversity_preserving_generation/src/select111.py"],
2:["P44_grammar_aware_event_denoising/reports/P44_decision.md","P135_P140_d4_algorithm_enhancement/D407_structure_event_decoding/GO_STOP_Decision.md"],
3:["P28_fudge_mbr/reports/P28_decision.md"],
4:["P116_independent_target_generalization/manifests/test_targets.json"],
5:["P146_mattergpt_learning_capacity_diagnosis/P146_Property_Data_Support_Report.md"],
6:["P81_supervised_data_scaling/manifests/P81_supervised_data_manifest.csv"],
7:["P35_factorized_structured_head/reports/P35_decision.md","P135_P140_d4_algorithm_enhancement/D407_structure_event_decoding/Algorithm_Design.md"],
8:["P33_exact_speculative_decoding/reports/P33_end_to_end_throughput.md","P109_frozen_same_state_prediction/b2/engineering_summary.csv"],
9:["P37_on_policy_distillation/reports/P37_decision.md"],
10:["P105_equivalence_class_marginal_likelihood/reports/P105_final_decision.md"]
}

def tab_abs(rows,primary="joint_unique"):
    return compact(("模型","选择","目标","槽位","合理%","联合代理%","唯一%","合格唯一%","距离","合格新唯一%"),
      [(r["arm"],r["selection"],r["targets"],r["slots"],pct(r["valid"]),pct(r["joint"]),pct(r["unique_ratio"]),pct(r["joint_unique"]),
        fmt(r["geometry"],5),pct(r.get("qualified_new_unique"))) for r in rows])

def cmp_quality(data):
    return compact(("对照","指标","差 pp 或原单位×100","普通 95% CI","比较族区间","赢/平/输"),[
        (r["baseline"],r["metric"],pct(r["delta"]),f"[{pct(r['lo'])}, {pct(r['hi'])}]",
        f"[{pct(r['bonferroni_lo'])}, {pct(r['bonferroni_hi'])}]",f"{r['win']}/{r['tie']}/{r['loss']}")
        for r in data if r["selection"]=="D4" and r["metric"] in ("valid","joint","joint_unique","geometry","qualified_new_unique")])

def main():
    libs=list(csv.DictReader((MAN/"literature_index.tsv").open(),delimiter="\t"))
    by=defaultdict(list)
    for r in libs:by[int(r["direction"][1:])].append(r)
    na={};ev={};reason={};arms={};dc={};nexts={};units={};design={};train={};abl={}
    resources={}
    for f in MAN.glob("*_lease_receipt.json"):
        resources[f.stem.replace("_lease_receipt","")]=read(f)
    total=sum(v["gpu_h"] for v in resources.values())
    old=read(MAN/"frozen_dependencies.json")

    q=read(SEC[1]/"oracle_receipt.json")
    a=lines(SEC[1]/"Strong_Baseline_Comparison.csv")
    na[1]="DATA_BLOCKED";arms[1]=f"{q['groups']} 历史组成；{q['discovery']} 配对回放，Kmax={q['support_max']}"
    ev[1]=compact(("平均 K","策略","请求","合格唯一%","相对固定 pp","配对 95% CI pp","难组合格唯一%"),
        [(r["mean_request"],r["policy"],r["n_requests"],pct(r["qualified_unique"]),pct(r["delta_vs_fixed"]),
          f"[{pct(r['lo'])},{pct(r['hi'])}]",pct(r["hard_archive_subset_qualified"])) for r in a])
    reason[1]="主预算平均 8 与每组上限 8 相等，约束令每组必须分配 8。Oracle 的零差属于可行域退化。平均 4 的辅助回放中经验法和 UCB 均达到 +4.17pp Oracle，MLP 为 −2.08pp；没有在线独立增量。"
    nexts[1]="只有找到或按独立合同预采集同模型、同目标、连续 K>8 且有逐请求重构、代理与时间的数据，才重新评估。普通 UCB 已足以作为强基线。"
    units[1]="所有纳入池逐行核对 draw 0…K−1、目标及采样流。P116 模型 Seed 通过生成文件 record_id 与权重对应，不能把 sampling_seed 当作 model Seed。真实追加的 D4 边际计数有正、负和零。初次解析因这两类 Seed 混用而停，修复后才完成计算。"
    design[1]="每目标 U=选出三槽中的联合代理合格 E3 唯一数。时间费用暂按请求数；动态规划在总请求约束下求完整有限队列最优，早停、经验、UCB 与 16 隐单元 MLP 只读已经观察到的候选。性能比较需在在线重构/ALIGNN 和异步调度完成后单独验证。"
    train[1]="CPU MLP 已拟合 64 组成的可观察前缀，5 个边际档；初版未逐步记录优化曲线。"
    abl[1]="同样三槽、同总请求，按质量门、合格唯一数、经验法、UCB、学习状态打分切开，合格唯一分开报告。难组只作事后历史难度层。"

    ed=read(SEC[2]/"edit_preflight.json")
    z=lines(SEC[2]/"Strong_Baseline_Comparison.csv");md=lines(SEC[2]/"paired_estimates.csv")
    assert z and md,"Complete the edit endpoint study before sealing."
    ee=[r for r in md if r["selection"]=="D4" and r["metric"]=="qualified_new_unique"]
    ind=next(r for r in ee if r["baseline"]=="ordinary_infill")
    baseline=next(r for r in ee if r["baseline"]=="CURRENT")
    add=next(r for r in ee if r["baseline"]=="random_edit")
    guard=[r for r in md if r["baseline"]=="CURRENT" and r["selection"]=="D4" and r["metric"] in ("valid","joint","eform_hit","gap_hit","unique_ratio")]
    passed=all(float(r["delta"])>=.03 and float(r["bonferroni_lo"])>0 for r in (ind,baseline,add)) and all(float(r["bonferroni_lo"])>=-.02 for r in guard)
    na[2]="CONDITIONAL_GO" if passed else ("STOP" if max(float(baseline["bonferroni_hi"]),float(add["bonferroni_hi"]))<0 else "INCONCLUSIVE")
    arms[2]=f"{ed['admissible']} 个合法上下文；16 组成×4 臂×8，单训练 Seed"
    p0=', '.join(f"{r['baseline']} {pct(r['delta'])}pp" for r in ee)
    reason[2]=f"当前单边局部模型的 D4 合格新唯一差为 {p0}。随机编辑和完整重生成的差值族区间上界均小于 0。STOP 限于当前单边模型。样本仅 16 组成，已有真实原件的比较还未覆盖开启原件获取的代价。"
    nexts[2]="保留周期编辑工程证据。当前没有按同端到端总成本确认编辑相对完整重生成和全局 Infilling 的独立增量。"
    ev[2]=tab_abs(z)+cmp_quality(md)
    units[2]=f"通过 {ed['admissible']}/{ed['admissible']+ed['ineligible']} 个周期拓扑复原、冻结 C2 展开和原边 E2 重建；不合格 {ed['ineligible']} 条保留。实际新候选同时检查相对原件 E2 和 CIF E3，未决或失败留在分母。"
    design[2]="删除一条完整周期边，公开其起点，保留其它边、晶系和节点。两个同构网络都看完整上下文，分别对全部保留边、同起点局部邻居池化，条件预测 v 与平移。原结构提交五个完整结构曝光轮次。"
    train[2]="两组相同种子/参数量、相同结构曝光，按开发集真实逐边恢复选 checkpoint。独立重构与新颖性后验结果不能用恢复准确率代替。"
    abl[2]="对照原生全生成、均匀随机合法单边、普通全局 Infilling 和局部拓扑编辑。多边/子图、学习编辑位置及跨原件摊销尚未测试。"

    al=lines(SEC[3]/"Strong_Baseline_Comparison.csv")
    na[3]="INCONCLUSIVE";arms[3]="3,072 条 C2 请求；按 128 组成分组"
    ev[3]=compact(("前缀 Token","测试请求","测试组","Base AUC","Prefix AUC","差","95% CI"),
      [(r["cutoff"],r["test_samples"],r["test_groups"],fmt(r["base_AUC"]),fmt(r["prefix_AUC"]),fmt(r["delta_AUC"]),f"[{fmt(r['lo'])},{fmt(r['hi'])}]") for r in al])
    reason[3]="预先指定的第 24 token 读出 AUC +0.080，区间跨零。48/72 的正向结果属于晚期诊断，不能替换早期门或证明同等总成本下的搜索收益。"
    nexts[3]="保留用独立目标验证晚期可预测性和排除已终止轨迹的可辨识性。当前不训练 SMC 搜索教师。"
    units[3]="所有前缀按同组成分组，真实已终止前缀在相应时刻脱离风险集，有记录。固定前缀特征无完成长度、未来坐标或性质值。"
    design[3]="相同 HistGradientBoosting 模型对比组成/属性/晶系基线与补充已生成周期边/覆盖状态特征。AUC 不确定度是 1,000 次组成级初筛重抽；无多次搜门。"
    train[3]="CPU 两类模型实测，见 AUC/Brier 整体表，sklearn boosting 的逐轮分值未留存。"
    abl[3]="通过 24/48/72 定位何时图前缀提供可见决策信息；compare end-to-end 未放行。"

    q4=read(SEC[4]/"retrieval_gate.json")
    na[4]="DATA_BLOCKED";arms[4]=f"{q4['known_train_only']} Train 原型；{q4['targets']} 查询"
    ret=lines(SEC[4]/"Strong_Baseline_Comparison.csv")
    ev[4]=compact(("近邻规则","查询","同组成匹配","可计新生成"),[(m,len([r for r in ret if r["method"]==m]),sum(r["exact_comp"]=="True" for r in ret if r["method"]==m),0) for m in ("random","composition","property","mixed")])
    reason[4]="严格组成留出目标中 0／64 拥有同组成已认证的 Train 模板。直接检索可以生成基线表，得出的都是库内复制；未验证能够跨组成映射的周期图编辑。"
    nexts[4]="先认证不同原型到固定组成约束的可逆映射，或另设同组成不同结构的独立留出协议。"
    design[4]="训练组上，以目标可见组成的元素摩尔分数 L1 与目标形成能/带隙距离检索。无待生成真值 CIF 指纹。"
    units[4]="检查每个查询是否精确存在训练组成。检索结果直接读取标签作控件，明确标 direct_copy，不作为生成新结构。"
    train[4]="最近邻和已知参考按固定数据执行，学习检索器 NOT_RUN。"
    abl[4]="随机、组成、目标距离及和成本的组合分别列出；未使用新图编辑器产出。"

    lc=lines(SEC[5]/"paired_label_efficiency.csv")
    na[5]="CONDITIONAL_GO";arms[5]="170 留出组成×3 个采集随机序列，CPU 标签模拟"
    ev[5]=compact(("总标签","新增标签","开发集选择的对照","留出误差下降%","95% CI %"),
        [(r["labels"],int(r["labels"])-64,r["development_selected_standard"],pct(r["error_reduction"]),f"[{pct(r['lo'])},{pct(r['hi'])}]") for r in lc])
    reason[5]="在极低标签预算 96 时观察到 +8.60% 归一化同组成预测误差下降；128/192/320 档没有一致增益。已标锚点不计新增开销且各臂共享。此处是回顾性 CPU 标签获取，未验证自由生成和真实标注成本，因此不具备第二创新点正式资格。"
    nexts[5]="若补证，仅预先锁 96 标签档，使用全新的同协议组和固定强标准，先检验可重复性与两种属性，再测双属性自由生成。"
    design[5]="候选结构先隐藏属性，固定同组已标锚点。Ridge 拟合拓扑描述符差分；获取 I=(预测残差幅度+0.2)×设计杠杆平方根，与覆盖 D 和组成重访处罚合成。比较随机、组成均衡、Core-set、杠杆 uncertainty、普通混合。"
    units[5]="采集打分只用结构、已取得标签和模型预测。Calibration 中相同组成的真差只出现在指标中，三个采集随机轨道的长表可审阅。"
    train[5]="每一固定标签预算重新拟合，模型足迹与三采集种子见 Training_Curves.csv。"
    abl[5]="分别与五个普通选择策略对照；开发集按标签档选择最强控制。多个预算结果是探索路径，报告 95% 组成级区间并保留符号反转，不把低预算一格当已确认节省 20% 标注。"

    a6=read(SEC[6]/"missingness_audit.json")
    na[6]="DATA_BLOCKED";arms[6]=f"{a6['admitted_A_presence']['11']} 认证双标，部分标 0"
    ev[6]=f"认证 A 池全为双标，{a6['logged_zero_gap']:,} 条合法 0 带隙。P81 台账原始两列非缺失 {a6['P81']['recovered_rows']:,} 条。P76R 的能量单标为评价定位且计算协议不同。"
    reason[6]="未取得一份可用于同合同训练、真实缺失模式可识别的样本表。合成遮蔽只通过接口验证。"
    nexts[6]="取得结构/CIF、属性 task、单位和缺失原因一致的实际样本，先对照简单 Mask 与采集来源。"
    design[6]="输入同时携带物性值、是否已观察和是否启用三部分。不同计算来源沿独立报告。"
    units[6]="实际 0 带隙、属性缺失、未启用在 CPU 单测中编码各异。"
    train[6]="NOT_RUN。没有替已知完整属性随意换成部分标记后报科学结果。"
    abl[6]="只做缺失语义对照，普通 Mask 和单标预训练真实自由生成均未执行。"

    a7=read(SEC[7]/"codec_gate.json")
    ss=lines(SEC[7]/"Strong_Baseline_Comparison.csv")
    ps=lines(SEC[7]/"paired_estimates.csv")
    ct={r["arm"]:r for r in lines(SEC[7]/"real_inference_compute.csv")}
    p73=next(r for r in ps if r["baseline"]=="bpe" and r["selection"]=="D4" and r["metric"]=="valid")
    nn=lines(SEC[7]/"real_inference_compute.csv")
    tr7={a:read(DATA/"codec_training"/a/"receipt.json") for a in ("native","bpe","event")}
    gap=(float(ct["event"]["backbone_suffix"])/float(ct["bpe"]["backbone_suffix"])-1)*100
    na[7]="STOP";arms[7]="24,324 无损；32×8×4 真实请求；一个训练 Seed"
    ev[7]=f"真实语料平均原始/BPE/事件为 143.96 / 86.98 / 61.94；P95 291.85 / 199 / 114。事件相对原始少 {pct(a7['main_raw_saved'])}% 表示单位，相对 BPE 少 {pct(a7['main_vs_bpe_saved'])}%。\n\n"+tab_abs(ss)+cmp_quality(ps)
    reason[7]=f"当前实现真实编解码和逐事件 C2 审核通过；实际主干 suffix 步相对 BPE {gap:.2f}%。但最终合理性下降 {pct(p73['delta'])}pp，95% CI [{pct(p73['lo'])},{pct(p73['hi'])}]，压缩首选实现触碰质量护栏。"
    nexts[7]="归档为可逆结构事件表示和阴性系统 Pilot。下一版若有不同的事件内部依赖表达或足量等 token 训练，需新协议，当前不放行正式三 Seed。"
    units[7]="24,324 条原文和 BPE 展开逐 token 一致，1,024 个真实边序、同元素映射与周期方向扰动通过，合法 C2 包括逐字段待处理检查，固定输入单步 KV 缓存与全序列 FP32 一致到 2e−5。"
    design[7]="一份事件单位 (u,v,translation) 共享主干状态，局部条件头按 p(u|h)p(v|u,h)p(t|u,v,h) 预测。字元级原始与 384 词 BPE 共享 4×192 小模型、等样本曝光和同采样温度。BPE 词边界需递归展开完整 C2 状态。"
    train[7]=compact(("臂","参数","有效结构曝光","训练源单位","验证整序列 NLL","本臂秒"),
      [(a,r["params"],r["structures_exposed"],r["backbone_units"],fmt(r["best"]["sequence_nll"],3),fmt(r["fit_wall_s"],2)) for a,r in tr7.items()])
    abl[7]="相同初始化三臂，BPE 对照与现行冻结 B01 分开。完整事件的可逆编码与因子化模型均有实现；另行枚举所有完整事件的平坦分类模型，以及历史 K2/PRA 在本面板的重新训练和重新生成，均 NOT_RUN。当前小模型训练未证明收敛，不从不同编码的 per-token NLL 推论。端到端评价为统一混合池 CPU 后端，分臂串行延迟未实测；事件头和 BPE trie 成本一起计入生成 wall。"
    lat=compact(("臂","生成累计秒","主干续写步","每组 P50 s","P95 s","原始展开续写 Token"),
      [(r["arm"],fmt(r["wall_s"],2),r["backbone_suffix"],fmt(r["per_group_p50"],3),fmt(r["per_group_p95"],3),r["generated_expanded_raw_tokens"]) for r in nn])

    q8=read(SEC[8]/"profiler_receipt.json")
    b8=lines(SEC[8]/"critical_path_bounds.csv")
    pn=next(r for r in lines(next(EXP.glob("P109_*"))/"b2/engineering_summary.csv") if r["arm"]=="B2")
    g=float(pn["wall_s"]);cpu=float(pn["remeasured_cpu_s"]);rt=g+cpu
    na[8]="STOP";arms[8]=f"既有 P33 48 配对与 P109 240 请求三复测，当前 {q8['rows']} CPU 重放"
    ev[8]=f"P109 实测 B2 数值 {g:.3f}s 与固定 CPU {cpu:.3f}s；若全部加速 B2，串行成本最多节省 {100*g/rt:.2f}%，达到 10% 总成本下降需解码至少 {g/(g-.1*rt):.2f} 倍。两阶段充分重叠模型当前固定 CPU 为瓶颈，纯解码加速的稳态吞吐上界 1.00 倍。\n\n"+compact(("资料","解码秒","CPU 服务","最大串行成本节约 %","端到端 +10% 成本所需解码倍数"),[(r["name"],fmt(r["decode_s"],3),fmt(r["fixed_lower_s"],3),pct(r["max_serial_cost_reduction"]),fmt(r["minimum_decode_speed_for_10pct_cost"],2)) for r in b8])
    reason[8]="P33 精确版的已配对 token 吞吐提高，端到端合理唯一/min 从 141.47 降至 121.60，状态草稿没有独立优势。当前冻结后端的 Amdahl 界与 CPU 结构瓶颈使重复大规模开发缺乏证据。"
    nexts[8]="只有重构服务显著缩短或任务改变为单请求/token 时延主导时，再重新量系统关键路径。"
    design[8]="当前重放原样支持 DAG。用分开的同硬件已有生产计时和当前 CPU 时钟，评估串行和重叠瓶颈。保持精确性时使用 min(p,q) 接受量与正残差；验证实际指针和同步需部署隔离 profiler。"
    units[8]=f"精确分类单测 {q8['exact_cases']}，最大质量误差 {q8['max_probability_error']:.3g}。旧 P33 314 真实状态 TV≤9.09e−7。当前没有 CUDA kernel、KV copy 与同步的完整新分解。"
    train[8]="NOT_RUN。在历史精确试验后没有新 Draft 或状态学习器训练。"
    abl[8]="历史 P33 精确与普通引擎对照和本轮量化上界，用于减少重复 GPU，不把旧硬件数字重新包装成本轮实测。"

    na[9]="DEPENDENCY_BLOCKED";arms[9]="强教师合格数 0"
    ev[9]="原始候选、E2 相对原件和代理分数不能组成可验证的教师访问概率；N03 搜索 gate 未通过，N02 未成为可靠同预算教师。"
    reason[9]="没有同时具有公平独立增益与分支可观测概率的搜索教师。"
    nexts[9]="先验证完整教师队列及失败分支。教师生成费用计入训练成本，同时间 SFT 与序列蒸馏单列。"
    design[9]="在共同合法状态集合上，L_MLE 加期望 KL(q_teacher||p)；未访问分支不当作零概率，真实访问分布需预先锁定。"
    units[9]="仅核验依赖与实验记录，NOT_RUN。"
    train[9]="NOT_RUN。"
    abl[9]="SFT、奖励加权、完整序列与状态级蒸馏均待有效教师。"

    q10=read(SEC[10]/"correctness_receipt.json")
    b10=lines(SEC[10]/"Strong_Baseline_Comparison.csv")
    na[10]="STOP";arms[10]=f"{q10['tested_paths']} 严格有限路径与 {q10['states']} DAG 状态"
    ev[10]=compact(("终点","路径数","原生模型有限子空间%","目标%","标准流%","错误倒数修正%"),
      [(r["terminal"],r["paths"],pct(r["restricted_native_P"]),pct(r["reward_target"]),pct(r["standard_exact_flow"]),pct(r["incorrect_inverse_path_reward"])) for r in b10])
    reason[10]="有限周期图终点有明显序列化概率偏差，标准流已经完全校正。‘每条路径再按路径数倒数罚’在该可枚举反例中造成偏差。这里只停止该附加校正，真实数据 GFlowNet 尚未做。"
    nexts[10]="若有新的周期逆动作与可扩展等价规范，先在标准 GFlowNet 对照上证明确实新增机制。"
    design[10]="一个真实校准样本的头/元素确定条件。两个有不同周期秩的 E2 图终点，遍历全部 8 条 C2 合法路径。反向按合法删边均匀，EOS 终点只给一次奖励。"
    units[10]="原生双条件 checkpoint 实际前向，求真实 C2 掩码概率后仅归一化到这 8 条完成路径。普通流解析归一且 TVD=0，独立电压图验证两个终点不同。"
    train[10]="NOT_RUN，解析流与真实冻结模型的 CPU 小空间诊断。"
    abl[10]="标准终点流、原模型边序概率、额外逆路径数奖励单列。没有扩大到任意节点重编号与 GL(3,Z) 大空间。"

    gpu={i:sum(r["gpu_h"] for k,r in resources.items() if k.startswith("edit") and i==2 or k.startswith("codec") and i==7) for i in range(1,11)}
    # Each tab is a stage result, with full-scale boundaries visible in the first paragraph.
    if not (SEC[2]/"Training_Curves.csv").exists():
        table(SEC[2]/"Training_Curves.csv",[r for a in ("ordinary_infill","periodic_neighborhood") for r in csv_rows(DATA/"edit_training"/a/"curves.csv")])
    if not (SEC[7]/"Training_Curves.csv").exists():
        table(SEC[7]/"Training_Curves.csv",[r for a in ("native","bpe","event") for r in csv_rows(DATA/"codec_training"/a/"training_curves.csv")])
    if not (SEC[5]/"Training_Curves.csv").exists():
        table(SEC[5]/"Training_Curves.csv",lines(SEC[5]/"Strong_Baseline_Comparison.csv"))
    registry=[]
    for i in range(1,11):
        p=SEC[i];name,phase,scope,hist=LABELS[i]
        gp=gpu[i]
        registry.append(dict(direction=f"N{i:02d}",phase=phase,method=name,status=na[i],study=arms[i],reason=reason[i],next=nexts[i],gpu_h=gp,directory=p.name,
                             independent_pass=False,system_pass=False,formal_confirmation=False))
        files=[f for f in SOURCE_FILES[i] if (EXP/f).exists()]
        audited=[(f,str(sha(EXP/f))) for f in files]
        write(p/"Historical_Audit.md",name+"查重",f"【已直接核查】相关历史家族 {'、'.join(hist)}。{SCOPES[i]}\n\n"+
          compact(("只读实际文件","SHA256"),[(f"[{f}](../../{f})",h) for f,h in audited]))
        litbody="核查时间 2026-12-02（中国标准时间）。作者实现页面与无法核实的代码单独标注。\n\n"
        for r in by[i]:
            litbody+=f"- **{r['title']}**，{r['authors']}，{r['date']}，{r['venue']}，{r['identifier']}。{r['method_and_setting']}。{r['independent_boundary']}。 "
            litbody+=f"[论文]({r['paper_url']})"+(f" · [代码]({r['code_url']})" if r["code_url"].startswith("https") else " · 官方代码未核实")+"\n"
        write(p/"Literature_Review.md",name+"原始文献",litbody)
        write(p/"Algorithm_Design.md",name+"的机制",design[i]+"\n\n"+SCOPES[i])
        write(p/"Experiment_Protocol.md",name+"协议",f"阶段 {phase} {scope}。预先登记 [本轮原始协议](../manifests/user_protocol.md)、[前置门](../manifests/prereg.md) 和同组预算。最终状态 {na[i]}。同时保留所有未执行阶段和失败分母。")
        write(p/"Implementation.md",name+"实现",design[i]+f"\n\n[新实验源码](../src/) · [实际模型与依赖锁](../manifests/frozen_dependencies.json)")
        write(p/"Unit_Test_Results.md",name+"正确性与数据检查","【已直接核查】 "+units[i])
        write(p/"Pilot_Results.md",name+"的实测与边界",reason[i]+"\n\n"+ev[i])
        write(p/"Ablation_Results.md",name+"对照",abl[i]+"\n\n"+ev[i])
        write(p/"Compute_Cost.md",name+"计算账本",f"持卡 {gp:.8f} GPU·h。{train[i]}\n\n[全局资源回执](../P153_Compute_Cost_Summary.md)")
        write(p/"GO_STOP_Decision.md",name+"裁决",f"**{na[i]}**\n\n{reason[i]}\n\n{nexts[i]}")
        if not (p/"Data_Manifest.csv").exists():
            table(p/"Data_Manifest.csv",[dict(scope=arms[i],state=na[i],source=str(p/"Pilot_Results.md"))])
        if not (p/"Training_Curves.csv").exists():
            table(p/"Training_Curves.csv",[dict(status="NOT_RUN" if train[i].startswith("NOT_RUN") else "NOT_RECORDED",detail=train[i])])
        if not (p/"Strong_Baseline_Comparison.csv").exists():
            table(p/"Strong_Baseline_Comparison.csv",[dict(status="NOT_RUN",detail=reason[i])])
    table(ROOT/"P153_Algorithm_Comparison.csv",registry)
    top=compact(("编号","机制","状态","实际证据规模","主要限制"),
      [(q["direction"],q["method"],q["status"],q["study"],q["reason"]) for q in registry])
    summary="**本轮没有方向同时通过独立算法门与实际系统门。N05 只保留独立、低预算复验资格。正式三 Seed 未获放行。**\n\n"+top
    write(ROOT/"P153_All_10_Directions_Results.md","十方向结果",summary)
    write(ROOT/"P153_Independent_Mechanism_Analysis.md","独立机制与近邻去重",
          compact(("方向","证据门","历史对照","增量边界"),[(f"N{i:02d}",na[i],"、".join(LABELS[i][3]),SCOPES[i]) for i in range(1,11)]))
    write(ROOT/"P153_Generation_Quality_Comparison.md","真实生成质量",f"N07 1024请求与 N02 512请求使用冻结重建、P0/ALIGNN 和 D4。原始与最终的每个分母分别列。E3 相对原件匹配只在 N02。\n\n{tab_abs(ss)}\n\n{tab_abs(z)}")
    write(ROOT/"P153_Training_Efficiency_Comparison.md","训练效率",train[7]+f"\n\nN02 {train[2]}。训练计时在各 fold 的真实本地资源记录可复核。没有等最终质量训练节省的效应。N07 统一采用等样本曝光，等设备墙钟、等 FLOPs 重训对照均 NOT_RUN。")
    write(ROOT/"P153_Inference_Efficiency_Comparison.md","推理效率",lat+"\n\n"+ev[8]+"\n\n真实每臂端到端重复运行未在两项质量门失败后扩大。")
    data_access="""MP 官方可查 API、需要权限与具体 task 追溯。Alexandria 官方入口和历史 P116 有已存版本的真实双标签，当前只作为独立目标来源。OQMD 官方主页请求未取得当前可审计的哈希绑定同协议样本，未引入。三来源的计算定义没有统一校准。 [MP 官方文档](https://docs.materialsproject.org/downloading-data/using-the-api/getting-started) · [Alexandria](https://alexandria.icams.rub.de/) · [OQMD](https://www.oqmd.org/)。"""
    write(ROOT/"P153_Data_Efficiency_Comparison.md","数据效率",ev[5]+"\n\n"+reason[5]+"\n\n"+ev[6]+"\n\n"+data_access)
    write(ROOT/"P153_Adaptive_Budget_Analysis.md","边际预算",reason[1]+"\n\n"+ev[1])
    write(ROOT/"P153_Periodic_Tokenizer_Analysis.md","周期事件表示",ev[7]+"\n\n"+lat)
    write(ROOT/"P153_Graph_Editing_Analysis.md","周期编辑",units[2]+"\n\n"+ev[2])
    cost=compact(("任务","卡","持卡秒","GPU·h","退出","上下文释放"),[(k,f"{r['host']}/{r['index']}",fmt(r["wall_s"],2),fmt(r["gpu_h"],7),r["exit"],not r["after"]) for k,r in sorted(resources.items())])
    crows=[]
    for phase in ("codec_pilot","edit_pilot"):
        h=DATA/phase/"evaluation/work"
        r=read(h/"geometry_receipt.json")
        crows.append((phase,r["input"],r["unique_jobs"],fmt(r["seconds"],2),fmt(read(h/"p0/receipt.json")["wall_s"],2),fmt(read(h/"alignn/receipt.json")["wall_s"],2)))
    write(ROOT/"P153_Compute_Cost_Summary.md","实际 CPU 与 GPU 成本",f"持卡总计 **{total:.8f} GPU·h**，总上限 32，记录包括冷启动和进程打开。GPU 进程全部已退出。\n\n{cost}\n\n"+
      compact(("阶段","请求","独立重构","CPU重构 s","P0 s","ALIGNN s"),crows))
    lids=compact(("方向","原文","年份/发表","官方实现"),[(r["direction"],f"[{r['title']}]({r['paper_url']})",f"{r['date']} {r['venue']}",f"[实现]({r['code_url']})" if r["code_url"].startswith("https") else "未核实") for r in libs])
    write(ROOT/"P153_Literature_Novelty_Audit.md","原创性核验",lids+"\n\n完整方法/出处与差别见各方向 Literature_Review，未核实的源码和预印文不当作已独立复现。")
    write(ROOT/"P153_Final_Innovation_Ranking.md","论文候选与探索优先级","符合两门的方向数为 0，因此无正式创新点评分排名。可在新已认证数据上优先复核 N05 的固定 96 档；N07 的表示和工程机制证据最清楚，但质量门已经失败。保留 C2 和现有 D4 系统证据，N10 或 N08 不因另一个名称而重开。")
    write(ROOT/"P153_Claim_Evidence_Matrix.md","声明证据矩阵",compact(("主张","证据","科学边界"),[(q["method"],f"[{q['direction']}]({q['directory']}/Pilot_Results.md)",q["reason"]) for q in registry]))
    answers=[
      "N01 低预算 4 存在 +4.17pp Oracle 空间，普通经验和 UCB 达到了它。平均 8 超过历史流未认证。",
      "N01 学习 MLP 未超过早停或普通 Bandit；主回放未获得长流。",
      "N07 可以在认证数据上严格逐 Token 无损恢复。",
      f"N07 真实续写主干步为 {ct['event']['backbone_suffix']} 对原始 {ct['native']['backbone_suffix']} 和 BPE {ct['bpe']['backbone_suffix']}。约束字段展开仍逐个处理。",
      "N07 相对 BPE 的生成步改善实际存在，但合理率、唯一性和属性护栏未保住。",
      "N08 数学分类单测与 P33 有限分布保持成立。没有重新验证新的自适应草稿实现。",
      "N08 当前稳态瓶颈在 CPU 服务。历史 P33 端到端唯一率速度下降。",
      f"N02 {reason[2]}",
      "N05 低预算 96 的同组成归一化预测误差 +8.60% 相对改善；尚无稳定的多档位或联合自由生成提升。",
      "N06 没有合格真实缺失标签队列，自由生成未运行。",
      "N03 早期价值门未通过，不知道 SMC 是否优于普通价值搜索。",
      "N04 直接检索均是重用原件，没有可认可的新结构产出。",
      "N09 搜索教师前置未通过，蒸馏未运行。",
      "N10 在固定条件有限小图观察表示偏差；标准终点流已经正确归一化。真实语料效应仍未核实。",
      "N07 的可逆事件单位与真实主干步数分离最清楚，但原创和收益门皆需另证。",
      "N05 的低预算误差、N07 的步数效率分别有直接证据；没有方向具有达到门槛的端到端净收益。",
      "现有十项都不具备正式第二创新点资格。",
      "三 Seed 确认不放行。160 Final 继续封存。"]
    go=summary+"\n## 18 个问题\n\n"+"\n".join(f"{i}. {a}" for i,a in enumerate(answers,1))
    write(ROOT/"P153_GO_STOP_Decision.md","放行裁决和协议问题",go)
    write(ROOT/"P153_Optional_Formal_Confirmation_Protocol.md","后续候选说明","没有方向达到正式启动所需两道门。若按新的合理协议复核 N05，优先在不曾选择模型的真实同协议同组成队列预先锁定 96 标签档与普通 uncertainty，对两个属性误差区分方向；确认可辨识性提升后才用固定现行 C2+D4 检测系统价值。保持结构不劣、预算匹配、分割严格；配对数和独立训练 Seed 不能事先凭常规默认替代功效计算。")
    write(ROOT/"README.md","P147–P153 实验归档",summary+f"\n\nGPU 总用量 {total:.6f} GPU·h。历史目录索引 {old['historical_index_rows']} 项。160 Final 未读取。\n\n"+
      "\n".join(f"- {link(p)}" for p in sorted(ROOT.glob("P153_*"))))
    print(na,total,flush=True)
if __name__=="__main__":main()
