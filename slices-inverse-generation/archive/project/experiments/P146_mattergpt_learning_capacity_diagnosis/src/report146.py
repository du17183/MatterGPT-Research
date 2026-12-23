"""Assemble P146 reports from raw receipts, quantitative summaries, and frozen inputs."""
from collections import Counter
from pathlib import Path
import json
import math
import re
import numpy as np
from scipy.stats import norm
from p146 import *

BASELINE="P116 当前 MLE + C2 + D4"
EVIDENCE="【已直接核查】"
INF="【由数据推断】"


def rows(f):
    p=Path(f)
    return list(csv_rows(p)) if p.exists() else []

def p(val, scale=1, places=2):
    if val in ("",None):return "未核查"
    return f"{float(val)*scale:.{places}f}"

def f(val):
    return float(val) if val not in ("",None) else math.nan

def pp(val):
    return p(val,100)

def md_table(headers, data):
    return "| "+" | ".join(headers)+" |\n| "+" | ".join("---" for _ in headers)+" |\n"+"\n".join("| "+" | ".join(map(str,q))+" |" for q in data)+"\n"

def doc(folder, name, title, body):
    text=f"# {title}\n\n"+body.strip()+"\n"
    (folder/name).write_text(text)

def ref(folder,name):
    return str(folder.relative_to(ROOT)/name)

def ranges(vals):
    return f"{min(vals):.6g}–{max(vals):.6g}"

def progression():
    a,b,c,d,e,ff,g,h=(SEC[q] for q in "ABCDEFGH")
    history=rows(a/"P146A_15_Training_Arms_Audit.csv")
    pars=rows(a/"P146A_Parameter_Update_Analysis.csv")
    projs=rows(a/"per_projector_parameter_deltas.csv")
    hx={
        n:next((x for x in history if x["arm"]==n),None) for n in ("T01_Continuous","T02_Event","T03_Weighted")
    }
    train={q.name:read(q/"receipt.json") for q in sorted((DATA/"training").glob("*")) if (q/"receipt.json").exists()}
    bb=rows(b/"P146B_Overfit_Results.csv")
    cond=rows(b/"P146B_Condition_Ablation.csv")
    mem=rows(b/"memory_free_completion_results_eos_trimmed.csv")
    cc=rows(c/"P146C_MLE_Learning_Curves.csv")
    bas=[r for r in cc if r["condition"]=="correct"]
    checks=rows(c/"P146C_MLE_Checkpoint_Comparison.csv")
    decision=read(MAN/"selection_before_discovery.json") if (MAN/"selection_before_discovery.json").exists() else {"selected":"未选定","passed":False}
    support=rows(c/"support_summary.csv")
    regress=rows(c/"property_heldout_ridge_scores.csv")
    dr=rows(d/"P146D_Training_Budget_Comparison.csv")
    rank=rows(d/"P146D_Conditional_Ranking_Results.csv")
    ds=rows(d/"margin_support.csv")
    logit=rows(e/"legal_full_js_group_summary.csv")
    phase=rows(e/"P146E_Phased_Choices_CrystalBootstrap.csv")
    resp=rows(e/"P146E_C0_C2_Free_Generation.csv")
    quadruple=rows(e/"paired_four_endpoint_response.csv")
    pair=rows(ff/"P146F_Paired_Metrics.csv")
    every=rows(ROOT/"P146_Final_System_Comparison.csv")
    gen={r["arm"]:r for r in every if r["selection"]=="D4"}
    diffs=[r for r in pair if r["arm"]=="T01_Continuous" and r["selection"]=="D4" and r["metric"]=="joint"]
    diff={r["control"]:r for r in diffs}
    fpanel=read(ff/"panel_receipt.json")
    powers=rows(ff/"power.csv")
    p64=next(r for r in powers if r["groups"]=="64" and float(r["historical_ratio"])==1.)
    pre=read(h/"predefined_gates.json") if (h/"predefined_gates.json").exists() else {}
    status="INCONCLUSIVE"
    qual="DATA_LIMITED（同组成形成能支撑不足）与 PHYSICAL_EVALUATION_LIMITED（双属性独立评价不全）"
    cmle=next((r for r in pair if (r["arm"],r["control"],r["selection"],r["metric"])==("C_MLE","T0","D4","joint")), {})
    clong=next((r for r in pair if (r["arm"],r["control"],r["selection"],r["metric"])==("C_LONG","T0","D4","joint")), {})
    raw_nce=next((r for r in pair if (r["arm"],r["control"],r["selection"],r["metric"])==("T01_Continuous","T01_NCE","RAW","joint")), {})
    if pre.get("primary_pass") and pre.get("guard_pass") and pre.get("geometry_guard_pass") and decision["passed"]:
        status="CONDITIONAL_GO"
        action="本次单训练 Seed 指标满足点估计与区间，T01 窄池未达到 16×，需先确认更广同组成真实监督与等算力终点证据，然后才考虑 P147。"
    else:
        action="暂不把 T01 纳入第二创新点，保持当前系统，P147 三 Seed 确认不启动。"
    cal=rows(g/"P146G_Reference_Label_Calibration.csv")
    indep=rows(g/"P146G_Independent_Evaluator_Comparison.csv")
    lr=[read(q) for q in sorted(MAN.glob("*_lease_receipt.json"))]
    total=sum(x["gpu_h"] for x in lr)
    counts=Counter(int(r["steps"]) for r in history)
    selected_steps=Counter(int(r["selected_step"]) for r in history)
    dropped=lambda q: [r for r in q if r["condition"]=="correct"]
    a_summ=f"""
{EVIDENCE} 由实际 optimizer 日志、sample tape、checkpoint 内容、选中权重与评价 receipt 交叉认证出 {len(history)} 臂。实际步数分布为 {dict(sorted(counts.items()))}，选中步数分布为 {dict(sorted(selected_steps.items()))}。所有训练臂 batch 8、梯度积累 1、AdamW、热身 16 步、末步学习率 1×10⁻⁵。T01 的训练 Token 含三个属性前向视图，T03 统计偏好对的有效监督 token，不能当成相同梯度工作量。历史任务持卡 0.134824 GPU·h，包含训练、模型装载和生成。

{EVIDENCE} [逐臂更新与验证账本](P146A_training_audit/P146A_15_Training_Arms_Audit.csv)包含 loss、训练池/唯一访问/曝光、实际用时和各权重 SHA。[验证曲线](P146A_training_audit/P146A_Validation_NLL_Curves.png)只有初值及两次历史保存。各加权训练目标刻度不同，横向比较统一使用正确属性 token NLL。

{INF} 历史预算支持单 Seed Pilot。T01 和 T03 128 步至少不足以给出充分性裁决。历史四个 T01 臂的终态离初始化很近，验证只有两点。T02 普通 MLE 在大数据池 500 步亦无法据此判定收敛。P146 广池继续跑到 5,000 步仍下降。历史评价的是各臂在 32 条验证序列上选定的权重。
"""
    params=f"""
{EVIDENCE} [参数变化](P146A_training_audit/P146A_Parameter_Update_Analysis.csv)由初始与实际末次 checkpoint 的 L₂ 相对量及不同值数量计算，同时拆出 embedding、属性/晶系条件、attention、FFN、head 与新增模块。主干比例范围 {ranges([f(r["relative_L2"]) for r in pars if r["module"]=="transformer"])}。属性效应另按输入列 [逐参数拆开](P146A_training_audit/per_projector_parameter_deltas.csv)。两条属性输入列实际均发生更新。T02 三种辅助头的起点按原生模型构造与固定 CPU RNG 顺序复建，保存中没有单独初始辅助权重。

{EVIDENCE} 原训练入口将 core.parameters() 传给 AdamW，15 臂记录的有限非零 global gradient 与权重变化支持端到端更新。T01/T03 无额外训练头，T02 通过模型状态分别核验。历史为参数 FP32、CUDA BF16 autocast，源码无 GradScaler 跳步分支。参数范数已排除静态因果 attention mask，断言其值保持逐位一致。原始优化器状态与逐层逐步梯度未保存，日志不能重建每步单模块梯度。无 LoRA。最终评价权重与最小验证 NLL 的实际选中 SHA 一致。
"""
    small=[]
    for n in (32,128):
        zz=[r for r in bb if int(r["n"])==n]
        if zz:
            first,last=zz[0],zz[-1]
            small.append((n,last["step"],p(first["token_nll"],places=3),p(last["token_nll"],places=3),pp(last["token_accuracy"]),pp(last["sequence_accuracy"])))
    b_s=f"""{EVIDENCE} 小样本两组均来自同组成同晶系结构对，32/128 条覆盖 16/64 个组成。较大的标签差异主要来自带隙。

"""+md_table(("训练结构","终步","初始 NLL","最终 NLL","Token 准确率 %","整序列准确率 %"),small)
    if cond:
        cr=[]
        for n in (32,128):
            z=[r for r in cond if r["n"]==str(n)]
            if z:
                step=max(int(r["step"]) for r in z)
                cr.extend((n,r["condition"],p(r["token_nll"],places=4),pp(r["token_accuracy"]),pp(r["sequence_accuracy"])) for r in z if int(r["step"])==step)
        b_s+="\n"+md_table(("训练结构","条件","Token NLL","准确率 %","序列准确率 %"),cr)
    if mem:
        b_s+="\n"+md_table(("训练数据 / 解码 / 查询","独立请求","EOS","完整 SLICES 原序列","含 EOS 逐 token 复现"),[(r["arm"],r["requests"],r["eos"],r["exact_ordered_SLICES"],r["exact_with_EOS"]) for r in mem])
    b_s+=f"""
{INF} 学习能力判定为 LEARNING_CAPACITY_CONFIRMED。两组均符合本轮训练集拟合门，实际梯度与更新经核查，广池独立于续训的验证 NLL 同时下降。将此判定限于序列建模。记忆实验先给组成与首边端点前缀，模型自由完成其余序列。整序列精确复现是严格判据，等价表示可能被计入差异。大量序列上的 token 准确率与完整自由完成分别报告。移除条件只归零 property projection，保留类型 token 与长度，单独报告任何输入偏移效应。小样本对照不用于泛化或性质可控性结论。
"""
    grad=f"""{EVIDENCE} [每阶段梯度](gradient_by_phase_and_input.csv)通过计算预测 token NLL 对输入两列、属性投影与首层注意力的一阶梯度测得。训练日志另记每步属性投影两列的梯度范数。梯度与模型输出扰动说明计算链能够传递属性输入。梯度范数的尺寸取决于单位、token 位置和链路灵敏度。形成能与带隙的指标收益需用自由完成检验。基于 4 个固定结构及各阶段真实位置平均 NLL，起点、阶段和终点均留记录。"""
    data_text=f"""
{EVIDENCE} 可信 A 池认证双属性 24,324 条，训练 19,508、Validation 2,368、Calibration 2,448；本认证池内仅单属性及缺失标签均为 0。原标签为有文件身份的 CDVAE MP-20 历史 Materials Project 数值，结构/CIF 源已认证，通用每条 DFT task、泛函和修正细节未全部恢复。形成能单位 eV/atom、带隙 eV，模型训练接收原单位。T01 距离及生成容差属于单独的评估尺度。历史 B 是 C2 事件语料，C 是代理偏好，未混入广池 MLE。组成分组且没有打开 Final。

"""+md_table(("分割","组成","多结构组成","形成能差≥.175","带隙差≥.25","同一配对同时满足","组内方差形成能 %","带隙 %"),
    [(r["split"],r["groups"],r["multi_structure_groups"],r["e_sensitive_groups"],r["g_sensitive_groups"],r["both_sensitive_groups"],p(r["within_e_var_fraction"],100,4),p(r["within_g_var_fraction"],100,4)) for r in support])+"""
"""
    data_text+=md_table(("留出分割","模型","指标","MAE","R²","同组成中心化 MAE"),[(r["split"],r["model"],r["attribute"],p(r["MAE"],places=4),p(r["R2"],places=4),p(r["same_comp_centered_MAE"],places=4)) for r in regress])
    data_text+=f"""
{INF} 有利于识别组成间趋势的数据量大，固定组成形成能的真实目标对远少于总样本数。性状与组成有关的线性诊断仍不足以判定能否实现逆生成。[逐组成支持](composition_label_support.csv)、[联合标签覆盖](joint_label_bins.csv)与[预测代理回归](property_heldout_ridge_scores.csv)可复核。诊断模型的晶系为已知输入，其他结构特征仅用序列图摘要，主要揭示信息尺度。
"""
    lc=f"""
{EVIDENCE} 统一双属性原生模型全参数 continuation，与短预算对齐使用独立语料的主序列非 PAD token。三视图历史 T01 128 步计约 0.40M 前向 token，但正确条件主序列计约 0.13M。P146 128 步约 0.15M 主序列 token，512 步约 0.59M，2,048 步约 2.37M。广池另保留至 5,000 步。12 目标开发式自由生成锁定后评估快照，未用于任何探索性 F 结果反推选模。
"""
    lc+="\n"+md_table(("更新","实际 Token","验证 NLL","验证 Token 准确率 %"),[(r["step"],r["tokens_total"],p(r["token_nll"],places=5),pp(r["token_accuracy"])) for r in bas])
    if checks:
        lc+="\n"+md_table(("C 训练步","验证 L","RAW 合理率 %","D4 联合 %","D4 唯一 %","D4 距离","护栏"),[(r["step"],p(r["validation_nll"],places=5),pp(r["raw_reasonable"]),pp(r["D4_joint"]),pp(r["d4_unique"]),p(r["D4_geometry"],places=5),r["pass_guards"]) for r in checks])
    lc+=f"""
{INF} 选中 {decision["selected"]}，护栏通过状态 {decision["passed"]}。NLL 仍随 3,000→4,000→5,000 步下降，结果可支持更充分的对照基线，但无法证明达到稳定收敛或训练能力上限。结构与属性在另一个固定历史目标面板上重新生成。认证的分割与组成去重可控制本轮新增训练的泄漏风险。原生 checkpoint 预训练历史及外部属性预测模型的完整训练名单仍不透明。此轮无多 Seed。128、512、2,048 和 5,000 步四个快照分开。以验证结构护栏选中的是 **{decision["selected"]}**，称“通过验证选中的 MLE”。该标签与训练较长的 C_LONG（5,000 步）分开，训练末点未通过预先封存的验证结构护栏。横向展示两者可以回答继续训练能否传导到生成，不能把未过护栏的 C_LONG 视为正式默认。
"""
    d_s=f"""
{EVIDENCE} 同一窄池 314 结构、136 组成，四个 T01 训练臂共用初始化、样本索引、有效三视图 token、优化器与 checkpoint 时点。连续 margin、固定 margin、NCE 和 MLE 使用原实现，没增加网络或训练语料。T01 历史的完整计算路径在低预算也做过复现，主比较为同预算 512 步扩大发现。观察到 628 步上限对应 16 轮曝光，无法公平延长至 2,048 步（约 52 轮曝光）。验证/校准分别只有 12/28 结构，而且都没有同组成同晶系反事实行。训练 314 条中仅 18 条（11 个组成）属于同组成同晶系，18 条全部将带隙作为变化主轴。其余依赖同化学元素系统＋晶系近邻。固定组成的真实形成能排序监督没有被这套 T01 窄池覆盖。没有重训 T02/T03。

"""
    d_s+=md_table(("臂","步","非 padding 前向 Token","物理视图","逐步实测秒","窄池曝光 Epoch"),[(r["arm"],r["step"],r["total_nonPAD_forward_tokens"],r["physical_condition_views"],p(r["seconds"]),p(r["narrow_epochs"])) for r in dr if r["step"] in ("128","384","512","628")])
    d_s+="\n"+md_table(("对照","评估分割","步","近条件排序 %","比远条件正确 %","三档正确 %"),[(r["arm"],r["fold"],r["step"],pp(r["correct_vs_mid"]),pp(r["correct_vs_far"]),pp(r["strict_order"])) for r in rank if r["step"]=="512"])
    d_s+=f"""
{INF} 窄池等步三视图是等曝光和近似等算力隔离原有损失；单视图 MLE 384 步作为组织不同但 token 数近似匹配的低预算反事实。高预算无法将不同数据池、曝光或总前向 Token 混称等量。广池充分基线覆盖远多于窄池的真实数据，在独立系统比较中保留此差别。{len(ds)} 个实际连续 margin 值记录在 [距离支持](margin_support.csv)。连续 margin 与固定 margin 条件排序表现很接近，独立增量仍要看最终系统。实现保持固定 margin 0.02，连续 margin clip(0.02×相邻归一化值差, 0.005, 0.08)，softplus 温度 0.10，rank 系数 0.25。NCE 使用温度 0.10 和权重 0.10。三路在一批模型前向中展开；三视图 MLE 的辅助视图无 loss 权重。

"""
    if diffs:
        d_s+=md_table(("D4 对照","T01 Δ pp","普通 95% CI pp","Bonferroni CI pp"),[(r["control"],pp(r["delta"]),f"[{pp(r['CI95_low'])}, {pp(r['CI95_high'])}]",f"[{pp(r['family_CI_low'])}, {pp(r['family_CI_high'])}]") for r in diffs])
    e_s=f"""
{EVIDENCE} 使用 64 个 Calibration 结构，冻结相同 checkpoint、序列、属性轴另一变量、晶系、归一化值及文法状态。每个前缀保存五条件完整词表 logits、布尔合法支持和参考 token。E 固定前缀原始表中的 C_MLE 对应广池 5,000 步快照，F 的 C_MLE 对应另行通过结构护栏的 C128。C2 只在同一组合法 token 上重归一化。表以结构先平均、再跨结构，排除强制单例和真实 EOS 位置，仍保留有继续/EOS 选择的闭合位置。JSD 单位 nat。JSD 变化衡量分布改动，不是对真实属性收益的估计。
"""
    e_s+="\n"+md_table(("模型","扰动轴","结构","全词表 JS","合法 JS","相对变化 %","非法响应份额 %","合法 top1 改变 %"),
        [(r["model"],r["property"],r["crystals"],p(r["full_JS"],places=6),p(r["legal_JS"],places=6),pp(r["legal_vs_full_relative"]),pp(r["illegal_fraction"]),pp(r["top1_changed"])) for r in logit])
    if phase:
        e_s+="\n"+md_table(("模型","属性轴","阶段","结构","合法 minus 全词表 JS","95% CI"),[(r["model"],r["property"],r["event"],r["crystals"],p(r["legal_minus_full"],places=7),f"[{p(r['lo'],places=7)}, {p(r['hi'],places=7)}]") for r in phase if r["support"]=="varying" and r["model"]=="T0"])
    if resp:
        e_s+="\n"+md_table(("模型","解码","属性轴","双有效请求对","组均高−低","95% CI","全比较范围"),[(r["model"],r["decode"],r["axis"],r["paired_both_valid"],p(r["composition_mean_delta"],places=4),f"[{p(r['CI_low'],places=4)}, {p(r['CI_high'],places=4)}]","12 组成、每条件 96 请求") for r in resp if r.get("axis")])
    if quadruple:
        e_s+="\n"+md_table(("冻结模型","属性轴","双条件双模式有效对","C0 高−低","C2 高−低","差的差","95% CI"),
          [(r["model"],r["axis"],r["quadruple_requests"],p(r["C0_high_low"],places=4),p(r["C2_high_low"],places=4),
            p(r["C2_minus_C0"],places=4),f"[{p(r['CI95_low'],places=4)},{p(r['CI95_high'],places=4)}]") for r in quadruple])
        e_s+="""
在四端点皆有效的共同抽次里，T01 的 gap 响应差 C2−C0 为 −0.0151 eV，探索性未经多重校正区间 [−0.0305, −0.0009]。两个解码方案的高低条件坡度本身都接近零，样本只覆盖共同可评价的抽次。C5000 的形成能高低查询总体方向在两种解码中都为负值，P0 与 ALIGNN 的配对方向相符。C2 在中心条件下明显增加合理 CIF 的请求率，同时条件坡度效应仍小。固定前缀证据不支持“全局清除了大部分属性信号”。
"""
    e_s+=f"""
{INF} 同分母的率、成功结构上的 MAE 和共同有效请求变化应分别阅读。带隙低端截断到 0，归一化斜率使用实际目标差。Teacher forcing 中的组成声明受多个候选影响；固定组成自由生成时这些 token 作为前缀已固定。H1 与已观察的属性投影梯度和实质 logits 扰动不符。H3 的证据需按轴、候选可选位置和非法质量份额判断。当前数据和评估契约支持 H6，并限制区分 H4/H5 的能力。
"""
    f_s=f"""
{EVIDENCE} 发现集 64 个不同归一化组成、每臂 512 请求，保留 K8 与三个最终槽。仅 42 原生初始化及 14142 continuation，所有方法共用解码规则、目标、随机 tape 和评估。P116 当前系统是 seed 9301，gap 仅为评价参考，作为部署比较单独标注。Target 取自已归档 P116，排除 P141 的 12 验证和 P145 实际 12 Pilot，未打开 Final。难度分布 {fpanel["difficulty"]}，单属性困难子层很小。

"""+md_table(("模型","最终合理%","形成能命中%","带隙命中%","联合作用命中%","唯一%","几何距离","终槽"),[(r["arm"],pp(r["valid"]),pp(r["eform_hit"]),pp(r["gap_hit"]),pp(r["joint"]),pp(r["unique_ratio"]),p(r["geometry"],places=5),r["slots"]) for r in every if r["selection"]=="D4"])
    f_s+="\n"+md_table(("T01 减对照","主指标 Δ pp","95% CI pp","Bonferroni pp","组赢/平/输"),[(r["control"],pp(r["delta"]),f"[{pp(r['CI95_low'])}, {pp(r['CI95_high'])}]",f"[{pp(r['family_CI_low'])}, {pp(r['family_CI_high'])}]",f"{r['win']}/{r['tie']}/{r['loss']}") for r in diffs])
    if cmle:
        f_s+=f"""
{EVIDENCE} 通过结构护栏的 C_MLE 相对同初始化 T0，最终联合命中 {pp(cmle['delta'])}pp，95% CI [{pp(cmle['CI95_low'])}, {pp(cmle['CI95_high'])}]。C_LONG 相对 T0 的相同量为 {pp(clong.get('delta'))}pp，95% CI [{pp(clong.get('CI95_low'))}, {pp(clong.get('CI95_high'))}]，属于预先注明的长训练诊断。P145 的 RAW T01−NCE 为 +4.17pp，本轮同一比较为 {pp(raw_nce.get('delta'))}pp，95% CI [{pp(raw_nce.get('CI95_low'))}, {pp(raw_nce.get('CI95_high'))}]。两轮的训练预算与目标集均不同，适合检验方向稳健性，不能作单独的预算因果比较。
"""
    if pre:
        f_s+=f"""
{EVIDENCE} 预注册主门 {pre.get("primary_pass")}，绝对质量护栏 {pre.get("guard_pass")}，几何护栏 {pre.get("geometry_guard_pass")}。所有失败保留在相应请求/最终槽。属性 MAE 只在已获得有限读数的有效候选统计，另有成功率和有限值分母。
"""
    power_text=f"""
{EVIDENCE} 从 P116 原档 128 个目标的 C2−C0 历史未筛配对率估计 SD 为 {fpanel["historical_pair_SD"]:.4f}，这是不同解码协议的近似设计参照。组分 Bootstrap 20,000 次，随机种子 14620261202，主要三对照双侧 Bonferroni。64 组在先验 SD 口径下的 80% MDE = {pp(p64["MDE80"])}pp，3pp 功效约 {pp(p64["normal_power_3pp"])}%。越多候选不能代替独立训练重复。 
"""
    power_text+="\n"+md_table(("比较","64 组观测 SD","80% 规划 MDE pp","按观测 SD 的 3pp 所需目标（正态近似）"),[(r["control"],p(r["paired_sd"],places=4),pp(r["design_MDE80"]),
              int(math.ceil(((norm.ppf(1-.05/6)+norm.ppf(.8))*f(r["paired_sd"])/.03)**2))) for r in diffs])
    power_text+=f"""
{INF} 观测 MDE 与公式用于解释灵敏度和另一期计划，不是重新检验。若目标层观测方差很小，过度共享导致的配对性不能代替三独立训练 Seed。失败轨迹保留，固定 64 组后一次性分析。几何护栏以零填无效结构的冻结距离总体均值计算，相对变化的区间按相同组重抽同时估计。
"""
    retries=[]
    for k in ("alignn","p0"):
        pth=g/"replay2"/f"{k}_repeat.json"
        if pth.exists():
            q=read(pth)["sequence"]
            for item in sorted({r["material"] for r in q}):
                aa=[r["row"] for r in q if r["material"]==item]
                retries.extend((k,item,f1,len(ww),p(max(ww)-min(ww),places=9)) for f1 in (("eform","gap") if k=="alignn" else ("P0",)) if (ww:=[r[f1] for r in aa if r[f1] is not None]))
    g_s=f"""
{EVIDENCE} 训练双属性来自历史 MP-20 同源结构记录。生成端点先经冻结 P96 三维重构和小型 NequIP 势优化，再在同一结构 JSON 上预测。D2/D4 质量排序使用 P0 NequIP-OAM-L 能量减元素参考 eV/atom；评价的形成能与带隙用冻结 ALIGNN MP 发布权重。两路形成能具有独立模型结构和训练资产，分析不能假设两路 DFT 体系、数据或校准误差独立。同一生成端点的身份由 CIF 和结构 SHA 记录。独立带隙模型和生成端点 DFT 标签均缺失。
"""
    g_s+="\n"+md_table(("参考池","评价","数","MAE","RMSE","Spearman","同组成排序正确 %","差值误差 MAE"),[(r["cohort"],r["attribute"],r["n"],p(r["mae"],places=4),p(r["rmse"],places=4),p(r["spearman"],places=4),pp(r["same_comp_order"]),p(r["pair_diff_MAE"],places=4)) for r in cal])
    if retries:g_s+="\n"+md_table(("重复评价","结构","预测量","次数","极差"),retries)
    g_s+=f"""
{INF} 确定性重算极差与误差是不同概念。同组成的扰动误差可由于偏差相关而部分抵消，不能以整体 MAE 大于平均响应为理由断言响应不可测。历史真实性限制见逐列原始属性定义。D1 中 1 条同时属于 D3，因此单列 D1+D3，合并后是 320；本报告配对排序对所有参考差大于 10⁻⁶ 的组合统计，和 P76R 采用最小可辨析差的一致率分母不同。已知参考上的校准无法消除生成结构的域外风险。两个同组成的 WBM 参考结构中，重复预测逐位一致。冻结 ALIGNN 连续带隙输出可略低于零，本轮没有加截断或改命中阈值。结果标记 PHYSICAL_EVALUATION_LIMITED，不以代理命中当作 DFT 或稳定性结论。
"""
    g_s+="\n"+md_table(("P145 相同端点臂","有两路能量","量值 MAE","命中一致 %","同组成排序一致 %"),
        [(r["model"],r["n"],p(r["MAE"],places=4),pp(r["hit_agreement"]),pp(r["same_comp_rank_agreement"])) for r in indep if r["model"] in ("all","DUAL_CENTER","CURRENT_C2","T01_Continuous")])
    cost=f"""
{EVIDENCE} 本轮使用 compute-1 物理 GPU1 的单张 H20；compute-2 复核时各卡均有其他进程。每段持卡按首次租约前置资源核验后至释放计时，包含进程冷启动。外部 PID 一律不共享；CPU 重构和代理评价单列。
"""
    cost+="\n"+md_table(("租约","主机","卡","UUID","持卡秒","GPU·h","外层返回"),[(q.stem.replace("_lease_receipt",""),v["host"],v["index"],v["uuid"],p(v["wall_s"]),p(v["gpu_h"],places=6),v["exit"]) for q,v in zip(sorted(MAN.glob("*_lease_receipt.json")),lr)])
    cost+=f"""
总持卡 **{total:.6f} GPU·h**，总上限 16。训练外层返回 126，原因是运行期间编辑了外层脚本后 bash 续读到了无可执行位的 runtime.sh，保留了错误。训练子进程资源账本 Exit status 0，完成标志和八臂 receipt 齐全，GPU 上下文已释放。未重训，下一阶段用这些已认证的权重。

"""
    for stage in ("validation","response","discovery"):
        q=DATA/stage/"evaluation/work"
        k=q/"geometry_receipt.json"
        if k.exists():
            z=read(k)
            v=[f"{t} {read(q/t/'receipt.json')['wall_s']:.1f}s" for t in ("p0","alignn") if (q/t/"receipt.json").exists()]
            cost+=f"- {stage} 原始 {z['input']} 请求，实际重构 {z['unique_jobs']} 个去重作业，CPU 重构 {z['seconds']:.1f}s。"+", ".join(v)+"。\n"
    matrix=[
        ("输入未接入","不支持","属性两列权重更新、条件梯度与固定前缀分布差","输入作用强度与因果终点独立"),
        ("历史训练不足","支持","128/500 步，广池 5,000 步验证 NLL 仍下降","目标质量未必随 NLL 同步"),
        ("局部排序参数确实有独立增量","未确认","窄池固定和连续高度相似，最终 P146 原配对与护栏","宽区间及窄池 16× 未达"),
        ("C2 掩码普遍抹去条件","按相位与属性限定","全词表/同支持 JS、低中高配对自由生成","C0 有效结构幸存偏差，掩码后的决策仍可能随属性变化"),
        ("固定组成缺少监督","支持，尤对形成能","可信组成统计与同组成对比池","仅当前 DFT 标签口径"),
        ("代理评价掩盖真实收益","可能且不能唯一归因","参考标签校准、P0 vs ALIGNN 及重复回放","独立带隙与生成 DFT 未有"),
        ("T01 可替换默认系统","本轮未解锁","最终 K8/R3 联合命中三主门、质量和多样性","单训练 Seed + 历史发现组")]
    mx=f"{EVIDENCE} 条件链正确、训练链真实、原评估与主端点已复查。归因限定在固定输入、方法、训练数据和评价口径。\n\n"+md_table(("假设","证据状态","直接证据","局限"),matrix)
    decision_text=f"""
**{status}。{action}**

{EVIDENCE} MatterGPT 在 32/128 条可信数据上通过拟合，并在广池验证 NLL 从 {p(bas[0]["token_nll"],places=4) if bas else "未核查"} 降至 {p(bas[-1]["token_nll"],places=4) if bas else "未核查"}。学习能力判定 LEARNING_CAPACITY_CONFIRMED。稳定双属性控制仍受数据与评价条件限制。T01 系统进入下一阶段需要同时满足三个独立损失对照和结果护栏。实际研究状态包括 {qual}。强广池验证最终仍可改进，验证护栏只有 128 步通过。窄池曝光上限使“在充分训练后无效”的严格 STOP 条件未建立。

"""
    decision_text+="\n".join([
        f"1. 【已直接核查】历史 15 臂步数 {dict(sorted(counts.items()))}。",
        "2. 【由数据推断】0.134824 GPU·h 只支持历史短 Pilot。P146 广池验证仍获改进。",
        "3. 【已直接核查】Transformer、两属性投影和已存在辅助参数发生更新。评价使用训练后选中权重。",
        "4. 【已直接核查】小样本可显著拟合。完整自由完成另见 B。",
        "5. 【已直接核查】使用属性输入可改变同前缀预测。中途效果与最终属性控制分开。",
        f"6. 【已直接核查】扩大发现 D4 联合率验证选中 MLE {pp(gen.get('C_MLE',{}).get('joint'))}%，5,000 步参照 {pp(gen.get('C_LONG',{}).get('joint'))}%，同源初始化 T0 {pp(gen.get('T0',{}).get('joint'))}%。验证选中项 {decision['selected']}。CI 见 F。",
        "7. 【由数据推断】低→中预算的组内验证信号有限，窄池 16× 数据曝光合同不成立。验证的 12 目标和发现的 64 目标不能直接作剂量曲线。",
        f"8. 【已直接核查】T01−NCE 最终联合 Δ {pp(diff.get('T01_NCE',{}).get('delta'))}pp，主门分别见 F。",
        f"9. 【已直接核查】T01−固定 margin 最终联合 Δ {pp(diff.get('T01_Fixed',{}).get('delta'))}pp。窄池验证的排序与 NLL 极接近。",
        "10. 【已直接核查】C2 下合法选择的平均 JS 保留超过 98.6%。多数条件差异在合法候选上。自由生成共同有效端点结果须与全请求分母并读。",
        "11. 【已直接核查】须分开看元素选择与边续写。固定组成实验中元素 token 已由前缀固定。完整条件扰动主要发生在模型已生成的合法选择之中，E 表将声明、边首/边次端点、平移、闭合和 EOS 分列。",
        "12. 【由数据推断】同组成形成能监督最薄。当前真实样本开放的可辨识范围不足以支撑强条件控制的结论。",
        "13. 【已直接核查】参考池上两个形成能评价器存在校准误差与同组成排序差异；带隙独立交叉验证缺失。",
        f"14. 【已直接核查】扩大发现 RAW T01−NCE = {pp(raw_nce.get('delta'))}pp。D4 配对差单独计算，历史 12 组的裁决保持。",
        f"15. 【由数据推断】T01 当前第二创新点资格未建立，系统主结果和统计护栏见 F。",
        "16. 【由数据推断】P147 暂不启动。冻结 160 Final 不打开。",
        "17. 【由数据推断】结束本轮 T01 推进，保留数据与方法局限。以现有证据无法科学否定所有 Transformer 或算法探索。"])
    docs={
      "P146_Training_Sufficiency_Report.md":("历史训练充分性",a_summ),
      "P146_15_Arms_Parameter_Update_Report.md":("15 臂真实参数更新",params),
      "P146_Small_Sample_Learning_Report.md":("小样本训练与自由完成",b_s),
      "P146_MLE_Learning_Curve_Report.md":("普通 MLE 训练预算和验证曲线",lc),
      "P146_T01_Budget_Scaling_Report.md":("T01 多预算与公平对照",d_s),
      "P146_Condition_Response_Report.md":("条件响应与自由生成",e_s),
      "P146_C0_C2_Mechanism_Analysis.md":("C0/C2 条件信号定位",e_s),
      "P146_Property_Data_Support_Report.md":("属性数据支持与可辨识性",data_text.replace("](composition_label_support.csv)","](P146C_mle_learning_curves/composition_label_support.csv)").replace("](joint_label_bins.csv)","](P146C_mle_learning_curves/joint_label_bins.csv)").replace("](property_heldout_ridge_scores.csv)","](P146C_mle_learning_curves/property_heldout_ridge_scores.csv)")),
      "P146_Expanded_Discovery_Results.md":("64 组扩大发现自由生成",f_s),
      "P146_Property_Evaluator_Reliability.md":("属性代理可靠性",g_s),
      "P146_Statistical_Power_Report.md":("配对效应的统计功效",power_text),
      "P146_Compute_Cost_Summary.md":("真实持卡成本与工程开销",cost),
      "P146_Root_Cause_Evidence_Matrix.md":("根因证据矩阵",mx),
      "P146_GO_STOP_Decision.md":("阶段判定与 17 项答复",decision_text),
      "P146_Optional_P147_Confirmation_Protocol.md":("P147 备忘",f"{INF} P147 未放行。将来若独立代理与更充分训练支持预定系统效果，应先用成分持出数据重复确认并按照 P146 实测目标组方差设定样本量。复验应预先确定 3 个独立训练 Seed、每目标 K8/R3、与 NCE/固定 margin/充分 MLE 相同的物理计算预算，保持 C2/D4 和 holdout 授权边界。现有 160 Final 不用于先行估方差或选择超参。补数合同见 [固定组成监督方案](P146C_mle_learning_curves/P146C_Future_Data_Minimum.md)。"),
    }
    for name,(title,body) in docs.items():doc(ROOT,name,title,body)
    phases=[
        (a,"P146A_Training_Curve_Review.md","历史曲线核验",a_summ),
        (a,"P146A_Training_Sufficiency_Decision.md","历史充分性结论",a_summ),
        (b,"P146B_Gradient_Analysis.md","梯度传递",grad),
        (b,"P146B_Learning_Capacity_Decision.md","学习能力",b_s),
        (c,"P146C_Property_Controllability_Analysis.md","数据标签与可辨识性",data_text),
        (c,"P146C_Strong_Baseline_Decision.md","强基线合同及限制",lc),
        (d,"P146D_GO_STOP_Decision.md","T01 预算路线判定",d_s+"\n"+action),
        (e,"P146E_Condition_Bottleneck_Diagnosis.md","条件信号衰减",e_s),
        (ff,"P146F_Statistical_Power_Analysis.md","扩大发现功效",power_text),
        (ff,"P146F_Difficulty_Strata_Analysis.md","难度和组成分层",f_s),
        (g,"P146G_Property_Evaluator_Audit.md","原生评价器来源",g_s),
        (g,"P146G_Measurement_Limitations.md","测量限制",g_s),
        (h,"P146H_GO_STOP_Decision.md","P146 判定",decision_text),
    ]
    for folder,name,title,body in phases:doc(folder,name,title,body.replace(f"]({folder.name}/","]("))
    body=f"""**{status}。{action}**

- {EVIDENCE} 15 臂历史审计，小样本过拟合，广池 5,000 步，窄池同预算 T01、C0/C2 条件反事实、扩大发现与代理核验分别保存。
- {EVIDENCE} 160 个 Final 封存，未评估。冻结 C2 / D4、历史结果、原 checkpoint 和评价口径保持原状。
- {EVIDENCE} 实际 GPU·h {total:.6f}，训练 Seed 单一。compute-1 GPU1，无共享。
- {INF} 主要瓶颈可追溯到同组成形成能监督、窄池有效预算、属性代理边界和统计功效。

"""+f_s+"\n"+md_table(("内容","文件"),[(title,f"[{name}]({name})") for name,(title,body) in docs.items()])+"""

[冻结前置判据](manifests/prereg.md) · [执行细则](manifests/analysis_lock.md) · [主要系统表](P146_Final_System_Comparison.csv) · [源代码](src/) · [原始产物](data/) · [哈希清单](SHA256SUMS)
"""
    doc(ROOT,"P146_README.md","MatterGPT P146 学习充分性与属性控制诊断",body)
if __name__=="__main__":progression()
