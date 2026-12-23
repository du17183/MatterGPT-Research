"""Generate evidence-bound reports from sealed-run receipts."""
import csv
import json
from pathlib import Path
from codec184 import ROOT, dump, write_csv, sha, OLD

PH = ROOT/"P184_independent_generation"


def records(p):
    return list(csv.DictReader(p.open()))


def md(file, text):
    (ROOT/file).write_text(text.strip()+"\n")


def count(x,N=512):
    return f"{x}/{N}（{int(x)/N:.1%}）"


def ci(r):
    return f"{float(r['effect'])*100:+.2f} pp，95% CI [{100*float(r['ci95_low']):+.2f}, {100*float(r['ci95_high']):+.2f}] pp"


def pct(r):
    return f"{float(r['effect']):+.1%}，95% CI [{float(r['ci95_low']):+.1%}, {float(r['ci95_high']):+.1%}]"


def main():
    outcome=json.loads((PH/"outcome.json").read_text())
    solver=json.loads((ROOT/"data/solver_audit.json").read_text())
    schedule=json.loads((ROOT/"data/schedule_lock.json").read_text())
    rec={r["arm"]:r for r in outcome["totals"]}
    ledger=records(ROOT/"P183_gpu_training/GPU_Ledger.csv")
    hold=sum(float(x["GPU_hours"]) for x in ledger)
    align=records(ROOT/"P184_Quality_Comparison.csv")
    idx={(r["left"],r["right"],r["metric"]):r for r in align}
    cost={x["arm"]:x for x in records(ROOT/"P184_Inference_Cost_Comparison.csv")}
    val=lambda a,b,m:idx[a,b,m]
    cif=val("B6","B1","valid")
    uni=val("B6","B1","unique")
    geo=val("B6","B1","relative_geometry")
    thr=val("B6","B1","relative_unique_throughput_stage_sum")
    early=val("B6","B4","valid")
    early_uni=val("B6","B4","unique")
    hits=val("B6","B4","relative_unique_throughput_stage_sum")
    assert float(cif["simultaneous95_low"]) < -.02
    sec={x["solver"]:float(x["total_ms"]) for x in solver["runtime"]}
    by={}
    for row in records(ROOT/"P184_Independent_Generation_Results.csv"):
        by.setdefault(row["arm"],[]).append(row)
    graph_infer=[]
    for arm, rows in by.items():
        s=lambda k:sum(float(r[k]) for r in rows)
        graph_infer.append(dict(arm=arm,groups=len(rows),calls=int(s("physical_forward")),
             proposals=int(s("proposal_count")),gauge_search_calls=int(s("check_count")),
             gauge_refusals=int(s("gauge_rejections")),online_solver_s=s("eq_solve_s"),
             final_solver_s=s("terminal_solve_s"),e2_classes_provisional=int(s("E2_classes_provisional")),
             e2_uncertain=int(s("E2_uncertain_comparisons")),graph_different_from_target=int(s("E2_diff_from_source"))))
    write_csv(PH/"P184_Graph_Compute_Totals.csv",graph_infer)
    gi={r["arm"]:r for r in graph_infer}
    real_solver=(1-gi["B6"]["online_solver_s"]/gi["B5"]["online_solver_s"])
    evidence=[]
    for r in records(PH/"P184_Graph_Distribution_Per_Request.csv"):
        evidence.append(r)
    defs=["m","degree_mean","graph_parallel","self_image","quotient_components","rank","max_abs_gain","nonzero_cycle_mean"]
    d=[]
    for a in (*rec,"REAL_REFERENCE"):
        q=[r for r in evidence if r["arm"]==a and (r["passed"]=="True" or a=="REAL_REFERENCE")]
        def number(x):
            return 1. if x=="True" else 0. if x=="False" else float(x)
        d.append(dict(arm=a,N=len(q),scope="native/C2 accepted only" if a!="REAL_REFERENCE" else "64 certified graph references",
                      **{k:sum(number(r[k]) for r in q)/len(q) for k in defs},
                      rank0=sum(r["rank"]=="0" for r in q),rank1=sum(r["rank"]=="1" for r in q),rank2=sum(r["rank"]=="2" for r in q),rank3=sum(r["rank"]=="3" for r in q)))
    write_csv(PH/"P184_Graph_Distribution_Summary.csv",d)
    tbl=["| 臂 | 原生+C2 | 合理 CIF | 合理唯一 CIF |", "|---|---:|---:|---:|"]
    for a,r in rec.items():
        tbl.append(f"| {a} | {count(r['accepted'])} | {count(r['reasonable_CIF'])} | {count(r['E3_unique'])} |")
    tbl.append("| B0 | NOT_RUN | NOT_RUN | NOT_RUN |")
    table="\n".join(tbl)
    qrows=[
        (1,"固定原始代表消除了 P179 平行边的反向支持缺口。","P180 两种表示全量回放"),
        (2,"B2 的验证事件准确率更高，但独立生成未体现相对 B1 的优势。","P183 曲线、P184 端点"),
        (3,"基本闭环长度上界为 n，数据域 n≤20，历史最大绝对标签 7。","P180 数学定义和分布"),
        (4,"24,324 个认证图及 toy 合法状态无漏出。域外节点、计数和其它晶格基未获保证。","P180 和 P182 支持表"),
        (5,"固定基完整坐标盒下 GFS 判定通过。","P181 证明"),
        (6,"6/6 默认代表拒绝已恢复。","P181 单例读出"),
        (7,"442 图与 SMT 一致，其中 151 个能精确枚举并一致。","P181 求解明细"),
        (8,"12,136 个增量前缀决定相同，真实 B5/B6 512/512 输出相同。","P181、P184"),
        (9,f"CPU 逐事件累计节省 {1-sec['S5_event_prefix']/sec['S4_prefix']:.1%}，真实生成在线求解累计节省 {real_solver:.1%}。","CPU 微基准和实际生成求解计数"),
        (10,"终端 GFS 恢复部分扩展模型候选，原生通过由 "+str(rec["B2"]["accepted"])+" 上升至 "+str(rec["B4"]["accepted"])+"。","B2/B4"),
        (11,"提前约束相对简单终端投影的合理 CIF 差为 "+ci(early)+"。其相对 B1 仍有质量差。","B6/B4，B6/B1"),
        (12,"B1 的独立合理 CIF 为 "+count(rec["B1"]["reasonable_CIF"])+"，为本轮强对照。","B1 正式 Discovery"),
        (13,"B6 对 B1 合理 CIF 差为 "+ci(cif)+"。","P184 预注册护栏"),
        (14,"B3/B4 原生+C2 数为 "+str(rec["B3"]["accepted"])+" 和 "+str(rec["B4"]["accepted"])+"，生成端耗时分账；不同可行代表的三维质量单独报告。","P184 消融"),
        (15,"合理 CIF 的 −2 pp 预注册非劣门未通过。","P184 质量比较"),
        (16,"唯一结构差为 "+ci(uni)+"。同组成几何距离仅在双臂均可评估的目标中计算。","P184 结构级证据"),
        (17,"冻结 MatterGPT 默认必须给出额外连续性质与晶系。公平固定组成比较未建成，B0 NOT_RUN。","P183 架构审计"),
        (18,"模型 FLOPs 和重建复算时间的共同预算结果见质量表。可用的吞吐是重放估计 "+pct(thr)+"。","P184 共同预算及成本"),
        (19,"属性条件扩展 NOT_RUN。","未通过基础放行门"),
        (20,"有边界明确的表示修复和逐事件差分约束复用证据。独立生成优势不足。","P184 原创性审计"),
        (21,"当前 GF-Diff 不进入论文第二创新点。","预注册 Gate 1/Gate 2"),
        (22,"无需申请正式三 Seed 确认。","单 Seed 已显示基线护栏未过，非最终普遍负结论"),
    ]
    write_csv(ROOT/"P184_Claim_Evidence_Matrix.csv",[dict(question=n,conclusion=t,evidence=e) for n,t,e in qrows])
    md("P184_GO_STOP_Decision.md",f"""
# STOP

Gate 0 正确性通过。B6 在真实数据保有与 B5 完全相同的已验证样本路径，说明加速可以确信来自求解实现。反向约束比 B4 终端投影多通过部分候选，B6 对 B4 的合理 CIF 差 {ci(early)}，唯一合理率差 {ci(early_uni)}。对 B1 的合理 CIF 差却为 **{ci(cif)}**，合理唯一率差为 **{ci(uni)}**。合理率同时区间下界 {float(cif['simultaneous95_low']):+.1%}，低于合同 −2pp。阶段式时间估计的吞吐差 {pct(thr)}，仍需在同样质量下才有部署意义。受限于当前单训练 Seed、固定组成条件及有限事件方案，裁决适用于所测实现。

{table}

两条学习曲线均完成 6,000 次训练更新。全队列 64 个新模型未见组成，每臂 512 个请求。验证预算选择 B1 {schedule['B1']['schedule']} 步及 B2 {schedule['B2']['schedule']} 步，匹配更新的曲线另列。等前向 FLOPs 与估计的共同时钟见 [质量表](P184_Quality_Comparison.csv)。同组成几何差在 {geo['pairs']} 个可配对组成上计算，见同一张表。推理先过原生和 C2，然后用冻结的 P96，失败均保留在 512 分母中。

保留论文中的表示修复和图约束求解消融。旧 P179、C2、D4 与 P96 未修改。B0、双属性和三 Seed 扩展 NOT_RUN，未触动 P146 的 Final。没有给 DFT 或真实属性提升结论。
""")
    md("P184_Algorithm_Ablation.md",f"""
# 四项消融

1. **固定 vs 扩展**。完整森林代表保留信息，但以当前去噪模型，扩展状态内的重复事件失败和终端不可行均有实际成本。B1 原生+C2 {rec['B1']['accepted']}，B2 {rec['B2']['accepted']}，B4 {rec['B4']['accepted']}。
2. **SMT vs GFS**。使用 B2 同一原始提议。终端检查本身 B3 {gi['B3']['final_solver_s']:.3f}s，B4 {gi['B4']['final_solver_s']:.3f}s。{outcome['matches_SMT_GFS_native']}/512 最终原生状态匹配。解可能选择不同整数势，每个输出保持原图在同一固定代表轨道内。
3. **终端 vs 反向**。B4 与 B6 共享 B2 权重及步数。B6 提前拒绝 {gi['B6']['gauge_refusals']} 个事件提议，原生+C2 由 {rec['B4']['accepted']} 达到 {rec['B6']['accepted']}。合理 CIF 差 {ci(early)}。吞吐估计差 {pct(hits)}。该效应没有弥补相对 B1 的质量差。
4. **完整重算 vs 增量**。完全相同的 {outcome['matched_B5_B6']} 条反向图与读出结果，保留 CPU 独立计时。在线可行性检查 B5 {gi['B5']['online_solver_s']:.4f}s、B6 {gi['B6']['online_solver_s']:.4f}s，减少 {real_solver:.1%}。首次冷启动与 P96 时间分离，不把零耗时缓存当成速度收益。
""")
    md("P183_gpu_training/P183_GO_STOP_Decision.md","""
# P183 PASS（完成 Pilot 训练）

两臂 32/128 规模学习条件通过，正式曲线各 6,000 次。Validation 内检查 3 个权重、4 种反向步数。扩展代表可提高 teacher-forced 的联合事件准确率，尚需 Discovery 的自由生成裁决。Seed 18002 不执行，由 P184 的 B1 质量护栏决定。
""")
    timer=json.loads((PH/"p96_shared_recovery/receipt.json").read_text())
    md("P184_Compute_Cost_Summary.md",f"""
# 资源与计费

- GPU 全部在 compute-1。B1 用 1 卡，B2 用 5 卡，验证和生成用 1 卡。合计 {hold:.5f} GPU·h，包含加载失败的 {float(ledger[2]['hold_seconds']):.2f} 秒。各卡 UUID、实际开始与释放见 [持卡台账](P183_gpu_training/GPU_Ledger.csv)。
- B1/B2 1 个训练 Seed，各 192,000 次正式曝光和 17,920 次小样本曝光。64 个目标正向批调用 B1 为 {gi['B1']['calls']} 次，B2/B3/B4/B5/B6 各 {gi['B6']['calls']} 次。独立生成同组单批同时覆盖八条请求，原始记录中的 `forwards` 字段计单请求揭示事件，GPU 次数以 `physical_batch_forwards` 为准。
- 16 个常驻 P96 CPU worker，预热 {timer['prewarm_wall_s']:.1f}s，恢复入口整体 {timer['total_wall_s']:.1f}s。初始版本因冷启动守卫退出，5 条完成证据严格复用。保护阈值、资源、复用条件见 [恢复合同](cpu_reconstruction_recovery_contract.md)。
- 等端到端时间给按实际测量作业时长的固定 16 worker 排程重放。未另做独立冷/热端到端速度实验。模型 FLOPs 只用主要矩阵乘算术估计。按等预算保留完整组成块，与每臂候选固定量分别报告。
""")
    md("P184_README.md",f"""
# P180–P184 GF-Diff

**STOP，当前方案不作为第二创新点。** 固定代表修复了 P179 的硬支持缺口。差分约束求解通过 CPU 真值核对，两种代表均完成实际 H20 训练和独立周期图生成。新增反向约束相对终端 GFS 有局部增量，最终合理率输给固定代表 B1。

{table}

B6 对 B1 合理 CIF {ci(cif)}。B6 对 B4 合理 CIF {ci(early)}。实际 GPU {hold:.5f} GPU·h。B0 保持 NOT_RUN，冻结 MatterGPT 需要与固定组成任务不同的额外输入。属性扩展及第二和第三训练 Seed 未放行。

- [裁决和护栏](P184_GO_STOP_Decision.md) · [22 问证据表](P184_Claim_Evidence_Matrix.csv) · [质量与共同预算](P184_Quality_Comparison.csv)
- [反向支持](P184_P179_Blocker_Resolution.md) · [CPU 正确性](P184_Gauge_Solver_Correctness.csv) · [反向分布](P184_Exact_Probability_Verification.md)
- [完整学习曲线](P184_Training_Learning_Curves.csv) · [逐请求 CIF](P184_CIF_Reconstruction_Results.csv) · [GPU 和 CPU 台账](P184_Compute_Cost_Summary.md)
- [算法消融](P184_Algorithm_Ablation.md) · [相关工作](P184_Literature_Novelty_Audit.md) · [预注册](prereg.md)
""")
if __name__=="__main__":
    main()
