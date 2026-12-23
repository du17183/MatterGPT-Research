"""Render final P159-S artifacts from stored measurements after the queues close."""
from collections import Counter, defaultdict
from pathlib import Path
from shutil import copyfile
from statistics import mean, median, stdev
import re
import csv as csv_module
import io
import json

from core159 import DATA, MAN, ROOT, csv_rows, read, table, sha, save
from stats import ANALYSIS, METRICS

DIRECTORIES = [next(ROOT.glob(f"S{i}_*")) for i in range(8)]
BUDGETS = [None, 5, 3, 4, 1, 1, 2, None]
CAP = 16.
AIMS = [
    "历史身份、原词支持域、C2 兼容性和划分",
    "普通 BPE 对 N07 的等曝光与估算等 FLOPs 比较",
    "普通 BPE 的双压缩率约束与最近词表实测",
    "完整事件与五种字段训练控制",
    "H20 上 FP32、同批包装、配对模型计时",
    "固定 K8/R3 的冷端到端流水线和臂内精确复用",
    "独立组质量、样本量和七项非劣护栏",
    "最终门槛、计费台账与论文贡献边界",
]

def records(path):
    if path.is_file():
        return list(csv_rows(path))
    return []

def write(path, body):
    wanted=body.rstrip()+"\n"
    if path.exists():
        assert path.read_text()==wanted,path
        return
    with path.open("x") as w:
        w.write(wanted)

def md(path, title, body):
    if path.name in ("P159S4_H20_Performance_Decision.md","P159S5_CPU_Worker_Analysis.md",
                      "P159S5_Critical_Path_Analysis.md","P159S5_System_Performance_Decision.md"):
        body=re.sub(r"\]\((P159S_H20_Inference_Results\.csv|manifests/[^)]+|S7_final_decision/[^)]+)\)",r"](../\1)",body)
    write(path, "# " + title + "\n\n" + body)

def same(a, b):
    if a.is_file():
        if b.exists():
            if a.read_bytes()!=b.read_bytes():
                def rows(path):
                    return Counter(tuple(sorted(r.items())) for r in csv_rows(path))
                assert a.suffix==b.suffix==".csv" and rows(a)==rows(b),(a,b)
            return
        copyfile(a,b)
    else:
        table(b, [dict(status="UNAVAILABLE", expected_source=str(a))])

def csv(path, rows):
    out=rows or [dict(status="UNAVAILABLE",note="See report and lease logs")]
    if path.exists():
        sample=io.StringIO(newline="")
        fields=list(dict.fromkeys(k for r in out for k in r))
        serializer=csv_module.DictWriter(sample,fields)
        serializer.writeheader()
        serializer.writerows(out)
        assert path.read_bytes()==sample.getvalue().encode(),path
        return
    table(path,out)

def filename(path):
    return str(path.relative_to(ROOT))

def pct(x, digits=2, sign=False):
    if x is None or str(x) == "":
        return "未核查"
    return f"{float(x) * 100:{'+' if sign else ''}.{digits}f}%"

def n(x, digits=2):
    if x is None or str(x) == "":
        return "未核查"
    return f"{float(x):.{digits}f}"

def ratio(x, y):
    return float(x)/float(y) - 1.

def choose(rows, **fields):
    return [r for r in rows if all(r.get(k) == v for k, v in fields.items())]

def matrix(header, rows):
    return "\n".join(("| " + " | ".join(header) + " |",
                      "| " + " | ".join(["---"] * len(header)) + " |",
                      *["| " + " | ".join(str(v) for v in r) + " |" for r in rows]))

def describe():
    models = records(ANALYSIS / "Training_Checkpoints.csv")
    curves = records(ANALYSIS / "Training_Curves.csv")
    quality = records(ANALYSIS / "Arm_Quality.csv")
    pairs = records(ANALYSIS / "Paired_Quality.csv")
    selected = records(ROOT / "P159S_Quality_Noninferiority_Results.csv")
    hardware = records(DIRECTORIES[4] / "P159S4_H20_Batch_Comparison.csv")
    hw_pairs = records(ANALYSIS / "Paired_H20_Trials.csv")
    c_pairs = records(ANALYSIS / "Paired_H20_Cache_Sensitivity.csv")
    end_to_end = records(ROOT / "P159S_End_to_End_Timing.csv")
    stage5 = [r for r in end_to_end if r.get("mode") == "cold_independent_batch"]
    throughput = records(ROOT / "P159S_Qualified_Unique_Throughput.csv")
    t_pairs = records(ANALYSIS / "Paired_Throughput.csv")
    comp = read(MAN / "compression.json")
    power = read(MAN / "power.json")
    cpu = read(MAN / "cpu_quality_delivery.json") if (MAN / "cpu_quality_delivery.json").is_file() else {}
    leases = [{"job": p.name.removesuffix("_receipt_gpu.json"), **read(p)} for p in sorted(MAN.glob("*_receipt_gpu.json"))]
    total = sum(x["wall_s"] for x in leases)/3600.
    gates = {}
    assert total <= CAP
    md(DIRECTORIES[0] / "Historical_Audit.md", "历史身份与正确性", (
        "P159/P158/P153 三个目录的 SHA 清单共核对 52,272 个条目。归档 B0–B3 与源文件身份见 "
        "[historical_audit.json](../manifests/historical_audit.json) 和 [Source_Identity.csv](Source_Identity.csv)。"
        "P159 冻结证书登记 24,324 条支持域记录。A0–A5 在同一个冻结 checkpoint 上重放原词转移，CPU 通过 6 类适配检查。"
        "\n\nS6 入组在同一已校验 MP-20 发布版 val/test 内，与训练、历史发现和整个 Alexandria B 按组成排除重叠。"
        "没有读旧 Final 清单。每个新权重由统计入口逐一重算 SHA256。\n\n"
        "故障记录中，第一次历史检查因并行校验尚未完成而触发断言，随后完成一致性核对。该尝试没有分配 CUDA。"
        "[排除与配置](../manifests/fresh_screen_receipt.json)"))
    gates["0"] = "PASS（冻结支持域与本轮适配测试）"

    mfields = ("seed", "model_alias", "kind", "field_mode", "checkpoint_rule", "updates", "exposures", "raw_tokens",
               "encoded_tokens", "forward_flops", "backward_flops", "optimizer_flops", "cumulative_compute", "loop_s",
               "cuda_event_s", "validation_sequence_nll", "validation_raw_nll", "best_validation_step", "best_validation_nll",
               "peak_allocated_bytes", "peak_reserved_bytes", "parameters", "path", "sha256")
    train_rows = [{k:r.get(k) for k in mfields} for r in models if r.get("model_alias") in ("E0", "E1", "E1C", "E2", "E3")]
    csv(ROOT / "P159S_Equal_Compute_BPE_Results.csv", train_rows)
    csv(DIRECTORIES[1] / "P159S1_Equal_Compute_Training.csv", train_rows)
    compare = []
    matched = []
    for seed in ("159501", "159502"):
        s = {x["model_alias"]: x for x in choose(models, seed=seed)}
        for a, b, label in (("E1","E2","同曝光"),("E1C","E2","等 FLOPs 事件预算"),("E1","E3","等 FLOPs BPE 预算"),
                             ("BWC","E2","最近 BPE 等 FLOPs"),("BW","E2","最近 BPE 同曝光")):
            if a not in s or b not in s:
                continue
            f = ratio(s[b]["cumulative_compute"], s[a]["cumulative_compute"])
            if "等 FLOPs" in label:
                matched.append(abs(f) <= .05)
            compare.append([seed, f"{a} → {b}",label,n(s[a]["exposures"],0)+" → "+n(s[b]["exposures"],0),
                pct(f,3,True),pct(ratio(s[b]["loop_s"],s[a]["loop_s"]),2,True),
                n(s[a]["validation_sequence_nll"])+" → "+n(s[b]["validation_sequence_nll"])])
    tr = matrix(["训练 Seed","对照","预算","结构曝光","估算 FLOPs 差","实测更新循环时间差","验证 NLL/原始序列"], compare)
    fair = ("E0 为历史归档。E1、E2 均完成 24 轮。E1C 截取 E1 于 E2 的估算计算量，E3 截取 E2 于 E1 的估算计算量。"
        "BW/BWC 使用本轮最近的普通 BPE。固定批结构顺序、AdamW、学习率函数、最大原词窗口、共享骨架和单词共同初始化。\n\n"
        +tr+"\n\nFLOPs 按实测批形和词表带宽计入被填充位置、主干矩阵与局部读出。反传为正向的两倍估算，"
        "优化器为每参数 15 次操作估算。CUDA profiler 只报告支持的算子，其结果供算子与调度诊断。"
        "循环秒数为含设备同步的实测逐更新之和，GPU 租用另含常驻、验证与 I/O。\n\n"
        "训练终点在独立生成和下游评价之前锁定。E2 的延长训练未自动采用最优验证点。"
        "若端点曲线在后半程回升，应把同算力结果理解为当前冻结训练政策的结果。")
    md(ROOT / "P159S_Fair_Training_Comparison.md", "按曝光与按计算的公平训练", fair)
    md(DIRECTORIES[1] / "P159S1_Training_Fairness_Report.md", "公平训练报告", fair)
    csv(DIRECTORIES[1] / "P159S1_Training_Learning_Curves.csv", choose(curves, arm="E1")+choose(curves, arm="E2"))
    md(DIRECTORIES[1] / "P159S1_Initialization_Audit.md", "初始化身份", (
        "两档估算预算使用同一源训练轨迹上的锁定快照。每个 Seed 的共享主干根据原始张量字节串计算 SHA。"
        "BPE/事件的共同单原词嵌入由原词 ID 对齐初始化，BPE 合并词采用同标准差的独立初始化，"
        "输入和输出词表均 tied。近压缩 BPE 的新增词行单独计入总参数。"
        "[训练身份](../S7_final_decision/Training_Checkpoints.csv)"))
    gates["1"] = "按预注册 FLOPs 模型匹配，真实算子总量与训练时间不同" if len(matched)==6 and all(matched) else "INCONCLUSIVE"
    md(DIRECTORIES[1] / "P159S1_GO_STOP_Decision.md", "S1 裁决", gates["1"]+"。\n\n"+fair)

    grid = records(DIRECTORIES[2] / "P159S2_Compression_Matching.csv")
    csv(ROOT / "P159S_Compression_Matched_BPE_Results.csv", [dict(r,row_kind="tokenizer_validation_grid") for r in grid]+
        [dict(r, row_kind="downstream_quality") for r in quality if r.get("arm") in ("BW","BWC","E1C","E2")])
    vocab_rows = [{k:r.get(k) for k in ("seed","model_alias","vocab","embedding_rows","parameters","total_embedding_parameters",
                                       "output_head_extra_parameters","tokenizer_sha256","expansions_sha256","pad_id","bos_id")}
                  for r in models if r.get("seed") in ("159501","159502")]
    csv(ROOT / "P159S_Vocabulary_And_Parameter_Comparison.csv", vocab_rows)
    csv(DIRECTORIES[2] / "P159S2_Vocabulary_Comparison.csv", vocab_rows)
    cp = comp["selected"]
    compression = (f"普通 BPE 使用 {comp['training']:,} 个 Train 结构拟合，{comp['validation']:,} 个 Validation 结构选词表。"
        f"事件的平均逐样本长度比 {comp['event_mean_r']:.6f}，最近 BPE 为 {cp['mean_r']:.6f}（{pct(cp['rel_mean_r'],2,True)}）。"
        f"平均编码长度 {comp['event_mean_length']:.2f} 对 {cp['mean_length']:.2f}，P95 长度 {comp['event_p95']:.1f} 对 {cp['p95_length']:.1f}"
        f"（BPE {pct(cp['rel_p95_length'],2,True)}）。实际使用 {cp['active_vocab']} 个活动词。普通词表扫描未同时满足平均比例 ±2% 和 P95 ±5%。"
        "\n\nBW/BWC 是最近可执行的统计分词对照。与它的实测差异同时包含词表和尾部压缩差异。")
    md(DIRECTORIES[2] / "P159S2_BPE_vs_Event_Results.md", "普通 BPE 与固定周期事件", compression)
    md(DIRECTORIES[2] / "P159S2_GO_STOP_Decision.md", "S2 裁决", "CLOSEST_ONLY，严格压缩匹配门未通过。\n\n"+compression)

    fields = [r for r in models if r.get("model_alias") in ("E2","A1","A2","A3","A4","A5") and r["checkpoint_rule"]=="same_exposure"]
    f_keys = ("seed","model_alias","field_mode","validation_sequence_nll","validation_raw_nll","f1_acc","f2_acc","f3_acc",
              "joint_event_acc","edge_v_nll","edge_n_nll","edges","parameters","updates","sha256")
    field_rows = [{k: r.get(k) for k in f_keys} for r in fields]
    csv(DIRECTORIES[3] / "P159S3_Field_Prediction_Results.csv", field_rows)
    field_c = [x for x in pairs if x.get("contrast") == "field_ablation"]
    csv(ROOT / "P159S_Event_Field_Ablation.csv", [dict(x,row_kind="teacher_forced") for x in field_rows]+
        [dict(x,row_kind="paired_free_generation") for x in field_c])
    csv(DIRECTORIES[3] / "P159S3_Field_Ablation_Results.csv", field_c)
    csv(DIRECTORIES[3] / "P159S3_Free_Generation_Comparison.csv",
        [x for x in quality if x.get("arm") in ("E2","A1","A2","A3","A4","A5")])
    fa = matrix(["Seed","模式","联合三字段正确率","第二端点 NLL","镜像 NLL"], [
        (x["seed"],x["field_mode"],pct(x["joint_event_acc"]),n(x["edge_v_nll"],4),n(x["edge_n_nll"],4)) for x in field_rows])
    fa_recovery=[]
    for seed in ("159501","159502"):
        full=next((x for x in field_rows if x["seed"]==seed and x["field_mode"]=="A0"),None)
        ab=next((x for x in field_rows if x["seed"]==seed and x["field_mode"]=="A1"),None)
        if full and ab:
            fa_recovery.append(f"Seed {seed} 的 A1 − A0 教师强制联合准确率为 {pct(float(ab['joint_event_acc'])-float(full['joint_event_acc']),2,True)}。")
    flines = []
    for y in field_c:
        if y["metric"] in ("valid","joint") and y["scope"]!="dev":
            flines.append((y["scope"],y["event"],y["selection"],y["metric"],pct(y["absolute_event_minus_base"],2,True),
                            pct(y["ci95_low"],2,True)+" 至 "+pct(y["ci95_high"],2,True)))
    fl = matrix(["队列","去除或重排","级别","指标","相对完整 E2 差","配对 95% CI"],flines) if flines else "自由生成配对结果未核查。"
    fieldbody = ("A0/E2 为完整 u→v→n。A1 读出角色固定且不接收真实前字段。A2 移除 u→v。"
        "A3 移除 u/v→n。A4 用 u→n→v 顺序再按 u,v,n 提交原 C2。A5 使用常量字段替代值，保留相同条件操作。"
        "所有变体共用 C2 状态支持和原始词预算。A4 在预测镜像前枚举至少一个合法后继，额外 CPU 成本单独保留。\n\n"
        +fa+"\n\n以上是教师强制下逐字段 argmax 同时正确的比例。后两个字段读真实上游输入，"
        "因此表值和实际自回归整边一次准确率对应不同测量。"+" ".join(fa_recovery)+"\n\n"+fl)
    for dst,title in ((ROOT/"P159S_Event_Conditional_Contribution.md","事件字段的独立贡献"),
                      (DIRECTORIES[3]/"P159S3_Event_Field_Specification.md","事件字段规格"),
                      (DIRECTORIES[3]/"P159S3_Field_Contribution_Report.md","字段效果")):
        md(dst,title,fieldbody)
    gates["2"] = "未通过，严格近压缩对照缺失，字段证据见 S3"
    md(DIRECTORIES[3]/"P159S3_GO_STOP_Decision.md","S3 裁决",gates["2"]+"。\n\n"+fieldbody)

    same(DIRECTORIES[4]/"P159S4_H20_Batch_Comparison.csv",ROOT/"P159S_H20_Inference_Results.csv")
    h = [r for r in hardware if r["batch"] == "8" and r["compact"] == "False"]
    hh = matrix(["对照","5 轮 × 8 目标总秒","P50 s","P95 s","续写调用","峰值显存 MiB"],
        [(x["arm"],n(x["wall_s"]),n(x["p50"],3),n(x["p95"],3),x["backbone_suffix"],
          n(float(x["gpu_peak"])/2**20,1)) for x in h]) if h else "完整五轮计时未核查。"
    hp = matrix(["对照", "N07 时间变化","配对 95% CI","N07 续写调用变化"], [
        (p["reference"],pct(p["relative_event_minus_base"],2,True),
         pct(p["relative_ci95_low"],2,True)+" 至 "+pct(p["relative_ci95_high"],2,True),
         pct(next(q["relative_event_minus_base"] for q in hw_pairs if all(q[k] == p[k] for k in ("reference","event","batch","compact")) and q["metric"]=="suffix_steps"),2,True))
        for p in hw_pairs if p.get("metric")=="wall_s" and p["batch"]=="8" and p["compact"]=="False"])
    c_a=[p for p in c_pairs if p.get("metric")=="wall_s"]
    cache_sensitivity = matrix(["共同支持缓存状态","对照","N07 时间变化","配对 95% CI"],
                  [(v["support_state"],v["reference"],pct(v["relative_event_minus_base"],2,True),
                    pct(v["relative_ci95_low"],2,True)+" 至 "+pct(v["relative_ci95_high"],2,True)) for v in c_a])
    parity = read(MAN/"s4_done.json") if (MAN/"s4_done.json").is_file() else {}
    hardware_summary = ("统一 FP32、TF32 关闭、同一 H20 与批包装。模型载入与预热单列，GPU profiler 独立于主计时。"
        "五个重复块对同一历史开发面板采用随机臂顺序。批 1、4、8、16 全表见 "
        "[模型汇总](P159S_H20_Inference_Results.csv)。\n\n"+hh+"\n\n"+hp+
        f"\n\n活跃行压缩在 12 个臂×条件样本块上的逐 Token 复现标志为 {parity.get('active_row_token_parity','未核查')}。"
        "CUDA Events 为 GPU 时间线间隔，算子 CUDA profiler 与正常墙钟单列。p95/p99 为块内观察值，"
        "速度对照的配对 bootstrap 只重采样五个重复块。"
        "\n\n原 S4 同一词表按静态、压缩顺序运行，后者可能复用前者的 BPE 支持缓存。"
        "因此两种批包装的跨模式耗时差不能归因于活跃行压缩。与原统计一起保留明确控制支持缓存的五轮复测。\n\n"
        +cache_sensitivity+"\n\n[复测规则](manifests/s4_cache_sensitivity.md) · [逐配对结果](S7_final_decision/Paired_H20_Cache_Sensitivity.csv)。")
    md(ROOT/"P159S_H20_Performance_Analysis.md","H20 模型性能",hardware_summary)
    md(DIRECTORIES[4]/"P159S4_H20_Performance_Decision.md","S4 计时裁决",hardware_summary)
    alltraces = list(DIRECTORIES[4].glob("*_inference_trace.json"))
    traces = ", ".join(f"[{x.stem}]({x.name})" for x in alltraces)
    md(DIRECTORIES[4]/"P159S4_GPU_Profiler.md","模型性能剖析",(
        f"隔离算子时间线 {traces or '未核查'}。主循环与单独采样的 CUDA 事件日志见 "
        "[Substage_CUDA_Diagnostic.csv](Substage_CUDA_Diagnostic.csv)。C2 可达支持与抽样是 CPU 路径。"
        "GPU/CPU 活动可能交叠，不能相加换算端到端耗时。"))

    if stage5:
        p5 = matrix(["模式","模型","配对块","秒","合理唯一/分","合格唯一/分"],
                   [(x["mode"],x["arm"],x["blocks"],n(x["measured_wall_s"]),n(x["valid_unique_min"]),n(x["qualified_unique_min"])) for x in throughput])
        q5 = matrix(["模式","对照","N07 − 对照 合格唯一/分","相对变化","配对 95% CI（相对）"],
                    [(x["mode"],x["baseline"],n(x["difference_per_min"]),pct(x["relative"],2,True),
                     pct(x["relative_low95"],2,True)+" 至 "+pct(x["relative_high95"],2,True)) for x in t_pairs if "mode" in x])
        r5 = matrix(["模型","重建墙钟/端到端","转码及模型墙钟/端到端", "CPU workers"],
            [(a,pct(sum(float(r["reconstruction_wall"]) for r in stage5 if r["arm"]==a)/sum(float(r["wall"]) for r in stage5 if r["arm"]==a)),
              pct(sum(float(r["decoder_wall"]) for r in stage5 if r["arm"]==a)/sum(float(r["wall"]) for r in stage5 if r["arm"]==a)),
              tuple(sorted({r["workers"] for r in stage5 if r["arm"]==a}))) for a in sorted({r["arm"] for r in stage5})])
    else:
        p5=q5=r5="无完成的端到端配对轮次。"
    topology=("同机端到端在首轮 P96 worker 120 s 初始化门槛处失败。"
              "后续只做统一双机恢复，compute-1 GPU 解码，compute-2 上同规格 16 worker 跑全部 CPU 评价。"
              "双机时钟含 SSH 与共享文件系统等待，孤立冷目录的含义是新候选、端点与评价缓存。"
              "原失败未计为性能重复。\n\n[恢复合同](manifests/s5_split_host_recovery.md)。\n\n")
    e2ebody = (topology+p5+"\n\n"+q5+"\n\n"+r5+
        "\n\n每个完整冷块 8 个开发条件、每条件 8 请求与 3 D4 槽，所有失败保留。计时从载入模型开始到批内 D4 结果。"
        "每臂独立冷目录。热分支仅复用该臂同一请求通过逐 Token、结束状态和 RNG tape SHA 判等的端点，再执行 D4 选择。"
        "各臂共享已认证运行环境和 16 个重建 CPU worker。生成及重建顺序执行，P0 与 ALIGNN 并行，其墙钟分段存在交叠。"
        "阶段秒数使用各自 receipt，队列和文件 I/O 无法完整分离。合格唯一指合理有效、形成能和带隙代理联中、P0 误差 ≤0.35 且存在指纹，"
        "先按每条件结构等价类计一次再合计。模型内质量与独立质量筛查使用不同组成组。"
        "五个块均用于主分析。逐一剔除任一单块的描述性敏感度另表保留，不参与裁决。"
        "[敏感度表](S7_final_decision/Paired_Throughput_Leave_One_Block_Out.csv)。")
    for dst,title in ((ROOT/"P159S_CPU_GPU_Critical_Path.md","冷与热流水线关键路径"),
                      (DIRECTORIES[5]/"P159S5_Critical_Path_Analysis.md","流水线关键路径"),
                      (DIRECTORIES[5]/"P159S5_CPU_Worker_Analysis.md","CPU worker 与计算成本"),
                      (DIRECTORIES[5]/"P159S5_System_Performance_Decision.md","S5 系统效率裁决")):
        md(dst,title,e2ebody)
    same(ROOT/"P159S_End_to_End_Timing.csv",DIRECTORIES[5]/"P159S5_End_to_End_Timing.csv")
    same(ROOT/"P159S_Qualified_Unique_Throughput.csv",DIRECTORIES[5]/"P159S5_Qualified_Unique_Throughput.csv")
    csv(DIRECTORIES[5]/"P159S5_Stage_Timing.csv",stage5)
    s6 = DIRECTORIES[6]
    csv(s6/"P159S6_Quality_Metrics.csv",quality)
    same(ROOT/"P159S_Quality_Noninferiority_Results.csv",s6/"P159S6_Simultaneous_CI.csv")
    needed=records(s6/"Sample_Size_By_Metric.csv")
    pw=matrix(["级别","终点","配对 SD","假设零差异 n","历史点估计 n"],
            [(x["level"],x["metric"],n(x["sd"],4),x["n_per_composition"],
              next(y["n_per_composition"] or "无有限 n" for y in needed if y["scenario"]=="historical_point" and all(x[k]==y[k] for k in ("level","metric"))))
             for x in needed if x["scenario"]=="zero"])
    ext_p=MAN/"power_extended.json"
    ext=read(ext_p) if ext_p.is_file() else {}
    joint=[(j["n"],pct(j["joint_power"],1)) for j in power["grid"]+ext.get("grid",[]) if j["scenario"]=="zero"]
    extended_peak=ext.get("ZeroDiff_First_Grid_n_for80")
    power_result=(f"加密网格在 {extended_peak:,} 个组成组/臂首次估到 80% 以上联合功效。"
        "假设各项真实差异为零。沿用历史实际点效应时，形成能命中落在劣效区，继续加样本不构成非劣解决方案。"
        if extended_peak else "网格内未达到 80% 联合功效。")
    powerbody=(f"使用 P159 的 {power['n_prior']} 个历史组成配对估计相关结构与方差。七项主终点和两个对照共 14 个双侧家族区间。"
        "个别终点 n 用 z 近似，D4 距离相对效应使用比率影响函数。联合功效保留组成分层和终点间相关性，模拟 3,000 次。\n\n"+pw+
        "\n\n"+matrix(["每臂配对组","零效应设定联合功效"],joint)+
        "\n\n"+power_result+"上限 256 组达不到 80% 联合功效。本轮 128 组筛查和在第二权重上的 64 组补充无法代替非劣确认。"
        "固定 20,000 次组成配对 bootstrap，随机种子 15920261203。按规模/属性分层成组抽取。"
        "原生终点与 D4 分开，六项绝对非劣 −2 pp，D4 几何距离相对非劣 −5%。")
    md(ROOT/"P159S_Quality_Power_Analysis.md","七项质量非劣功效",powerbody)
    md(s6/"P159S6_Power_Analysis.md","质量功效与分母",powerbody)
    reportNI=[]
    reject=False
    for sco in ("screen159501","screen159502"):
        for a in ("E1C","BWC"):
            block=choose(selected,scope=sco,control=a)
            if not block:
                continue
            passed=sum(r["noninferiority"]=="True" for r in block)
            rejected=[r["selection"]+" "+r["metric"] for r in block if r["established_inferior"]=="True"]
            reject = reject or bool(rejected)
            reportNI.append((sco,a,block[0]["groups"],f"{passed}/7",", ".join(rejected) or "无区间确认的劣化"))
    ni = matrix(["自由生成队列","BPE 对照","组成数","非劣通过","同时上界也低于非劣线"],reportNI)
    gates["3"] = ("STOP（至少一项质量护栏明确失败）" if reject else "INCONCLUSIVE（确认样本量不足）")
    md(s6/"P159S6_Noninferiority_Decision.md","S6 非劣护栏",gates["3"]+"。\n\n"+ni+
        "\n\nP0 形成能和 ALIGNN 带隙均为代理结果，P96 重建与松弛只能证明固定后端口径。")

    pairs5=[x for x in t_pairs if x.get("mode")=="cold_independent_batch" and int(x["paired_blocks"])==5]
    hw_primary=[x for x in hw_pairs if x.get("metric")=="wall_s" and x["batch"]=="8" and x["compact"]=="False"]
    hw_calls=[x for x in hw_pairs if x.get("metric")=="suffix_steps" and x["batch"]=="8" and x["compact"]=="False"]
    c_hot=[x for x in c_a if x["support_state"]=="hot_exact_support"]
    model_supported=(len(hw_primary)==len(hw_calls)==len(c_hot)==2
                     and all(float(x["relative_ci95_high"])<-.1 for x in hw_primary+c_hot)
                     and all(float(x["relative_ci95_high"])<0 for x in hw_calls))
    gates["4"] = ("已测模型与流水线，统一效率门未确认" if len(pairs5)==2 else "INCONCLUSIVE（完整计时轮次不足）")
    if model_supported and len(pairs5)==2 and all(x["relative_low95"] and float(x["relative_low95"])>=.1 for x in pairs5):
        gates["4"]="通过冷流水线 ≥10% 的计时点与区间要求。质量护栏独立审核"
    board=matrix(["门槛","结论"],[(k,v) for k,v in gates.items()])
    final="STOP" if reject else "INCONCLUSIVE"
    mainq=[]
    for item in quality:
        if item.get("scope")=="screen159501" and item["arm"] in ("E1","E1C","E2","E3","BWC"):
            mainq.append([item["arm"],item["mode"],item["attempted"],pct(item["valid"]),pct(item["eform_hit"]),pct(item["gap_hit"]),
                          pct(item["joint"]),pct(item["unique_ratio"]),n(item["geometry"],4)])
    rawsummary=matrix(["模型","级别","原请求或固定槽","合理","形成能命中","带隙命中","联合命中","有效唯一","几何距离"],mainq)
    status = (
        f"**{final}。P160 未解锁。** A1/C2 作为第一创新保持冻结。\n\n"+board+"\n\n"+ni+
        "\n\n论文可保留经支持域认证的固定边无损表示、显式原词 C2 转移、本轮 H20 观测的主干及壁钟范围，"
        "以及近压缩对照和字段消融的边界。第二独立算法点仍未放行。形成能与带隙命中以代理限定，相关工作已有通用图事件生成和全局/局部层次。"
        "\n\n[训练](P159S_Fair_Training_Comparison.md) · [字段](P159S_Event_Conditional_Contribution.md) · "
        "[H20](P159S_H20_Performance_Analysis.md) · [流水线](P159S_CPU_GPU_Critical_Path.md) · "
        "[质量](S6_quality_noninferiority/P159S6_Noninferiority_Decision.md) · [文献](P159S_Literature_Novelty_Audit.md)"
    )
    md(ROOT/"P159S_GO_STOP_Decision.md","P159-S 第二创新点裁决",status)
    md(ROOT/"P159S_Optional_P160_Protocol.md","P160 放行检查",(
        f"**未解锁（{final}）。** 本轮没有开启 P160、三 Seed 确认或旧 Final。"
        "发布正式协议所需前提是全部五门通过。当前只记录门槛和对应证据。"))
    ledger = [dict(x,gpu_hours=x["wall_s"]/3600.) for x in leases]
    csv(ANALYSIS/"GPU_Leases.csv",ledger)
    costs = ("实际总持卡 **"+n(total,4)+" GPU·h**，上限 16 GPU·h。"
        "CPU 资源由每进程 GNU time 和重建、代理、指标 receipt 另记。"
        "各段 after 为空表示检查时该 UUID 已无计算进程。\n\n"+
        matrix(["作业","任务","主机","卡","实测秒","GPU·h","退出码","释放后运行进程"],
            [(x["job"],x["task"],x["host"],x["index"],n(x["wall_s"]),n(x["gpu_hours"],4),x["exit"],x["after"] or "0") for x in ledger])+
        "\n\nCPU 派发失败记录 "+str(cpu.get("failed","未核查"))+
        "。性能和质量分离，热路径仅复用同一臂自身端点。台账包含通过及失败的已持卡作业。")
    md(ROOT/"P159S_Compute_Cost_Summary.md","计算资源与释放凭证",costs)
    perf_data = {}
    for a in ("E1C","BWC","E2"):
        v=next((x for x in h if x["arm"]==a),{})
        g=next((x for x in quality if x.get("scope")=="screen159501" and x["arm"]==a and x["mode"]=="RAW"),{})
        z=next((x for x in throughput if x.get("mode")=="cold_independent_batch" and x["arm"]==a),{})
        c=next((x for x in grid if x.get("capacity")=="383"),{})
        comp_r = comp["event_mean_r"] if a=="E2" else cp["mean_r"] if a=="BWC" else c.get("mean_r")
        perf_data[a] = dict(compression=comp_r,quality=g.get("valid"),quality_groups=g.get("composition_groups"),
            model_p50=v.get("p50"),model_p95=v.get("p95"),throughput=z.get("qualified_unique_min"),pairs=z.get("blocks"),
            compression_cohort=512,hardware_reps=5 if v else 0)
    csv(DIRECTORIES[2]/"P159S2_Compression_Quality_Pareto.csv",[{"arm":a,**v} for a,v in perf_data.items()])
    perf_description="S4 已完成。\n\n"+hh if h else "S4 完整轮次未核查。"
    md(ROOT/"P159S_README.md","P159-S PEAR-Transformer 补充实验",status+"\n\n## 压缩对照\n\n"+compression+
        "\n\n## 独立质量筛查\n\n"+rawsummary+"\n\n## H20 实测\n\n"+perf_description+"\n\n## 独立计时\n\n"+p5+
        f"\n\n## 资源\n\n实际总持卡 {total:.4f} GPU·h。[台账](P159S_Compute_Cost_Summary.md)\n\n"
        "[17 个问题](S7_final_decision/Answers_to_Research_Questions.md) · "
        "[压缩—质量—效率图](S2_compression_matched_bpe/figures/P159S2_Compression_Tradeoffs.pdf)。\n\n"
        "固定协议 [prereg.md](manifests/prereg.md) 与 [原始任务](manifests/user_protocol.md)。原始训练与推理保存于 "
        "`data/`，原词、RNG tape SHA 和模型 SHA 随候选记录。重建 CIF、失败、代理计算与计时分路径保存。")
    save(MAN/"final_status.json",dict(status=final,gates=gates,p160_allowed=False,gpu_hours=total,states=ni,
                                    heldout_final_opened=False,hardware=parity,model_efficiency_threshold=model_supported,pareto=perf_data))
    for i,d in enumerate(DIRECTORIES):
        if i != 0:
            md(d/"Historical_Audit.md",AIMS[i],"本阶段沿用 [S0 历史身份](../S0_historical_and_fairness_audit/Historical_Audit.md) 与阶段锁。")
        md(d/"Experiment_Protocol.md",AIMS[i],"[正式任务](../manifests/user_protocol.md) · [执行锁](../manifests/prereg.md)。"
           "计量边界、结果和路径见本阶段报告。")
        local_models = [r for r in models if r.get("model_alias") in ({
            1:{"E0","E1","E1C","E2","E3"},2:{"BW","BWC","E2"},3:{"E2","A1","A2","A3","A4","A5"}
        }.get(i,{"E1C","E2","BWC"}) if i not in (0,6,7) else {r.get("model_alias")})]
        csv(d/"Model_Identity.csv",[{k:r.get(k) for k in ("seed","model_alias","checkpoint_rule","path","sha256","tokenizer_sha256","shared_init_sha")} for r in local_models])
        save(d/"Training_Configuration.json",dict(training_this_stage=i in (1,2,3),seeds=[159501,159502],selection="Locked estimates or exposure",
                                                  proof=filename(ANALYSIS/"Training_Checkpoints.csv")))
        csv(d/"Data_Manifest.csv",[dict(kind="training_validation_protocol",groups="19508/512",source=filename(MAN/"prereg.md")),
                                   dict(kind="fresh_SCREEN",groups=128,source=filename(s6/"P159S6_Independent_Target_Manifest.csv")),
                                   dict(kind="H20_development",groups=8,source="manifests/S4_panel.json"),
                                   dict(kind="end_to_end_development",groups=40,source="data/e2e*/system_cold_hot_receipt.json")])
        if i != 7:
            csv(d/"Training_Curves.csv",[r for r in curves if any(x.get("arm")==r.get("arm") for x in local_models)])
        if i==4:
            same(d/"P159S4_H20_Timing_Raw.csv",d/"Timing_Raw.csv")
        elif i==5:
            same(ROOT/"P159S_End_to_End_Timing.csv",d/"Timing_Raw.csv")
        else:
            csv(d/"Timing_Raw.csv",[r for r in ledger if r["task"]==f"S{i}"] or
                [dict(status="SEE_SOURCE",source="data/*/*_timing.csv or logs/*resources.txt")])
        csv(d/"Generation_Results.csv",[r for r in quality if r.get("arm") in {x["model_alias"] for x in local_models}])
        csv(d/"Quality_Comparison.csv",[r for r in pairs if r.get("control") in {x["model_alias"] for x in local_models}])
        md(d/"Ablation_Results.md",AIMS[i],"[字段消融与等算力比较](../P159S_Event_Conditional_Contribution.md) · "
            "[逐目标数据与分母](../S7_final_decision/Per_Target_Quality.csv)。")
        stage_leases=[x for x in ledger if x["task"]==f"S{i}"]
        md(d/"Compute_Cost.md","阶段计算成本",f"持卡 {sum(x['gpu_hours'] for x in stage_leases):.4f} GPU·h。"
           f"阶段上限 {BUDGETS[i] if BUDGETS[i] is not None else 'CPU/汇总'}。"
           "[全局台账](../P159S_Compute_Cost_Summary.md) 与 `logs/*resources.txt`。")
        md(d/"GO_STOP_Decision.md","阶段与总裁决",status.replace("](P159S_","](../P159S_").replace("](S6_","](../S6_"))
    return final

if __name__ == "__main__":
    describe()
