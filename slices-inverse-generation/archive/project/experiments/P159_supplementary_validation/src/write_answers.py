"""Quick review of all user questions, downstream of the complete measurements."""
from core159 import ROOT, MAN, csv_rows, read

out=ROOT/"S7_final_decision"
def records(path):
    return list(csv_rows(path))
def first(seq,**criteria):
    return next((x for x in seq if all(x.get(k)==v for k,v in criteria.items())),{})
def fmt(v, f=".2f"):
    return format(float(v),f) if v not in ("", None) else "未核查"
def pc(v):
    return fmt(float(v)*100)+"%" if v not in ("",None) else "未核查"
stats=read(MAN/"final_status.json")
train=records(out/"Training_Checkpoints.csv")
qu=records(out/"Arm_Quality.csv")
ab=records(out/"Paired_Quality.csv")
bench=records(out/"Paired_H20_Trials.csv")
memo=records(out/"Paired_H20_Cache_Sensitivity.csv")
trust=records(out/"Paired_Throughput.csv")
p0=records(ROOT/"P159S_End_to_End_Timing.csv")
comp=read(MAN/"compression.json")
def modeltime(ref,c="False"):
    x=first(bench,reference=ref,batch="8",compact=c,metric="wall_s")
    return pc(x.get("relative_event_minus_base"))
def hot(ref):
    return pc(first(memo,reference=ref,support_state="hot_exact_support",metric="wall_s").get("relative_event_minus_base"))
def endpoint(ref,metric="valid",subset="RAW"):
    x=first(ab,scope="screen159501",control=ref,event="E2",selection=subset,metric=metric)
    return pc(x.get("absolute_event_minus_base"))
def thermal(ref):
    r=first(trust,baseline=ref,mode="cold_independent_batch")
    return (f"{r['paired_blocks']} 对，{pc(r.get('relative'))}（95% CI {pc(r.get('relative_low95'))} 至 {pc(r.get('relative_high95'))}）"
            if r else "未核查")
def crop(arm):
    rows=[r for r in p0 if r.get("arm")==arm and r["mode"]=="cold_independent_batch"]
    if not rows:
        return "未核查"
    return pc(sum(float(x["reconstruction_wall"]) for x in rows)/sum(float(x["wall"]) for x in rows))
ans = [
    ("训练预算", "名义等 FLOPs 采用同一矩阵运算量模型与最近快照。等曝光另列，实测计时独立。", "../P159S_Fair_Training_Comparison.md"),
    ("等结构曝光", "同曝光时 E2 验证 NLL 更低。独立筛查上 E2 − E1 的 RAW 合理率为 "+endpoint("E1")+"（绝对差）。", "../P159S_Fair_Training_Comparison.md"),
    ("等 FLOPs", "E2 − E1C 的 RAW 合理率为 "+endpoint("E1C")+"、D4 联合代理命中为 "+endpoint("E1C","joint","D4")+"（绝对差）。", "../P159S_Quality_Noninferiority_Results.csv"),
    ("最近压缩率 BPE 计算效率", "E2 对 BWC 的静态 batch8 时间变化 "+modeltime("BWC")+"，完全同支持缓存热路径 "+hot("BWC")+"。", "../P159S_H20_Performance_Analysis.md"),
    ("周期语义独立收益", "已测试网格未满足双压缩约束，当前无法单独归因超出压缩的收益。", "../S2_compression_matched_bpe/P159S2_BPE_vs_Event_Results.md"),
    ("三个事件字段的贡献", "完整字段链的独立增益未获得正式支持，冻结 C2 保持所有臂的原词转移检查。", "../P159S_Event_Conditional_Contribution.md"),
    ("移除条件关系", "A1 的教师强制联合正确率相对 A0 上升约 3.06 和 3.50 个百分点，分别对应 Seed 159501 与 159502。", "../P159S_Event_Field_Ablation.csv"),
    ("七项非劣", stats["gates"]["3"], "../S6_quality_noninferiority/P159S6_Noninferiority_Decision.md"),
    ("H20 模型速度", "E2 对普通 BPE 的静态 batch8 时间变化 "+modeltime("E1C")+"，同支持缓存热路径 "+hot("E1C")+"。", "../P159S_H20_Performance_Analysis.md"),
    ("加速传递", stats["gates"]["4"], "../P159S_CPU_GPU_Critical_Path.md"),
    ("CPU 重建占比", "冷运行的墙钟中，E1C "+crop("E1C")+"，BWC "+crop("BWC")+"，E2 "+crop("E2")+"。", "../P159S_CPU_GPU_Critical_Path.md"),
    ("每分钟合格唯一 CIF", "E2 对 E1C "+thermal("E1C")+"；E2 对 BWC "+thermal("BWC")+"。", "../P159S_Qualified_Unique_Throughput.csv"),
    ("训练速度", "相同曝光的两个 Seed 上，E2 的估算 FLOPs 约少四成，两组实测更新循环花时均增加。", "../P159S_Fair_Training_Comparison.md"),
    ("质量—效率", "压缩、独立合理率、H20 解码时间和冷部署吞吐见相同模型的观测图。", "../S2_compression_matched_bpe/figures/P159S2_Compression_Tradeoffs.pdf"),
    ("原创性", "固定周期边回写原 C2 有适用域内的工程区别。以边为中心的生成和两个层次的解码各有直接先例。", "../P159S_Literature_Novelty_Audit.md"),
    ("P160", stats["status"]+"。当前不放行。", "../P159S_GO_STOP_Decision.md"),
    ("论文保留", "固定原词的可逆编码、C2 兼容性和限定运行策略下的 H20 效率证据，第一创新 A1/C2 冻结。", "../P159S_Algorithm_Contribution_Boundary.md"),
]
with (out/"Answers_to_Research_Questions.md").open("x") as w:
    w.write("# P159-S 研究问题索引\n\n")
    for i,(name,conclusion,p) in enumerate(ans,1):
        w.write(f"{i}. **{name}**。{conclusion} [证据]({p})\n")
