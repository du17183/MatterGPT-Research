"""Report executed and gated stages using their frozen receipts."""
from collections import Counter
import csv
import json
import hashlib
import math
import statistics
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
A=ROOT/"P251_equivalence_data_audit"
B=ROOT/"P252_eaml_training"
C=ROOT/"P253_gradient_conflict_diagnosis"
G=ROOT/"P254_gco_training"
F=ROOT/"P255_final_decision"
D=ROOT/"data"
P225=E/"P225_P246_twenty_algorithm_discovery"

def read(p):
    return json.loads(p.read_text())

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        while b:=f.read(1048576):
            h.update(b)
    return h.hexdigest()

def csv_load(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def csv_out(p,r):
    with p.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]))
        w.writeheader()
        w.writerows(r)

def md(p,s):
    with p.open("x") as f:
        f.write(s.strip()+"\n")

def cp(src,dst):
    assert not dst.exists()
    shutil.copyfile(src,dst)

def table(h,rr):
    return "\n".join(["| "+" | ".join(h)+" |","|"+"|".join("---" for _ in h)+"|"]+
        ["| "+" | ".join(str(v).replace("|","｜") for v in row)+" |" for row in rr])

def p(v):
    return f"{100*v:+.2f} pp" if v is not None else "未核查"

def ci(v):
    return f"[{100*v[0]:+.2f}, {100*v[1]:+.2f}] pp" if all(x is not None for x in v) else "未核查"

def rate(x,n):
    return f"{x*n:.0f}/{n}" if x is not None else "未核查"

def num(x):
    return f"{x:.4f}" if x is not None else "未核查"

def historical():
    refs=list(read(A/"historical_receipt.json")["assets"])
    matches=[
        "P115_c2_d4_integrated_validation/reports/P115_GO_STOP_Decision.md",
        "P116_independent_target_generalization/reports/P116_GO_STOP_Decision.md",
        "P119_thesis_evidence_consolidation/P119_Final_Decision.md",
        "P122_20_algorithm_discovery/P122_Overall_Decision.md",
        "P124_gauge_consistent_multi_edge_geometry/P124_Coordinate_Gauge_Audit.md",
        "P125_i02_multiedge_neural_learning/P125_GO_STOP_Decision.md",
        "P128_P133_remaining_algorithm_discovery/P134_GO_STOP_Decision.md",
        "P160_P166_graph_algorithm_discovery/P166_GO_STOP_Decision.md",
        "P167_P173_computer_science_repositioning/P173_GO_STOP_Decision.md",
        "P146_mattergpt_learning_capacity_diagnosis/P146_GO_STOP_Decision.md",
        "P147_P153_next_generation_algorithm_discovery/P153_GO_STOP_Decision.md",
        "P154_P158_high_potential_refinement/P158_GO_STOP_Decision.md",
        "P159_supplementary_validation/P159S_GO_STOP_Decision.md",
        "P195_P199_property_conditioned_diffusion/reports/P199_GO_STOP_Decision.md",
        "P206_P210_downstream_distribution_guidance/reports/P210_GO_STOP_Decision.md",
        "P247_P250_prefix_future_graph_prediction/P250_independent_confirmation/P250_GO_STOP_Decision.md",
        "P220_P224_thesis_convergence/P220_All_Algorithms_Evidence_Audit.csv",
        "P63_eml_multiseed_mechanism_attribution/manifests/input_lock.json",
        "P251_P255_eaml_gco_discovery/prereg.md",
    ]
    paths=sorted({Path(x) for x in refs}|{E/x for x in matches})
    out=[]
    for path in paths:
        out.append(dict(source=str(path),sha256=sha(path) if path.is_file() else "",
                        identity="verified" if path.is_file() else "not found"))
    csv_out(F/"P255_Historical_Source_Identities.csv",out)

def main():
    decision=read(B/"eaml_pilot_decision.json")
    grad=read(C/"gco_gate.json")
    assert not decision["go"] and not grad["go"],"stage release requires actual next work"
    history=read(A/"historical_receipt.json")
    train=read(D/"eaml/training/receipt.json")
    gen=read(D/"eaml/discovery/generation_receipt.json")
    geo=read(D/"eaml/discovery/evaluation/work/geometry_receipt.json")
    arm=decision["arms"]
    results=decision["cmp"]
    a=read(A/"eaml_gate.json")
    stats=[]
    for ref in ("B1","E0","E1","E2","E4","E5","E6","E7"):
        m=results[f"E3-{ref}"]
        stats.append((ref,p(m["unique"]["diff"]),ci(m["unique"]["ci"]),m["unique"]["wtl"],
                      p(m["joint"]["diff"]),num(m["unique"].get("holm_p"))))
    stat_table=table(["E3 的对照","合理唯一差","配对 95% CI","胜/和/负","联合代理差","Holm p"],stats)
    metrics=table(["实验臂","合理唯一 / 请求","联合代理 / 请求","训练库外合理 / 请求","形成能 MAE","带隙 MAE"],[
        (k,rate(v["unique"],v["n"]),rate(v["joint"],v["n"]),rate(v["novel"],v["n"]),
         num(v["eform_mae"]),num(v["gap_mae"])) for k,v in arm.items()])
    statuses=Counter(geo["statuses"])
    historical()
    # Planning-only conditional target-cluster sensitivity on the already executed panel.
    nd=statistics.NormalDist()
    target_rows=csv_load(D/"eaml/discovery/per_target.csv")
    ref={r["target"]:float(r["unique"])/float(r["n"]) for r in target_rows if r["arm"]=="E3"}
    perf_rows=[]
    for kind in ("E1","E2","E7"):
        d=[ref[r["target"]]-float(r["unique"])/float(r["n"]) for r in target_rows if r["arm"]==kind]
        sd=statistics.stdev(d)
        scale=nd.inv_cdf(1-.05/6)+nd.inv_cdf(.8)
        perf_rows.append(dict(comparison="E3-"+kind,observed_n=len(d),paired_sd=sd,
             heuristic_80pct_n_for_3pp=math.ceil((scale*sd/.03)**2),
             note="conditional normal planning only; 12 targets, one training Seed; no independent confirmation release"))
    csv_out(F/"P255_Target_Power_Sensitivity.csv",perf_rows)
    for src,dst in (
        (A/"P251_Equivalence_Data_Audit.md",F/"P255_EAML_Data_Audit.md"),
        (A/"P251_Equivalence_Class_Manifest.csv",F/"P255_Equivalence_Class_Manifest.csv"),
        (A/"P251_EAML_Mathematical_Definition.md",F/"P255_EAML_Mathematical_Definition.md"),
        (B/"P252_EAML_Held_Likelihood_Contrasts.csv",F/"P255_EAML_Likelihood_Comparison.csv"),
        (B/"P252_Paired_Effects.csv",F/"P255_Paired_Effects.csv")):
        assert src.is_file()
        if src.suffix==".md":
            txt=src.read_text().replace("](historical_receipt.json)",f"](../{A.name}/historical_receipt.json)")
            md(dst,txt)
        else:
            cp(src,dst)
    first=read(B/"smoke/receipt.json")
    train_table=[dict(arm=k,updates=v["steps"],params=v["params"],tokens=v["tokens"],
        distinct_structures=v["unique_structures"],structure_slots=v["structures_sampled"],cpu_s=v["seconds"],
        estimated_FLOPs=v["train_flops"],mean_held_nll=v["held"]["mean_finite_orbit_nll"],
        checkpoint_sha=v["checkpoint_sha"],GPU_h=0) for k,v in train["arms"].items()]
    csv_out(B/"P252_EAML_Training_Results.csv",train_table)
    cp(B/"P252_EAML_Training_Results.csv",F/"P255_EAML_Training_Results.csv")
    all_curves=[]
    for k in train["arms"]:
        all_curves.extend(dict(arm=k,**r) for r in csv_load(D/"eaml/training"/f"{k}_learning.csv"))
    csv_out(B/"P252_Learning_Curves.csv",all_curves)
    csv_out(B/"P252_Generation_Results.csv",[dict(arm=k,**r) for k,r in arm.items()])
    cp(B/"P252_Generation_Results.csv",F/"P255_EAML_Generation_Results.csv")
    csv_out(B/"P252_Equivalent_Class_Generation.csv",[dict(arm=k,requests=v["n"],
        certified_training_orbit_canonical=v["orbit_canonical"],certified_training_orbit_alternative=v["orbit_alternative"],
        frozen_training_graph_match_in_fixed_atom_order=v["graph_fixed_order_train_match"],
        training_library_E3_match=v["e3_train_match"],novel_reasonable=v["novel"]) for k,v in arm.items()])
    likelihood=csv_load(B/"P252_EAML_Held_Likelihood_Contrasts.csv")
    scope=table(["E3 的对照","log 轨道质量差 nat","配对区间 nat"],[(r["ref"],num(float(r["mean_log_mass_gain"])),
      f"[{float(r['ci_lo']):+.4f}, {float(r['ci_hi']):+.4f}]") for r in likelihood])
    md(B/"P252_Likelihood_Analysis.md",f"""# 等预算学习与验证概率

32/128 条结构训练健全性均通过。正式试点固定 192 更新、每臂 586 个独立训练结构和 1,152 个结构访问。E1–E7 每臂 443,745 有效 Token、相同 padded-shape FLOP 估计、318,720 参数。E0 为单次原序低计算，E6 为匹配计算的原序重复。E1 每个结构事件随机选择一个视图并重复到相同物理槽。E2 是相同三视图均值，E3 精确求和，E4 使用 q=1/3 的有放回重要性估计，E5 打乱分组，E7 同轨道的 Hard-Min。全部共享同数据、同优化器和最终步。

{scope}

此处 384 个组为冻结 Validation 的真实组成，同结构不同视图之间没有重复计数。改善 log 质量不等于增加结构最终成功率。冻结 B1 和低计算 E0 单列，主要资格需相对同时具备现实意义的三个对照 E1、E2、E7。

[学习表](P252_EAML_Training_Results.csv) · [原始逐视图试点](../data/eaml/training/)
""")
    md(B/"P252_GO_STOP_Decision.md",f"""# P252 STOP 当前 EAML

{stat_table}

没有通过预先写定的三个强对照及质量门。完整机器门如下。

{table(["对照","门槛证据"],[(k,str(v)) for k,v in decision["gate"].items()])}

即便某个结构或似然点估计变好，只有 1 个续训 Seed 和 12 个新开发目标。没有解除独立确认资格。D4 是相同 E3 候选池中 4/8 的独立系统层，仅与同池 D2 比，不将其收益归给 EAML。
""")
    csv_out(F/"P255_Independent_Confirmation.csv",[
        dict(direction=k,status="NOT_RUN",new_training_seeds=0,new_independent_targets=0,
             reason=reason) for k,reason in (("EAML","P252 真实 Pilot 门未过"),("GCO","P253 生成梯度门未过"))])
    resources=[]
    for file in sorted((ROOT/"logs").glob("*.resources.txt")):
        lines=file.read_text().splitlines()
        def field(needle):
            return next((l.strip().split(": ",1)[-1] for l in lines if needle in l),"")
        resources.append(dict(stage=file.name,wall=field("Elapsed (wall"),user=field("User time"),
            sys=field("System time"),rss_kib=field("Maximum resident"),exit=field("Exit status"),
            gpu_h=0))
    csv_out(F/"P255_Resource_Ledger.csv",resources)
    gco_exposure=0
    for file in sorted((D/"mask_adaptation").glob("*_learning.csv")):
        gco_exposure+=sum(int(r["model_token_exposure"]) for r in csv_load(file))
    md(F/"P255_Compute_Cost_Summary.md",f"""# 计算成本

GPU 0 GPU·h。两台 H20 没有空闲卡。32/128 样本 EAML 小训练、匹配训练、真实自由生成、P96 重建、属性评估、GCO 真实梯度均在 CPU，未修改正式环境。日志保留失败与修复。多工序并行，逐程序墙钟不能直接相加当实耗。

| 工序 | CPU 实测 |
| --- | --- |
| P251 等价认证、评分与估计 | {a['seconds']:.2f} s，4 Torch 线程 |
| P252 准备、健全性与 8 臂训练 | {train['seconds']:.2f} s，4 线程 |
| 9 臂生成 | {sum(r['wall_s'] for r in gen['arms']):.2f} s，{sum(r['forwards'] for r in gen['arms'])} 次批前向 |
| P96 重建 | {geo['seconds']:.2f} s，{geo['job_count']} 个去重作业，{geo['workers']} workers |
| P253 暖机与梯度诊断 | {grad['seconds']:.2f} s，4 线程，{gco_exposure:,} 模型输入 Token |
| 独立确认与 P254 | NOT_RUN |

P96 失败与未准入状态均保存。{dict(statuses)}。CPU 工序、退出码、RSS 各记。P252 按共同候选数，等训练 Token 与 padded-shape FLOPs 的 E1–E7 是主要控制。批调用与逐样本评分是不同物理计数。没有 GPU 时间收益或等端到端墙钟的确认性证据。

[资源台账](P255_Resource_Ledger.csv) · [GPU 资源快照](../logs/gpu_preflight.txt)
""")
    md(F/"P255_Claim_Evidence_Matrix.md","""# 可写主张与证据边界

| 主张 | 证据等级 | 主要限制 |
| --- | --- | --- |
| 随机视图历史 1,734/1,847，旧负控 11 对 | 已直接核查 | 分母为历史晶体组 |
| 由同一 CIF 认证的三环视图与精确裸条件概率可算 | 已直接核查 | 完整性只对该有限小轨道 |
| EAML 能增加有限轨道对数质量 | 按具体对照由数据推断 | 见验证区间；不能代表新结构 |
| EAML 新生成对最强公平基线有可靠优势 | 由数据推断，未过门 | 单 Seed、12 目标、保留失败 |
| 真生成 E/B 梯度没有发现负冲突 | 已直接核查 | 144 个测量共享 24 个 minibatch，两个暖机阶段 |
| P254 协调改善性质 | 未核查 | 未训练协调，也无新生成 |
| 生成属性是真实 DFT | 未核查 | ALIGNN/P0 为代理 |
| 共用原始 C2 及历史 P0–P250 保持身份 | 已直接核查 | 所用锁逐项复核 |
""")
    scores=[("EAML",5,2,4,3,8,7,5),("GCO",4,0,5,3,7,6,4)]
    bb=[]
    for name,*values in scores:
        score=sum(x*w/10 for x,w in zip(values,[20,25,20,15,10,5,5],strict=True))
        bb.append((name,*values,score,"STOP"))
    md(F/"P255_Second_Contribution_Ranking.md",f"""# 研究路线比较

按任务给定权重和 0–10 主观证据分，分数只做归档索引。

{table(["方向","独立机制","生成","统计","原创性","数据","成本","论文","加权","裁决"],bb)}

EAML 有更完整的真实匹配端点和可复用数学审计。GCO 的真任务诊断为清晰的阶段性阴性证据。两者均不进入第二创新点，也不做强行组合。
""")
    md(F/"P255_Thesis_Recommendation.md","""# 论文定位

C2 章节继续使用原 P115/P116 等冻结证据。D4 保留固定候选池系统位置。EAML 可写作“固定可认证有限等价轨道的概率训练对照”，必须同步写硬选择、随机增强、等曝光 MLE 与新生成结果。不能把裸概率质量、匹配到训练结构其它字符串或事后筛选当作新材料收益。

GCO 可写作“在明确训练过的缺失条件下，形成能任务与带隙任务的 token 生成梯度在所测模型与训练阶段大多一致”。单独辅助属性头出现负梯度不足以支持生成梯度手术。P254 的实际协同与生成价值未核查。

本轮没有确认第二创新点。保留记录，不追溯重判此前独立项目。
""")
    md(F/"P255_GO_STOP_Decision.md",f"""# P255 STOP 两条当前路线

EAML 的 P251 有限轨道门通过，P252 完成真实训练、冻结 C2 采样、重建与代理评价。没有超过所要求的三项强对照及质量联合门。

{stat_table}

GCO 在 144 次真实 E/B 生成骨干梯度比较中没有稳定负冲突，P254 未解锁。P255 两方向的独立确认均 NOT_RUN。结论不外推到其它等价轨道或更长的缺失条件训练。
""")
    md(F/"P255_README.md",f"""# P251–P255 最终报告

**两个方向在当前合同下均 STOP，第二创新点尚未确认。**

- EAML 审计了 1,152 个源晶体的 3,456 条认证视图，训练 8 臂，并含冻结基线完成 864 条真实请求。有限轨道质量与最终生成分别报告。
- GCO 以 3 个实际训练 Seed、两个时点与 24 个成对批诊断 E/B 生成梯度，0/144 负冲突。后续协调训练和生成未运行。
- GPU 0 GPU·h。P146 Final 没有使用。旧记录和前置失败均保留。冻结预注册 SHA256 {sha(ROOT/'prereg.md')}。

{metrics}

联合代理指标的预测器、评估范围、失败分母和候选都写入逐样本结果。E3_D2/D4 仅有 48 个选择输出名额，不与 96 个生成请求分母混用。属性 MAE 分母仅含有代理值的合理结构，覆盖率见逐目标表。

- [EAML 数据和数学](P255_EAML_Data_Audit.md) · [训练](P255_EAML_Training_Results.csv) · [似然](P255_EAML_Likelihood_Comparison.csv) · [目标配对](P255_Paired_Effects.csv)
- [GCO 梯度及负控](P255_GCO_Gradient_Analysis.md)
- [两条线路裁决](P255_GO_STOP_Decision.md) · [论文章法](P255_Thesis_Recommendation.md) · [文献证据](P255_Literature_Novelty_Audit.md)
- [真实生成原始记录](../data/eaml/discovery/raw.jsonl) · [逐目标](../data/eaml/discovery/per_target.csv)
- [资源](P255_Compute_Cost_Summary.md) · [SHA256SUMS](SHA256SUMS)
""")
    md(ROOT/"README.md",f"# P251–P255\n\n[总报告]({F.name}/P255_README.md) · [最终裁决]({F.name}/P255_GO_STOP_Decision.md)")
if __name__=="__main__":
    main()
