"""Publish a completed CPU audit without constructing scores for gated-out arms."""
import csv
import json
from pathlib import Path
from shutil import copyfile
from statistics import mean

O=Path(__file__).resolve().parents[1]
P=O/"P376_stratified_probability_validation"
C=O/"P377_teacher_computation_cost"
T=O/"P378_single_seed_training"
G=O/"P379_free_generation_evaluation"
F=O/"P380_final_decision"


def rd(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def wr(path,rows):
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    gate=json.loads((P/"gate.json").read_text())
    if gate["status"]=="PASS":
        raise SystemExit("Probability gate cleared. This publisher is only for the prespecified blocked-branch delivery.")
    cost=json.loads((C/"resource.json").read_text())
    lock=json.loads((O/"manifests/execution_lock.json").read_text())
    phases=rd(P/"P376_C2_State_Coverage.csv")
    fatal=[r for r in phases if r["gold_gate"]=="FAIL"]
    region=", ".join(f'{p["phase"]} {100*float(p["gold_delta_mean"]):+.2f} pp' for p in fatal if r_not_blank(p,"gold_delta_mean"))
    if not region:
        region="见 P376 机制和覆盖门"
    reason=f"冻结 P376 金标签或概率准入未通过。{region}。"
    arms=("B0_MLE","B1_K2","B2_Gold_Legal_Hard","B3_M01")
    blocked=[dict(arm=a,status="NOT_RUN",reason=reason) for a in arms]
    streams = [
        "Training_Results","Validation_Results","Loss_Curves","Gradient_Analysis","Compute_Cost"
    ]
    for name in streams:
        wr(T/f"P378_{name}.csv",blocked)
    checkpoints = [
        dict(role="Teacher",status="CPU_STRICT_LOADED",path=lock["teacher_path"],sha256=lock["teacher_sha256"],reason="P376/P377"),
        dict(role="Student base",status="IDENTITY_CHECKED",path=lock["student_base_path"],sha256=lock["student_base_sha256"],reason="frozen common initialization"),
        *[dict(role=a,status="NOT_RUN",path="",sha256="",reason=reason) for a in arms]
    ]
    wr(T/"P378_Checkpoint_Registry.csv",checkpoints)
    (T/"P378_GO_STOP_Decision.md").write_text(f"# P378 训练裁决\n\n**NOT_RUN。** {reason} 四臂均未初始化训练、未执行反向、未生成新 checkpoint。\n")
    gen=[dict(arm=a,decode=d,planned_requests=96,actual_requests=0,status="NOT_RUN",reason="P378 未放行")
         for a in arms for d in ("C0","C2")]
    for name in ("Generation_Manifest","C0_Generation_Results","C2_Generation_Results","RAW_Quality","Unique_Structure_Results",
                 "Property_Proxy_Results","D4_Secondary_Results","Paired_Effects","Generation_Cost"):
        records=[r for r in gen if ("C0" not in name or r["decode"]=="C0") and ("C2" not in name or r["decode"]=="C2")]
        wr(G/f"P379_{name}.csv",records)
    (G/"P379_GO_STOP_Decision.md").write_text("# P379 生成裁决\n\n**NOT_RUN。** 无 P378 训练 checkpoint，因此实际请求、重建和 D4 选择均为零。零请求没有定义的成功率，未生成 CIF。\n")
    sources = {
        "C2_State_Coverage.csv":P/"P376_C2_State_Coverage.csv",
        "Teacher_Distribution_Results.csv":P/"P376_Exact_Marginal_Reference.csv",
        "TopK_Retention_Results.csv":P/"P376_TopK_Retained_Mass.csv",
        "TV_KL_Results.csv":P/"P376_TV_KL_Results.csv",
        "Gold_Token_Mass.csv":P/"P376_Gold_Token_Mass.csv",
        "Teacher_Compute_Cost.csv":C/"P377_Teacher_Compute_Profile.csv",
        "Teacher_Cache_Analysis.md":C/"P377_Amortized_Training_Cost.md",
    }
    for name in ("Training_Protocol.md","Training_Results.csv","Validation_Results.csv","Gradient_Analysis.csv","Checkpoint_Registry.csv"):
        sources[name]=T/f"P378_{name}"
    for name in ("C0_Generation_Results.csv","C2_Generation_Results.csv","RAW_Quality_Results.csv",
                 "Unique_Structure_Results.csv","Property_Proxy_Results.csv","D4_Secondary_Results.csv","Paired_Effects.csv"):
        sources[name]=G/f"P379_{name.replace('RAW_Quality_Results','RAW_Quality')}"
    for name,path in sources.items():
        copyfile(path,O/f"P380_{name}")
    root=(O/"P380_GO_STOP_Decision.md")
    root.write_text(f"""# P380 最终裁决

**INCONCLUSIVE。当前 M01 监督合同停止进入训练和生成。** {reason} 此结论限制在当前冻结 Teacher、温度、合法分布与训练前 Gold 保护门。未运行学生训练、C0/C2 自由生成、CIF 重构及 D4，无法判断 M01 的真实结构产出。当前无证据提交为论文第二创新点。

构造和数值正确性、全覆盖和可执行的分支回退分别见 P376。实测 CPU 开销、缓存与局部完全重现见 P377。工程缓存通过的条件不能代替训练准入和独立算法收益。本轮 0 GPU·h。

保留冻结 C2、D4、D01、有序 FP64 及历史 K2 对照。后续优先 S01 真实异构调度对照，次选 R02 独立失败修复。若保留 M01 作方法研究，只可将锚定真实标签的监督另立新合同，在新开发前缀重验，不能放宽本轮阈值追溯放行。若成功，再以等时/等曝光对照分析新增机制。当前不进入三 Seed。
""")
    (F/"decision_receipt.json").write_text(json.dumps(dict(gate, P377="CPU_PROFILE_COMPLETE",
        P378="NOT_RUN",P379="NOT_RUN",P380="INCONCLUSIVE",gpu_h=0,student_updates=0,
        free_generation_requests=0),indent=2)+"\n")
    (O/"P380_Second_Contribution_Recommendation.md").write_text(
        "# 论文第二创新点\n\n当前不采用 M01。两步边缘化、99% 概率截断和自蒸馏已有直接先例。"
        "C2 动态合法分支适配能否构成新增贡献，要看它在固定计算预算下的结构端点收益。"
        "本轮只获得概率和成本实证，并触发了预设 Gold 门槛。"
        "保留 C2 作为第一创新点、D4 作为系统模块和 D01/有序 FP64 作为可复现工程优化。\n")
    (O/"P380_Compute_Cost_Summary.md").write_text(
        f"# 总资源\n\nP376、P377 均只用 CPU。P377 {cost['sampled_prefixes']} 前缀运行墙钟 {cost['wall_s']:.2f} 秒、"
        f"进程 CPU {cost['cpu_s']:.2f} 秒，未起 GPU、优化器或重建。P378/P379 使用 0。"
        "建议的 8 GPU·h 预算未使用。首步/子分支计时是 CPU，不能据此出具已通过的 H20 算时。"
        "\n\n[前向细账](P380_Teacher_Compute_Cost.csv) · [缓存与摊销](P380_Teacher_Cache_Analysis.md)\n")
    (O/"P380_Claim_Evidence_Matrix.md").write_text(f"""# 主张与证据

| 主张 | 判定 | 证据边界 |
|---|---|---|
| 动态合法支持可逐分支构造 | 直接核查 | [P376 精确概率和账本](P380_Teacher_Distribution_Results.csv)，[原生掩码](P376_stratified_probability_validation/boundary_budget_audit.csv) |
| 截断保真 | 直接核查 | [分层 TV/KL](P380_TV_KL_Results.csv)，全枚举回退必须计成本 |
| 真实标签概率质量 | 本合同触发保护门 | {region}。[逐例 Gold](P380_Gold_Token_Mass.csv) |
| 缓存复用和运行性能 | CPU 探针 | [分账](P380_Teacher_Cache_Analysis.md)，未核 H20 总成本 |
| M01 训练与 CIF 质量收益 | 未观察 | P378/P379 NOT_RUN |
| 两步边缘化和软蒸馏是新算法 | 不支持 | [公开最近工作](P380_Literature_Novelty_Audit.md) |
""")
    wr(O/"P380_Next_Research_Directions.csv",[
        dict(order=1,direction="S01 workload-aware scheduling",status="PRIORITIZE",test="real asynchronous FIFO vs fixed capacity vs weighted credits, same structure output and resources"),
        dict(order=2,direction="R02 failure-witness repair",status="BACKUP",test="blind failure cohort, request-matched and equal-compute IID"),
        dict(order=3,direction="M01 Gold-anchored soft target",status="NEW_CONTRACT_ONLY",test="new held-out development prefixes, common support, no threshold rewrite and a no-C2 soft teacher control"),
    ])
    (O/"P380_README.md").write_text(f"""# P376–P380 结果

**INCONCLUSIVE，P378/P379 NOT_RUN。** {reason} 训练前置门触发，仍完成了 CPU Teacher 成本和缓存微基准。C2、D4、D01、有序 FP64、历史 checkpoint 与 P146 Final 保持原状。GPU **0 GPU·h**。

- [P376 分层与前置裁决](P376_stratified_probability_validation/P376_GO_STOP_Decision.md)
- [P377 批量成本和缓存](P380_Teacher_Cache_Analysis.md)
- [P378 四臂和等时训练方案](P380_Training_Protocol.md)
- [P379 未执行记账](P379_free_generation_evaluation/P379_GO_STOP_Decision.md)
- [P380 论文裁决](P380_GO_STOP_Decision.md) · [最近先例](P380_Literature_Novelty_Audit.md)
- [源锁](manifests/execution_lock.json) · [独立先验合同](manifests/prereg.sha256) · [最终 SHA](SHA256SUMS)

附表中的 NOT_RUN 无任何训练、生成或物理质量分数。保留原始分支、状态、模型概率和计时。不以成功标签构造代表成功 CIF。
""")


def r_not_blank(record,name):
    return record.get(name,"")!=""


if __name__=="__main__":
    main()
