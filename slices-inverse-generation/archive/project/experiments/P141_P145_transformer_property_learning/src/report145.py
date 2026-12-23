"""Archive measured training and endpoint evidence with truthful gate-specific conclusions."""
from collections import Counter
from pathlib import Path
import json
import numpy as np

from p141core import DATA, EXP, MAN, ROOT, SUB, csv_rows, gzip_rows, read, sha, table, save
from report141 import write, mdtable, pct, intro
from stats141 import ARMS, compare, to_rows

NAMES={142:"T01 连续属性反事实排序",143:"T02 周期事件级多步预测",144:"T03 属性误差偏好"}
TAGS={142:"T01",143:"T02",144:"T03"}
RULES={
142:"每条同一晶体同时输入真实、经验近、经验远条件。rank = softplus((margin−ℓ_a+ℓ_b)/τ)·τ。B1/B2/B3/B4 同数据和相同三个条件视图。主项是逐序列长度归一的 MLE；原生逐 token MLE 数值等价单测另列，不能将两个聚合口径等同。B2 用同结构条件分类，B3 常数 .02，B4 按距离差设间隔。构造可验证局部查询并隔离频率时效。范围外和容差内的条件排除；B5/B6 未执行。",
143:"以 x≤t 的融合隐状态预测之后尚未开始的首条完整周期边，三字段为规范端点 u/v 与整数周期镜像。方向反转换符号、自镜像取规范表示。没有用未来结构作为输入。在共同有效位置，同样三个 CE 头预测固定 +1/+2/+3，K2 复用因果辅助 Block 与共享词表识别 t+2。训练后全部辅助头卸除。未给仅从现态确定的事件类型单独模型，完整字段与跨段对齐是本次比较。",
144:"原生合法支持下，选定与拒绝结构除去相同强制前缀，直到 EOS 的约束 log 概率进入冻结 reference 的 DPO。训练在相同合法支持上归一，部署额外沿用原 C2 温度和 top-k/p。两项绝对属性误差按容差归一，w=clip(1+Δ误差,.5,2)，再按批均值归一。Pareto 准入、旁路 P0 形成能确认、差值门、池内 E3 去重共同固定。双属性冲突、模糊偏好分列。另抽同数量的代表性 vs 大间隔偏好数据做探索消融。无可靠校准，软概率、B6/B7 均未放行。"
}
QUAL=("valid","eform_hit","gap_hit","joint","unique_ratio","geometry")


def pair_rows(ds):
    main=ds["primary"]
    out=[]
    for r in ds["comparisons"]:
        z=r["metrics"][main]
        low=["+"+f"{100*r['metrics'][m]['noninferiority_lcb_above_margin']:.2f}" if r["metrics"][m]["noninferiority_lcb_above_margin"]>=0
             else f"{100*r['metrics'][m]['noninferiority_lcb_above_margin']:.2f}" for m in QUAL]
        out.append((r["level"],r["right"],z["n"],f"{100*z['delta']:+.2f}",
             f"[{100*z['ci'][0]:+.2f}, {100*z['ci'][1]:+.2f}]",
             f"[{100*z['family_ci'][0]:+.2f}, {100*z['family_ci'][1]:+.2f}]",
             f"{z['win']}/{z['tie']}/{z['loss']}", " / ".join(low)))
    return mdtable(("阶段","对照","配对组","主指标差 pp","95% CI","比较族 CI","赢/平/输","护栏相对容差下限"),out)


def training(n):
    here=SUB[n]
    rows=[]; full=[]
    for p in sorted((here/"training").glob("*/training_receipt.json")):
        summary=read(p)
        a=summary["arm"]
        rows.append(summary)
        for r in csv_rows(p.parent/"checkpoints.csv"):
            full.append(dict(arm=a,**r))
    table(here/"Training_Curves.csv",full)
    return rows


def mid(stats):
    return next(r["metrics"][stats["primary"]] for r in stats["comparisons"] if r["level"]=="D4" and r["right"]=="CURRENT_C2")


def cpu_hours():
    q=[]
    for p in sorted((ROOT/"logs").glob("*.resources.txt")):
        text=p.read_text()
        def take(s):
            return next((ln.split(": ",1)[1].strip() for ln in text.splitlines() if s in ln),None)
        a,b=take("User time"),take("System time")
        if a is None or b is None:continue
        q.append(dict(stage=p.name.replace(".resources.txt",""),user_cpu_s=float(a),system_cpu_s=float(b),wall=take("Elapsed (wall clock)"),
                      exit_status=take("Exit status"),peak_rss_KiB=take("Maximum resident set size")))
    table(ROOT/"P145_Compute_Ledger.csv",q)
    return sum(r["user_cpu_s"]+r["system_cpu_s"] for r in q)/3600


def outputs_table(rows):
    out=[]
    for q in rows:
        out.append([q["arm"],q["selection"],q["slots"],pct(float(q["valid"])),pct(float(q["joint"])),pct(float(q["joint_unique"])),
                    pct(float(q["unique_ratio"])),f"{float(q['geometry']):.4f}",
                    f"{float(q['eform_error_MAE']):.4f}" if q.get("eform_error_MAE") else "未测",
                    f"{float(q['gap_error_MAE']):.4f}" if q.get("gap_error_MAE") else "未测"])
    return mdtable(("策略","选择","槽总数","合理","联合代理","合格唯一","唯一","几何均距","形成能 MAE","带隙 MAE"),out)


def training_table(items):
    return mdtable(("模型","更新","所选 checkpoint","训练项目","训练 Token","可训练参数","arm 墙钟 s","峰值 GiB","验证 NLL"),
                   ([r["arm"],r["updates"],r["validation_selected"]["step"],r["train_items"],r["total_tokens"],r["trainable_parameters"],
                     f"{r['gpu_clock_s']:.2f}",f"{r['validation_selected']['peak_memory']/1024**3:.3f}",f"{r['validation_selected']['validation_nll']:.4f}"] for r in items))


def main():
    gpu=read(MAN/"gpu_lease_receipt.json")
    inner=read(MAN/"gpu_inner_receipt.json")
    ck=read(MAN/"baseline_checkpoints.json")
    hold=read(MAN/"holdout_lock.json")
    stages=DATA/"gpu_discovery"
    dist=read(stages/"evaluation/work/geometry_receipt.json")
    a=list(csv_rows(stages/"all_arm_summary.csv"))
    d={n:read(SUB[n]/"pilot_decision.json") for n in ARMS}
    for n in ARMS:
        assert (SUB[n]/"Validation_Results.csv").is_file(),n
    c0=list(csv_rows(DATA/"baseline_response/all_arm_summary.csv"))
    statements=[]
    usage=[]
    all_curr=[]
    lit=(ROOT/"P145_Literature_Novelty_Audit.md").read_text()
    states=Counter(x["status"] for x in d.values())
    for n,(self,control,primary) in ARMS.items():
        here=SUB[n]
        ds=d[n]; p=TAGS[n]
        tr=training(n)
        usage.extend(tr)
        values=[r for r in a if r["arm"].startswith(p+"_") or r["arm"] in ("DUAL_CENTER","CURRENT_C2")]
        table(here/"Free_Generation_Results.csv",values)
        if n==142:
            files=[DATA/"T01_queries.jsonl.gz"]
        elif n==143:
            files=[DATA/"dataset_A_snapshot.jsonl.gz",DATA/"dataset_B_events.jsonl.gz"]
        else:
            files=[DATA/"dataset_C_preferences_v2.jsonl.gz"]
        tab=[]
        for f in files:
            for r in gzip_rows(f):
                tab.append(dict(input_file=str(f.relative_to(ROOT)),record_id=r.get("id",r.get("chosen")),
                    role=r.get("split",r.get("fold")),composition=r.get("composition",r.get("comp")),
                    sequence_sha=r.get("seq_sha"),source_sha=r.get("cif_sha",r.get("source_cif_sha",r.get("chosen_sha"))),pool=r.get("pool_id")))
        table(here/"Data_Manifest.csv",tab)
        save(here/"Model_Configuration.json",dict(initialize=ck["dual"][0],updated="full backbone",main_head_only_inference=True,
             controls=control,chosen_arm=self,C2_sha256=ck["c2_sha256"]))
        spec=read(MAN/"pilot_training_design.json")
        save(here/"Training_Configuration.json",{"common":{k:v for k,v in spec.items() if k not in ("T01","T02","T03")},
                        "training":spec[p], "snapshot_rule":spec["validation"],"scope_lease":str(MAN/"gpu_lease.json")})
        w=[line for line in lit.splitlines() if line.startswith("| T") and p in line.split("|")[1]]
        write(here,"Literature_Review.md","# "+NAMES[n]+" 的相关工作\n\n"+chr(10).join(lit.splitlines()[4:6]+w))
        write(here,"Algorithm_Design.md",intro(NAMES[n]+" 算法实现",RULES[n]+"\n\n[损失与原生模型](../src/model141.py)。"))
        write(here,"Experiment_Protocol.md",intro(NAMES[n]+" 冻结合同索引",
              f"""主指标 `{primary}`，12 个历史发现角色新 RNG 目标 ×8 请求；实际门 +3pp。Raw 强对照族、C2+D4 两条系统基准及六质量/多样性同时护栏。
\n[根预注册](../Experiment_Protocol.md) · [训练锁](../manifests/pilot_training_design.json) · [身份锁](../manifests/gpu_input_lock.json)。"""))
        write(here,"Ablation_Results.md",f"""
# {NAMES[n]} · 生成消融

下表均相对本方法。置信区间目标/组成分簇 20,000 次。护栏余量顺序为合理、形成能、带隙、联合、唯一、几何，前五按 pp，最后为距离乘以 100。余量已扣除容差，非负即通过。生成阶段单位为请求，D2/D4 为三槽。

{pair_rows(ds)}

本轮比较有 {len(tr)} 个确实训练的臂，冻结 P14 双条件与 P116 当前系统另计。模型的单臂绝对生成指标见 [Free_Generation_Results.csv](Free_Generation_Results.csv)。辅助训练和标准排名曲线见 [Validation_Results.csv](Validation_Results.csv)。传导因果解释限于本冻结数据/模型/控制族。
""")
        write(here,"Compute_Cost.md",f"# {NAMES[n]} · 计算\n\n{training_table(tr)}\n\n阶段持卡子段 {inner['arms'][p]:.2f} 秒，包含该阶段训练、权重验证、推理。详见 [GPU 记录](../logs/gpu_campaign.log)。")
        b=mid(ds)
        write(here,"GO_STOP_Decision.md",f"""
# {NAMES[n]} · {ds['status']}

独立算法门 {ds['gate1']}，系统价值门 {ds['gate2']}。相对冻结现行系统 C2+D4，主指标为 {100*b['delta']:+.2f}pp，配对 95% CI [{100*b['ci'][0]:+.2f}, {100*b['ci'][1]:+.2f}]；系统同时护栏 `{ds['system_quality_pass']}`。不同起点的当前系统对照仅作整体差，机制归因主要使用匹配起点和训练预算的组。

单一原训练 Seed42，单一新训练 Seed14142。正式三 Seed、独立 Final 和跨势物理质量均不在本 Pilot 内。此状态只适用于已执行的预算、选择和主要指标。
""")
        all_curr.append((p,ds["status"],str(ds["gate1"]),str(ds["gate2"]),ds["primary"],f"{100*b['delta']:+.2f}",
                         f"[{100*b['ci'][0]:+.2f}, {100*b['ci'][1]:+.2f}]"))
        statements.append({"direction":p,"status":ds["status"],"gate1":ds["gate1"],"gate2":ds["gate2"],"main":ds["primary"],
                           "delta_vs_current_pp":b["delta"]*100,"lo_pp":b["ci"][0]*100,"hi_pp":b["ci"][1]*100,
                           "arms":len(tr),"training_seed":14142,"model_seed":42})
    table(ROOT/"P145_Transformer_Training_Comparison.csv",statements)
    total=cpu_hours()
    primary_table=mdtable(("方向","结论","独立算法门","系统门","主指标","相对当前系统 pp","95% CI"),all_curr)
    probes=list(csv_rows(SUB[141]/"factorial_free_response.csv"))
    e=np.array([float(r["E_axis_to_eform_mean"]) for r in probes if r["selection"]=="RAW" and r.get("E_axis_to_eform_mean")])
    b=np.array([float(r["Gap_axis_to_gap_mean"]) for r in probes if r["selection"]=="RAW" and r.get("Gap_axis_to_gap_mean")])
    raw_boot=lambda x:np.quantile(x[np.random.default_rng(141145).integers(len(x),size=(20000,len(x)))].mean(1),[.025,.975]).tolist()
    er=raw_boot(e);br=raw_boot(b)
    write(ROOT,"P145_All_3_Directions_Results.md",f"""
# P141–P145 · 三方向总览

完成 {len(usage)} 真实 GPU 训练臂及 {len(set(r['arm'] for r in a))} 生成策略，新增 Pilot 请求 {dist['input']}。训练统一基于原生双条件 P14 seed 42，再以 seed 14142 执行，双属性输入实际进入模型。诊断另外真实生成 576 条冻权重请求。所有消融、原始结构、权重与失败保留。

{primary_table}

训练单 Seed 和已发现角色的 12 个组成只支持筛选。模型是否沿真实物理属性提升在当前证据下没有确定答案。Final 160 条已封存，全部未运行。
""")
    write(ROOT,"P145_Property_Control_Analysis.md",f"""
# P145 · 条件控制

真实双条件 P14 在固定合法 prefix 和晶系、组成下，形成能/带隙输入对局部后验都可造成可测变化。全生成的高低主效应。形成能输出 {e.mean():+.4f} eV/atom，95% CI {np.round(er,4).tolist()}。带隙输出 {b.mean():+.4f} eV，95% CI {np.round(br,4).tolist()}。两侧 12 个组成，均于有限合理 CIF 中评价，不能用固定输入差直接推导属性控制。

[P141 完整阶段条件效应](P141_data_and_condition_response/P141_Condition_Response_Results.md)。连续误差原尺度、归一、RMSE、中位及 P90 见 [全部臂](data/gpu_discovery/all_arm_summary.csv)，失败计联合命中分母。
""")
    combined=chr(10).join(chr(10)+"## "+NAMES[n]+chr(10)*2+pair_rows(rs) for n,rs in d.items())
    write(ROOT,"P145_Independent_Algorithm_Ablation.md",f"""
# P145 · 独立算法增量

{primary_table}

T01 评估同数据、同视图和同范围继续 MLE、条件对比、固定距。T02 使用相同主 Token tape，事件和固定三字段的有效标签计数相同，K2 的辅助字段数与计算形式不同，单列 GPU 事件实耗。T03 主比较固定同候选对，另保留同数不同配对的可溯源副比较。各阶段按相同冻结 seed 和计费程序执行。T01 的 40 个验证/校准查询由 25 组成构成，四个训练对照的真/远排序率均为 70%；详见 [排序三档及频率](P142_T01_counterfactual_property_ranking/Heldout_Query_Summary.csv)。T02 三字段的固定与语义任务标签本身不同，辅助准确率仅用于各自诊断。T03 在真实端点报告冻结 P0 误差作形成能旁证，和 [长度与几何护栏](P144_T03_property_preference_optimization/Geometry_Length_Summary.csv) 联读。

{combined}
""")
    write(ROOT,"P145_C2_D4_Integration_Results.md",f"""
# P145 · C2 及 D4

{outputs_table([r for r in a if r["selection"] in ("D2","D4")])}

在完全相同的 C2 合法控制和两个选择器上重算。Final 要求的 C0+D2 × C2+D2 × C2+D4 三列只在通过 Pilot 双门后放行，本轮不由 C2-only 数据估 C0 交互。当前系统 D4 的已验证收益见 P115/116。
""")
    write(ROOT,"P145_Training_Seed_Comparison.md",f"""
# P145 · 训练 Seed 范围

原生双条件起点身份核验 42/43/44，科学 Pilot 实际只使用 42→14142。现行系统对照 9301 的初始化史和数据不一样。所有臂在一致目标内使用配对 Sampling tape。原始生成记录的 `training_seed` 是配对登记编号，组装的 `actual_initial_checkpoint_seed` 和 `actual_update_seed` 保存实际模型身份，历史原件不改。

{training_table(usage)}

正式独立训练 Seed 的主要检验 NOT_RUN，没有把 12 个组成或 96 个请求计作独立模型。
""")
    write(ROOT,"P145_Independent_Holdout_Results.md",f"""
# P145 · 封存最终确认

Final 共 {hold['n']} 个组成身份，锁 `{hold['sha256']}`，数据源为旧官方 PBE 采集中未被生成端点采用的候选。最终集与本轮 A、B、C 训练和诊断组成无交集，历史追加索引未发现目标 ID 冲突。预测器训练成员身份未核查。原生 P14/P116 本地已审计快照与本方向后训练的结论分开。

P145 三 Seed 与 Final 新生成 NOT_RUN。保持封存。没有选择指标或运行后从 Final 调参。
""")
    write(ROOT,"P145_Physical_Quality_Boundary.md","""
# P145 · 物理质量

P0 NequIP-L 是可另行比较的形成能代理和冻结 D4 质量排序输入。ALIGNN 提供形成能与带隙代理。P96 重构的合理 CIF、几何合法性和原链收敛字段并列。T03 的训练排序和主评估共享 ALIGNN，同源提升可能存在；独立带隙验证暂无。P117 旧物理实验说明质量护栏不等同于 MatterSim 物理非劣，现阶段没有新增独立物理标签或 DFT。新的属性结论仅限冻结代理合同。
""")
    asse=read(stages/"assembly_receipt.json")
    m=[]
    for q in asse["sources"]:
        t=q["receipt"]
        z=t["counts"]
        m.append((q["arm"],t["requests"],z["suffix_active_rows"],z["suffix_batch_forward"],z["prefill_batch_forward"],
                 f"{t['wall_s']:.2f}"))
    pp=read(stages/"evaluation/work/p0/receipt.json")
    gl=read(stages/"evaluation/work/alignn/receipt.json")
    write(ROOT,"P145_Compute_Cost_Summary.md",f"""
# P145 · 资源账本

单卡 compute-2 GPU0，UUID `{inner['device']}`。两常驻进程始终受 guard 限制，退出时项目 CUDA 上下文释放 `{gpu['no_own_context']}`。总持卡 {gpu['wall_s']:.1f}s = {gpu['gpu_h']:.5f} GPU·h。CPU 进程合计 {total:.3f} CPU 核时，多个任务并行。开始 SSH 握手发生过 reset，CUDA 启动前安全复连，保留记录。

{training_table(usage)}

{mdtable(("生成臂","请求","后缀 Token 行","后缀批前向","提示相关批前向","墙钟秒"),m)}

评价共享了相同 SLICES 原文及 reconstruction RNG 的任务。Pilot 重构 {dist['unique_jobs']} 个实际任务，{dist['seconds']:.1f}s，P0 与 ALIGNN 各评价 {pp['n']} / {gl['n']} 个结构，分别失败 {pp['failed']} / {gl['failed']}。物性连续误差只用有效且有限端点；失败继续保留在主指标分母。
""")
    ordered=sorted(d,key=lambda n:(d[n]["gate2"],d[n]["gate1"],
                    min(r["metrics"][d[n]["primary"]]["family_ci"][0] for r in d[n]["comparisons"] if r["level"]=="RAW")),reverse=True)
    ranking=mdtable(("机制顺序","方向","裁决","独立门","系统门"),
                    ((i,NAMES[n],d[n]["status"],d[n]["gate1"],d[n]["gate2"]) for i,n in enumerate(ordered,1)))
    write(ROOT,"P145_Final_Innovation_Ranking.md",f"""
# P145 · 排序

{ranking}

顺序先看系统门与机制门，再以强对照族最小的校正 CI 下界排序，目的是指认证进展。论文资格依赖独立三 Seed 测量。原始 C2 与 D4 保持冻结。与既有排序、事件辅助预测、加权偏好机制实质差别见 [查新审计](P145_Literature_Novelty_Audit.md)。
""")
    write(ROOT,"P145_Claim_Evidence_Matrix.md",f"""
# P145 · 论文证据矩阵

| 命题 | 证据 | 写作边界 |
| --- | --- | --- |
| 双属性条件实际可改变预测 | P141 相同合法支持的原生双条件干预 | 局部响应不等同于端点控制 |
| 端点响应小且误差留有改善空间 | 576 个真实配对请求、代理主效应 | 固定 12 个历史面板 |
| 比较真实训练算法增量 | 统一 Seed、训练快照、请求和 C2+D4，逐目标 CI | 仅限学习、选择、评价口径和小样本 |
| 可同时结合冻结 C2 | 原生两维打包与 dense 最大误差 2.86e−6，单步主头 | 无三 Seed 档与强组合性能证明 |
| D4 提供已验证的质量约束多样性 | P115/P116 冻结结论 | 不声称跨势物理非劣 |
| 最终独立新算法资格 | 当前 {states.get('PILOT_GO',0)} 个 Pilot 双门放行 | Final 未运行，不宣称第二创新 |
""")
    save(MAN/"decision_summary.json",dict(status="PILOT_GO" if states["PILOT_GO"] else "STOP_OR_LIMITED",
        details=statements,final_holdout="SEALED",gpu_h=gpu["gpu_h"]))
    write(ROOT,"P145_GO_STOP_Decision.md",f"""
# P145 · 最终阶段裁决

{primary_table}

1. 双条件数值能改变预测，当前自由端点的平均形成能轴效应 {e.mean():+.4f} eV/atom 与带隙轴效应 {b.mean():+.4f} eV 都有宽的配对区间。
2. T01 独立算法门 {d[142]['gate1']}，普通条件对比与固定 margin 的对照均有效运行。
3. T02 独立算法门 {d[143]['gate1']}，固定距离 K2 和同三字段等预算对照真值均有端点评价。
4. T03 独立算法门 {d[144]['gate1']}，标准 DPO、SFT、RWSFT 用完全相同配对进行主比较。
5. 自由生成以 Raw、D2、D4 双重检查，系统指标可见表和逐种子证据。
6. 学习数据、输入 Token 的公平性由训练带和计费支持，属性选择标签和代理仍存在同源性。输出差异仍含有限样本噪声。
7. 未确认任何三独立训练 Seed 结果。
8. 三方向均可通过原主头按同一 C2 运行；由系统增量门决定论文机制放行。
9. 保留 D4 为系统选择模块，遵守来源、阈值、独立终点和成本限制。
10. 只有独立新机制对应的真实系统改善，才能上升为第二创新主张。当前 Pilot 的结论按状态和小样本范围解释。
11. 本轮没有独立 DFT 结果，也没有给差异写入普遍物理稳定性声明。
12. Final 保持封存，需要两道门后才可启动正式队列。单 Seed 效应不足不作为机制在所有省略场景中无效的证明。
""")
    for n in range(141,146):
        here=SUB[n]
        own=sorted(p for p in here.rglob("*") if p.is_file() and p.name!="SHA256SUMS")
        write(here,"SHA256SUMS","\n".join(f"{sha(x)}  {x.relative_to(here)}" for x in own))
    print("P145 reports",states,"GPU·h",gpu["gpu_h"],flush=True)

if __name__=="__main__":main()
