"""Compose the thesis evidence from frozen result receipts and explicitly named historical reports."""
import csv
import json
from pathlib import Path

H=Path(__file__).resolve().parents[1]
E=H.parent
dirs={
    "P15":E.parent/"p15_20261122",
    "P16":E/"P16_constraint_validation",
    "P30":E/"P30_constrained_curriculum",
    "P109":E/"P109_frozen_same_state_prediction",
    "P110":E/"P110_paired_free_completion",
    "P111":E/"P111_diversity_preserving_generation",
    "P112":E/"P112_algorithm_combination_reva_audit",
    "P113":E/"P113_pra_k2_d4_triple_combination",
    "P114":E/"P114_c2_k2_incremental_benefit",
    "P115":E/"P115_c2_d4_integrated_validation",
    "P116":E/"P116_independent_target_generalization",
    "P117":E/"P117_independent_physical_quality",
    "P118":E/"P118_ablation_complexity",
}

def w(n,s):
    (H/f"P119_{n}.md").write_text(s.strip()+"\n")

def data(i,p):
    return json.loads((dirs[i]/p).read_text())

def src(i,p):
    f=dirs[i]/p
    assert f.is_file(),str(f)
    return f

def link(i,p,text=None):
    f=src(i,p)
    return f"[{text or f.stem}]({f})"

def row118():
    return link("P118","P118_D4_Ablation_Audit.md"),link("P118","P118_C2_Ablation_Audit.md")

def registry():
    notes=[
      ("P15","三任务冻结早期权重","固定任务目标；重放 900 历史请求；60/臂 Pilot","P14/15 后端，代理与复验混不汇总","396 缺节点覆盖；17/24/50/53 合理结构"),
      ("P16","三任务×训练 42/43/44","每臂 300、六臂；配对采样 seed","旧 P14 重构，失败留请求分母；任务×种子分层 bootstrap","C0=101/300，C2=244/300；串行吞吐门未过"),
      ("P30","A：同 P14 九检查点；B：另外课程权重","A 每臂 300，独立配对 RNG，首 EOS 回读；B 不合并","A 的 24-worker 实测吞吐；固定旧几何与代理；确认队列分开","A C0 83/300 vs C2 247/300；早期多样性护栏未通过"),
      ("P111","单个冻结 MLE，多推理流","160 不同组成，3 流；K8、R3，1,440 输出槽/臂","P96、P0 NequIP-OAM-L、ALIGNN E/G；E3 与结构指纹；目标 bootstrap","同池选择首次通过；验证集调 D3，正式集不调"),
      ("P112","兼容性与 PRA/K2 旧/冻结模型","固定组成同预算交叉应用，REVA 另立训练/生成","按目标／权重配对；沿用外部代理和结构规则","D4 在 PRA 池通过；REVA 未过独立自由生成准入"),
      ("P113","MLE/PRA-MLE/K2/PRA-K2 各 3 训练 seed","104 固定组成；均 C2；K8/R3；9984 候选端点","同 P111 的冻结评价；目标和训练 seed 区间分报","D4 在三者组合保持收益；无正三阶交互证据"),
      ("P114","复用 P113 同一模型、同一 seed","同 C2、等训练更新和主标签；零新增生成","代理、E3 及端点重算；不当作等训练时钟","K2 未筛池合理 +2.32 pp；最终收益未确认"),
      ("P115","P113 冻结 MLE，step 2000，9301–9303","104 历史固定组成，K8/R3；2496 候选/解码，各臂 936 槽","P96/P0/ALIGNN；B2 FP32；同请求配对，目标 bootstrap，质量同时区间","整系统通过；历史 C2 池复用，C0 补齐；没有正交互证据"),
      ("P116","与 P115 同权重","Alexandria A/B；32 Pilot、128 封存正式目标，K8/R3","同 P115 合同；与训练 seed 区间分开；A/B 单列","正式判定见结果；独立目标不等于独立模型/元素"),
      ("P117","仅冻结果 CIF，CPU MatterSim5M","同组成同目标 D2/D4，另分层诊断","独立势、固定 FIRE/cell 与匹配；小样本配对；DFT 单独申请条件","未运行新生成；物理结论与代理结论分列"),
      ("P118","只读冻结候选池","C2 历史对应；D4 K8/R1–4 同池","目标配对 bootstrap；不补大型生成","完整策略、已测增量与未识别的独立组件分开"),
    ]
    s=["| 阶段 | Checkpoint/划分 | 组成与分母 | 结构与评价协议 | 可用结论 |",
       "| --- | --- | --- | --- | --- |"]
    s += ["| "+" | ".join(x)+" |" for x in notes]
    grid="\n".join(s)
    w("Experiment_Registry",f"""# 历史协议注册表

{grid}

P16 的 C0/C2 比例为 33.67%/81.33%，P30-A 为 27.67%/82.33%，P115 未选池为 76.20%/92.79%。P16/P30 重建前从模型自由生成组成，P115 已输入晶系及元素声明，所以主要考察边和终止。旧生成到 415 步后固定读出，P30 的首 EOS 修正、生效随机流、阶段预算及后端均单独记账。P115 与 P116 开跑前固定请求与 64 位 tape，C2/D2 与 C2/D4 完全共享候选池。表中样本量为条件/请求/输出槽的不同层级，绝不视为独立模型数。

早期阶段的合理端点依其冻结 SLICES 及几何口径。P111 后选择侧沿用 `metrics111` 的合理 CIF 与要求组成匹配、对称 StructureMatcher E3、周期结构指纹及几何簇 (.20)。质量评分用冻结 P0 形成能误差，报告口径用 ALIGNN（形成能 ±.35 eV/atom、参考带隙 ±.50 eV），失败占固定槽。早期代理和指纹使用各自脚本。只有同一协议的比较有直接百分点含义。

- {link("P15","reports/P15_constraint_decoding_experiment.md")}、{link("P16","reports/P16_decision.md")}、{link("P30","reports/P30_decision.md")}
- {link("P111","reports/P111_Experiment_Protocol.md")}、{link("P112","reports/P112_Final_Innovation_Decision.md")}、{link("P113","reports/P113_Experiment_Protocol.md")}
- {link("P114","reports/P114_GO_STOP_Decision.md")}、{link("P115","reports/P115_Checkpoint_Verification.md")}、{link("P116","reports/P116_Historical_Target_Audit.md")}、{link("P117","P117_Sampling_Manifest.csv")}、{link("P118","P118_replay_protocol.md")}
""")

def effect_text(r,scale=1.):
    a,b=r["ci95"]
    return f"{scale*r['delta']:+.4g} [{scale*a:+.4g}, {scale*b:+.4g}]"

def write_results(p16,p17):
    f115=data("P115","data/test/effects.json")
    assert isinstance(f115,list),type(f115)
    rows=[]
    specs={
        "P115":f115,
    }
    if (dirs["P116"]/"data/test/effects.json").exists():
        specs["P116"]=data("P116","data/test/effects.json")["all"]
    for stage,table in specs.items():
        for r in table:
            if r["metric"] not in {"valid","native","unique_ratio","eform_hit","gap_hit","joint","geometry"}:
                continue
            if r["contrast"] not in {"C2−C0","B−A","D−C","D−A","Interaction"}:
                continue
            if not r["n"]:continue
            rows.append(dict(stage=stage,layer=r["layer"],comparison=r["contrast"],metric=r["metric"],
                baseline=r["base"],new=r["base"]+r["delta"] if r["contrast"]!="Interaction" else "",
                delta=r["delta"],relative=r["relative"],ci_lo=r["ci95"][0],ci_hi=r["ci95"][1],
                targets=r["n"],training_seeds=json.dumps(r["seed_ids"]),target_denominator="matched targets",
                uncertainty="paired target-cluster percentile",source=str(dirs[stage]/"data/test/effects.json")))
    for stage,r in (
        ("P15",("17/60","50/60",33/60,"","","reports/P15_constraint_decoding_experiment.md")),
        ("P16",("101/300","244/300",143/300,.427,.527,"reports/P16_decision.md")),
        ("P30",("83/300","247/300",164/300,.49,.6033,"reports/P30_decision.md")),
    ):
        rows.append(dict(stage=stage,layer="historical free generation",comparison="C2−C0",metric="valid",baseline=r[0],new=r[1],
            delta=r[2],relative="",ci_lo=r[3],ci_hi=r[4],targets="",training_seeds="historical fixed task checkpoints",
            target_denominator="requests / arm",uncertainty="as reported in phase",source=str(src(stage,r[5]))))
    for stage,name,layer,metric,delta,a,b,file in (
        ("P111","D4-D2","same frozen pool","E3_unique_ratio",.0583,.0389,.0799,"reports/P111_GO_STOP_Decision.md"),
        ("P113","G111-G110","same frozen pool","geometry",.04267,.02950,.05730,"reports/P113_GO_STOP_Decision.md"),
        ("P114","G010-G000","unselected pool","valid",.0232,.0012,.0452,"reports/P114_GO_STOP_Decision.md"),
        ("P109","B2-B0","serial engineering measured wall","unique_CIF_per_min",4.154,"","","reports/P109_B2_GPU_Acceptance.md"),
    ):
        rows.append(dict(stage=stage,layer=layer,comparison=name,metric=metric,baseline="",new="",
                        delta=delta,relative="",ci_lo=a,ci_hi=b,targets="",training_seeds="stage protocol",
                        target_denominator="see archived protocol",uncertainty="stage-specific",
                        source=str(src(stage,file))))
    physical=src("P117","data/paired_effects.csv")
    with physical.open() as h:
        for r in csv.DictReader(h):
            if r["source"]!="all":
                continue
            band=json.loads(r["ci"]) if r["ci"] else ["",""]
            rows.append(dict(stage="P117",layer="independent MatterSim CPU",comparison="D4−D2",
                metric=r["metric"],baseline="",new="",delta=r["mean"],relative="",ci_lo=band[0],ci_hi=band[1],
                targets=r["n"],training_seeds="paired stratified panel",target_denominator="same-composition pairs",
                uncertainty="descriptive percentile bootstrap",source=str(physical)))
    replay=src("P118","data/ablation_effects.csv")
    with replay.open() as h:
        for r in csv.DictReader(h):
            if r["decode"]!="C2" or r["metric"] not in ("geometry","unique_ratio","joint"):
                continue
            a,b=json.loads(r["ci95"])
            rows.append(dict(stage="P118",layer=r["cohort"]+" selector replay R3",comparison=r["pair"],
                metric=r["metric"],baseline="",new="",delta=r["delta"],relative="",ci_lo=a,ci_hi=b,
                targets=r["n_targets"],training_seeds="same historical fixed pools",target_denominator="target blocks",
                uncertainty="exploratory target bootstrap",source=str(replay)))
    with (H/"P119_Final_Results_Table.csv").open("w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    return specs

def main():
    p16=data("P116","manifests/decision.json")
    p17=data("P117","manifests/decision.json")
    rp=data("P118","data/replay_receipt.json")
    p15=data("P115","manifests/decision.json")
    registry()
    specs=write_results(p16,p17)
    have="P116" in specs
    new=specs.get("P116",[])
    rat={ (r["contrast"],r["metric"]):r for r in new }
    text=f"P116 外部正式 {p16['status']}。"
    if have:
        text+=f"候选合理 CIF C2−C0 {effect_text(rat['C2−C0','valid'],100)} pp。C2 同池 D4−D2 指纹距离 {effect_text(rat['D−C','geometry'])}。"
    else:
        text+="正式结果缺失，范围以 Pilot 和失败账本为限。"
    interaction=""
    if have:
        it=rat["Interaction","geometry"]
        interaction=f"P116 几何交互 {effect_text(it)}，Holm p={it['holm_p']:.6f}。P115 未确认同指标的交互。"
    pair=f"分层 {p17['n']} 个 CIF，同组成 {p17['n_pairs']} 对，双收敛 {p17['both_converged']} 对，弛豫后仍区分 {p17['distinct_after']} 对。DFT 单点 {p17['dft_runs']} 个作业，最高预设级完整 {p17['dft_pairs']} 对，判定 {p17['dft_status']}。"
    independent_shift=""
    if p17.get("cpu_evidence"):
        energy=p17["cpu_evidence"]
        independent_shift=f"双收敛对子中 D4 终态能量较高 {p17['positive_energy_pairs']}/{p17['both_converged']}，平均差 {energy['mean']:+.4f} eV/atom、描述性 95% CI {energy['ci']}。"
        arm=p17["arm_convergence"]
        independent_shift+=f"D2/D4 收敛数 {arm['D2'].get('CONVERGED',0)}/{arm['D4'].get('CONVERGED',0)}（各固定分母 {p17['n_pairs']}）。"
    d4_a,c2_a=row118()
    dr=link("P116","reports/P116_GO_STOP_Decision.md")
    phys=link("P117","P117_GO_STOP_Decision.md")
    w("Claim_Evidence_Matrix",f"""# 主张与证据

| 可写主张 | 可核查证据 | 用语范围 |
| --- | --- | --- |
| C2 提高合理结构产出 | P16 配对 +47.7 pp；P115 固定组成 +16.59 pp；{text} | 正式只对完整 C2。合理结构为后端定义，三历史训练权重 |
| C2 的组成步骤有实测证据 | P16 C1、N1、N2、词法状态组合；{c2_a} | EOS 及节点上限有各自对照；闭合预算和动态引用的孤立效应仍未辨识 |
| D4 改善同组成多样性 | P111 同池 +47.27% 距离，P115 C2 池 +78.79%；{text} | 报等候选数、多样性、E3 和负对照；不能当成生成分布提升 |
| D4 保留代理质量 | P111/P115 同时下界相对预设 −2 pp；P116 见 {dr} | 仅合理 CIF、形成能/参考带隙/联合代理，说明回退和独立势处理 |
| MLE+C2+D4 完整系统有效 | P115 原合同 GO；{dr} | C2 提高候选池可用性；D4 在相同池中重选。两项主效应支持串接。{interaction}交互限于实测几何指标和该队列 |
| D4 的独立势结果 | {phys}。{pair}{independent_shift} | 限实际样本和势函数。DFT 排名、真实相稳定性及推广保持缺口 |
| D4 可用于 PRA-MLE 池 | P113/P115 跨池复验，距离差 +0.04457 [0.03101,0.06001] | 支持选择器可跨基座；不能将收益都归于 PRA 或三者协同 |
| K2 改善部分未筛池指标 | P114 +2.32 pp，三训练 seed CI [+0.12,+4.52]；训练 CUDA 更新耗时 +6.69% | 等更新和主标签证据。最终端点收益与等时优势未确认 |
| D4 单组件归因 | {d4_a}，固定池 {sum(x['pools'] for x in rp['sources'])} | 随机选择重放和新池非独立；探索性附录 |
| B2 降低工程开销和延迟 | P109 B0/B2 25.810→20.925s，P95 24.442→19.206s；合理唯一 98.959→103.113/min | 单卡特定负载端到端数据，工程成果 |
| REVA/Grouped Prefix Drift | P112 的独立自由生成门未过、P110 正式 STOP | 边序可改变 logits，训练收益未证。P109 与 P110 不合并科学统计 |

[已封存的原始结果与评估合同](P119_Experiment_Registry.md)
""")
    w("Novelty_Boundary","""# 原创性可写边界

**C2** 可写成面向 SLICES 的动态结构合法性控制。算法用已声明的节点集合限制端点引用，用闭合必需的最少覆盖 token 剪掉超预算前缀，用已完成边覆盖控制结束时机。可复核价值来自不改权重的配对收益、可实现状态公式、历史组件对照和跨条件验证。通用约束解码、可学习指针、合法词重加权属已有机制。早期 PGCD/M1 的覆盖下界是本项目内先例，论文需交代继承与增补（P15 Source Audit）。C2 是约束解码而非训练出更准的无约束模型。

**D4** 可写成固定候选预算下、约束晶体质量并优先扩大同组成结构覆盖的选样规则。贡献限于质量阈值、质量锚点、周期结构距离和足量回退，以及配对的跨基座、外部目标和独立势实验。MaxMin、MMR、DPP 和质量—多样性联合优化都已有先例。没有理论最优性证明、通用可迁移保证或新 Transformer 结构。

**完整系统** 采用 MLE+C2+D4。将解码、候选排序与后端物理审计分别量化。当前论文定位为两项领域内的结构化生成算法贡献与可复核试验，不以物性新发现、训练机制或工程调度替代。PRA-MLE、K2、REVA 和 B2 放入对照、负结果与工程部分。
""")
    w("Research_Limitations",f"""# 研究局限

- 零权重更新的 C2 在受限 SLICES 词表和最大 20 个可寻址节点内工作。形式上只保证每步使用当前合法集合、已声明端点和自然 EOS 时闭环覆盖。原生图检查与 CIF 重构仍可能失败，覆盖近似不保证几何可实现或分布保持。
- C2 在早期自由组成协议出现几何多样性下降。固定组成下 D4 扩大被选结构距离，不能逆转未采到的图拓扑，也不能证明学到了可靠的形成能与带隙控制。
- P115 的正式条件历史重复。P116 仅在筛过的 Alexandria PBE 标签窗口、审计覆盖内的新条件/组成评估。推理只输入形成能作为数值属性条件，由外部参考结构提供带隙，带隙命中用于描述条件匹配表现。固定组成、三历史训练 seed、未知训练集和未见元素均限制外推。独立模型训练重复的区间只针对这三个权重。
- 形成能、带隙、合理 CIF 及几何指纹都取决于代理模型、后端及容差。分母保留所有请求或输出槽，无法用条件分母替换。D4 优化的指纹和主距离同源，E3、角度与独立势作为不同层级的附加证据。
- MatterSim 是独立模型复评，训练来源可能重叠，固定压力抽样及收敛后的完备对子受选择影响。{pair}{independent_shift}无统一竞争相和元素参考的队列不能给出凸包结论。
- 不同来源的新/旧 CPU 定时、硬件负载、批大小和缓存不可直接当公平比较。P109 的 B2 效益是指定负载的工程测量。P116 以实测采样持卡与共享 CPU 分开记录。
- C2 的端点引用、预算、EOS 交互还有无法分离的部分。D4 的组件和 R 回放存在多重路径，主证据仍依原冻结合同。小效应、正协同及真实物性缺口不得通过补列假设升级。
""")
    w("Figure_Table_Index",f"""# 定稿图表索引

| 位置 | 内容 | 冻结来源 |
| --- | --- | --- |
| 三章图 | C2 状态转移、token、覆盖位和闭合边界 | {link("P118","P118_C2_Algorithm_Formalization.md")} |
| 三章消融表 | C0/C1/N1/N2/C2/C3 与推理长度 | {link("P16","reports/P16_component_ablation.md")} |
| 四章图 | D2/D4 同池、过滤、锚点、MaxMin、回退 | {link("P118","P118_D4_Algorithm_Formalization.md")} |
| 四章预算表 | K8 下 R1–4、有效唯一、距离、质量与回退 | {link("P118","P118_D4_Budget_Sensitivity.md")} |
| 五章主结果 | P115 104 目标定组成四臂、配对 CI、同段分母 | {link("P115","reports/P115_C2_Effect_Analysis.md")}、{link("P115","reports/P115_D4_Effect_Analysis.md")} |
| 五章泛化表 | A/B 目标登记、四臂效应和逐训练 seed 图 | {link("P116","reports/P116_Test_Set_Manifest.csv")}、{link("P116","reports/P116_Statistics.md")} |
| 五章物理条件 | 共选、边界、D4新增等分层、弛豫箭头、失败分母 | {link("P117","P117_Physical_Quality_Analysis.md")} |
| 五章对照表 | PRA、K2、REVA 与三阶交互 | {link("P113","reports/P113_GO_STOP_Decision.md")}、{link("P114","reports/P114_GO_STOP_Decision.md")}、{link("P112","reports/P112_REVA_Generation_Results.md")} |
| 五章工程表 | B0/B2 与 CPU/GPU 独立成本 | {link("P109","reports/P109_B2_GPU_Acceptance.md")} |
| 附录 | 全部来源锁、请求分母、失败和原始 CSV | [共同结果索引](P119_Final_Results_Table.csv)、[实验表](P119_Experiment_Registry.md) |
""")
    if p16["status"]=="GO":
        conclusion="可停止算法搜索并进入论文定稿。固定组成的实际结构生成收益和等池选择已在两套目标协议下支持。"
    else:
        conclusion="可停止算法搜索并进入论文定稿。将外部泛化的未确认或退化部分按 P116 合同保留，主结果限于 P115 及其明确复核范围。"
    w("Final_Decision",f"""# 最终研究与论文裁决

**默认实现 MLE+C2+D4。{conclusion}**

- **C2** 以可寻址端点、覆盖预算与 EOS 的实现、配对产出和可复查复杂度为第三章主体。主线支持整策略，缺少部分部件的净因果分摊。
- **D4** 以固定候选池中质量门、锚点和 MaxMin 续选的跨权重与同组成验证为第四章主体。主张限选择算法和协议收益。{text}
- **独立物理复评 {p17['status']}。** {pair}{independent_shift}这项结果按独立势与抽样边界写为附加证据。要声称真实能量/带隙、凸包或物理稳定性，仍需独立 DFT、参考和覆盖。计算机硕士论文的两个算法主张可按当前实验定稿；学位评审由实际答辩标准判断。
- **保留对照。** PRA-MLE 支撑 D4 跨池，K2 训练增强不取代默认 MLE，REVA 与 Grouped Prefix Drift 留作未确认和停止证据，B2 放工程节。
- **重要未闭合项。** 不消除不同协议的覆盖缺口。只有出现推翻核心结论的新证据才重启算法研究。独立 DFT 扩充属于物性声明需要。

[实验注册](P119_Experiment_Registry.md) · [主张证据表](P119_Claim_Evidence_Matrix.md) · [外部目标]({dirs["P116"]}/reports/P116_GO_STOP_Decision.md) · [独立物理]({dirs["P117"]}/P117_GO_STOP_Decision.md)。
""")
    print("P119",p16["status"],p17["status"],len(specs),flush=True)

if __name__=="__main__":
    main()
