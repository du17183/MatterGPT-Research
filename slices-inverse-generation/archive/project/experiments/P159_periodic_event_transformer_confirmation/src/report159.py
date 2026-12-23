"""P159 delivery from saved envelopes. Keep CPU diagnostics separate from H20 gates."""
from collections import defaultdict
from pathlib import Path
import shutil,sys
import numpy as np

from core159 import ROOT,DATA,MAN,read,table,csv_rows,save
from analysis159 import paired_rows

DIR={k:next(ROOT.glob("P159"+k+"_*")) for k in "ABCDEFGHI"}


def md(path,text,third=None):
    if third is not None:
        path,text=path/text,third
    body=text.strip()+"\n"
    if path.exists():
        assert path.read_text()==body,path
        return
    with path.open("x") as f:f.write(body)


def dup(src,dest):
    shutil.copyfile(src,dest)


def pp(x):
    return f"{100*float(x):+.2f}%"


def pct(x):
    return f"{float(x):.2%}"


def quality(scope):
    p=DIR["D"]/scope
    q=list(csv_rows(p/"Paired_Quality.csv"))
    tr=list(csv_rows(p/"Per_Target_Quality.csv"))
    pair=[x for x in q if x["reference"]=="B1"]
    n=sum(x["noninferiority"]=="True" for x in pair)
    fail=sum(x["established_inferior"]=="True" for x in pair)
    legs=[]
    for r in q:
        if r["reference"]!="B1":continue
        if r["metric"]=="geometry":
            a=[pp(r[k]) for k in ("relative_event_minus_base","relative_simultaneous_low","relative_simultaneous_high")]
        else:
            a=[f"{100*float(r[k]):+.2f}pp" for k in ("absolute_event_minus_base","simultaneous_low","simultaneous_high")]
        legs.append(f'| {r["level"]}/{r["metric"]} | {r["mean_baseline"][:7]} | {r["mean_event"][:7]} | {a[0]} | [{a[1]}, {a[2]}] | {r["noninferiority"]} |')
    md(ROOT/"P159_Quality_Noninferiority_Report.md",f"""# 独立生成质量

FP32 CPU、256 个组成、8 个原请求及 3 个 D4 槽/组；标准化由冻结 C2、P96、P0、ALIGNN、E3、D4 决定。下面为 B3 相对 B1，按组成配对 bootstrap 20,000 次，14 项 Bonferroni 同时区间。结构距离用相对差，其他差值用百分点。原请求失败保留分母，连续误差仅适用于有限有效代理。

| 层级/指标 | BPE 均值 | N07 均值 | N07−BPE | 同时 95% CI | 过门 |
| --- | ---: | ---: | ---: | --- | --- |
"""+ "\n".join(legs)+f"""

共 {n}/7 过门，{fail} 项区间上界仍低于门槛。其余按不确定处理。系统参照 B0 仅有形成能作为条件，带隙是评价参考。B2 为短预算诊断。正式等训练实际时间 B4 无结果，任何条件下都不能据此宣布主要 Gate2 PASS。

[完整统计](P159D_generation_quality/{scope}/Paired_Quality.csv) · [失败](P159D_generation_quality/{scope}/Failure_C2_Rows.csv) · [分层](P159D_generation_quality/{scope}/Stratified_Descriptive_Quality.csv)。
""")
    dup(p/"Per_Target_Quality.csv",ROOT/"P159_Independent_Quality_Results.csv")
    return n,fail,sorted({x["arm"] for x in tr})


def speed():
    q=DATA/"inference_benchmark_cpu"
    raw=list(csv_rows(q/"timing.csv"))
    sums=list(csv_rows(q/"batch_summary.csv"))
    for r in raw:
        v=int(r["suffix_dense_rows"])
        if r["compact"]=="False":assert v==2*int(r["suffix_steps"])*int(r["batch"])
        assert v%2==0
        r["suffix_dense_rows_original_logged"]=v
        r["suffix_dense_rows"]=v//2
    for r in sums:r["suffix_dense_rows"]=int(r["suffix_dense_rows"])//2
    table(DIR["E"]/"P159E_Decode_Timing_Raw.csv",raw)
    table(ROOT/"P159_Batch_Size_Comparison.csv",sums)
    dup(ROOT/"P159_Batch_Size_Comparison.csv",DIR["E"]/"P159E_Batch_Size_Comparison.csv")
    table(DIR["E"]/"P159E_GPU_Memory_Comparison.csv",
          [dict(arm=a,device="H20",peak_allocated_bytes=None,peak_reserved_bytes=None,reason="RESOURCE_BLOCKED") for a in ("B1","B3","B4")])
    out=[]
    for k in (1,4,8,16):
        for c in ("True","False"):
            for metric in ("wall_s","prefill_steps","suffix_steps","suffix_dense_rows","kv_peak_bytes"):
                m={a:[sum(float(r[metric]) for r in raw if
                           (r["arm"],r["rep"],r["batch"],r["compact"])==(a,str(rep),str(k),c)) for rep in range(5)]
                   for a in ("B1","B3")}
                out.append(dict(engine="CPU",batch=k,compact=c,metric=metric,**paired_rows(m["B1"],m["B3"],1)))
    table(ROOT/"P159_Model_Decode_Efficiency.csv",out)
    table(ROOT/"P159_Backbone_Call_Comparison.csv",[r for r in out if r["metric"] in ("prefill_steps","suffix_steps","suffix_dense_rows")])
    dup(ROOT/"P159_Backbone_Call_Comparison.csv",DIR["E"]/"P159E_Backbone_Call_Statistics.csv")
    timing={(x["batch"],x["compact"],x["metric"]):x for x in out}
    f=list(csv_rows(q/"timing_extra_instrumentation.csv"))
    n=[x for x in f if x["arm"]=="B3"]
    field=sum(float(r["field_lookup_sample_sync_s"]) for r in n)
    busy=sum(float(r["wall_s"]) for r in n)
    val=timing[8,"False","wall_s"]
    calls=timing[8,"False","suffix_steps"]
    kv=timing[8,"False","kv_peak_bytes"]
    md(DIR["E"]/"P159E_Profiler_Analysis.md",f"""# 模型性能诊断

compute-2 使用 CPU FP32，对共同冻结的 5 个目标执行 5 个配对轮次，各轮 batch 1/4/8/16、固定批/活动行压缩。受测 10 个活动行压缩配对的完整 token 与 EOS 都一致。固定 batch 8 的时间差为 {pp(val["relative_event_minus_base"])}，普通配对 95% CI [{pp(val["relative_ci95_low"])}, {pp(val["relative_ci95_high"])}]。后缀物理调用差 {pp(calls["relative_event_minus_base"])}，目标峰值 KV 字节的配对合计差 {pp(kv["relative_event_minus_base"])}。字节数为 K/V 张量占用，设备显存未测。

另行计时的四个 N07 目标上，事件二、三字段的投影、合法列表、采样和提交累计 {field:.4f}s，占对应额外仪器解码 {field/busy:.2%}。CPU-only 的实测不能证明 H20 上的 CUDA Event/同步、利用率和整卡显存。scratch 只试验了活动行压缩，B2 异步跨目标补位只有 B0 晚期系统基线使用。原始与复算行数均留档。
""")
    md(DIR["E"]/"P159E_Inference_Efficiency_Decision.md","# 性能门\n\nH20 正式性能 RESOURCE_BLOCKED。CPU 调用、延迟与吞吐详见配对原始记录，不能用于复验 P158 的 H20 −67.45%。")
    q=read(MAN/"full_panel_cpu_replay.json")
    assert q["rows"]==4096
    md(DIR["E"]/"P159E_Full_Panel_Replay_Report.md",f"""# 同实现全队列复测

统一当前静态批代码和同机 CPU，在两个核心臂按同组成交替/随机先后重放当初原 256 组配对带。核对 {q["rows"]} 个请求，完整原词和 EOS 的不一致数为 {q["mismatches"]}。解码模型阶段总墙钟，BPE {q["model_timing_s"]["B1"]:.2f}s，N07 {q["model_timing_s"]["B3"]:.2f}s，差 {pp(q["relative_duration_event_minus_bpe"])}。未重做 CIF 或属性。该专项仅限 CPU 模型配对时间、与独立质量实验不是新独立观测。H20 正式效率仍无证据。""")
    return val,calls


def pipeline(scope):
    b=DIR["D"]/scope
    w=list(csv_rows(b/"End_to_End_Walls.csv"))
    t=list(csv_rows(b/"Throughput.csv"))
    for a in w:
        a["comparator_scope"]="same-host CPU serial" if a["arm"] in ("B1","B3") else "diagnostic arm excluded from performance pair"
    table(ROOT/"P159_End_to_End_Timing.csv",w)
    dup(ROOT/"P159_End_to_End_Timing.csv",DIR["F"]/"P159F_End_to_End_Timing.csv")
    dup(ROOT/"P159_End_to_End_Timing.csv",DIR["F"]/"P159F_Stage_Timing_Comparison.csv")
    dup(b/"Throughput.csv",ROOT/"P159_Qualified_Unique_Throughput.csv")
    dup(b/"Throughput.csv",DIR["F"]/"P159F_Throughput_Comparison.csv")
    a,b=[next(x for x in w if x["arm"]==i) for i in ("B1","B3")]
    wh=[float(m["actual_end_to_end_wall_s"]) for m in (a,b)]
    l=[float(m["recon_s"]) for m in (a,b)]
    p=[next(r for r in t if r["arm"]==i and r["selection"]=="D4") for i in ("B1","B3")]
    valid=float(p[1]["valid_unique_per_min"])/float(p[0]["valid_unique_per_min"])-1
    qual=float(p[1]["qualified_unique_per_min"])/float(p[0]["qualified_unique_per_min"])-1
    job=[]
    for z in w:
        for phase in ("reconstruct","p0","alignn","metrics"):
            file=ROOT/"logs"/f'{phase}_{z["stage"]}.resources.txt'
            if not file.is_file():continue
            items={}
            for ln in file.read_text().splitlines():
                if ": " in ln:
                    c,v=ln.strip().rsplit(": ",1)
                    items[c]=v
            job.append(dict(arm=z["arm"],phase=phase,workers=z["workers"],user_s=items.get("User time (seconds)"),
                            sys_s=items.get("System time (seconds)"),max_RSS_KiB=items.get("Maximum resident set size (kbytes)"),
                            elapsed=items.get("Elapsed (wall clock) time (h:mm:ss or m:ss)"),source=str(file)))
    table(DIR["F"]/"P159F_CPU_Worker_Statistics.csv",job)
    out=f"""# 分臂 CPU 端到端和 CIF 瓶颈

两个核心臂在 compute-1 串行，分别使用自己的新数据目录，P96 固定 16 worker。原始请求 2048/臂。真实壁钟从开始处理该臂到经过 E3/代理/D4 输出完成，P0/ALIGNN 可并行。

| CPU-only 实测 | B1 BPE | B3 N07 |
| --- | ---: | ---: |
| 解码进程墙钟（含初始化与持久化） | {float(a["decode_wall_s"]):.2f}s | {float(b["decode_wall_s"]):.2f}s |
| P96 CIF 重建所用墙钟 | {l[0]:.2f}s | {l[1]:.2f}s |
| P96 占完整墙钟 | {pct(l[0]/wh[0])} | {pct(l[1]/wh[1])} |
| 端到端墙钟 | {wh[0]:.2f}s | {wh[1]:.2f}s |
| D4 有效唯一 CIF/分钟 | {float(p[0]["valid_unique_per_min"]):.2f} | {float(p[1]["valid_unique_per_min"]):.2f} |
| D4 合格唯一 CIF/分钟 | {float(p[0]["qualified_unique_per_min"]):.2f} | {float(p[1]["qualified_unique_per_min"]):.2f} |

有效唯一产出变化 {pp(valid)}，合格唯一产出变化 {pp(qual)}。单次冷 CPU 运行只有描述性效应，共享主机噪声及候选复杂度可能影响壁钟。结果不能判断原定 H20+CPU 的至少 +10% 增益。CPU 结构重建保持主要关键路径。两臂首次全流程使用的静态批包装相隔一个实现版本（活动行支持的中间改动），额外行索引会影响模型秒数。为清理该混杂另做了同实现模型重放，但未将新模型壁钟替换旧端到端时钟。模型计时缩短与全流水线得到的有效结构数同时影响吞吐。工作缓存复用、各后端时间、累计 CPU 时间详见 CSV。
"""
    md(ROOT/"P159_CPU_Reconstruction_Bottleneck.md",out)
    md(DIR["F"]/"P159F_Critical_Path_Analysis.md",out)
    md(DIR["F"]/"P159F_End_to_End_Decision.md","# 端到端门\n\nH20+CPU RESOURCE_BLOCKED。CPU-only 合格唯一吞吐仅作一次描述性观察。")
    return qual,valid


def train_and_mechanism():
    p=DATA/"training_profile_cpu"
    z=list(csv_rows(p/"normal_timing.csv"))
    runs={(a,m):np.mean([float(r["wall_s"]) for r in z if (r["arm"],r["loop"])==(a,m)])
          for a in ("B1","B3") for m in ("historical","no_diagnostic_sync")}
    text=f"""# 训练速度诊断

P158 H20 名义训练 FLOPs −39.68%，实测追加循环 44.16s（BPE）和 50.97s（事件）。旧路径多出按布尔掩码取真实边行、两个条件字段投影和两项交叉熵，还用了由 CUDA 张量转 Python 标量的准确率与损失记录。没有得到本轮 H20 profiler，因此这些是源码上可定位的开销，仍不能按比例归因 P158 的 GPU 变慢。

P159 在共享 CPU FP32/lr=0 下做了 7 个预先选批、各 5 次微基准。任务、顺序、最大片段等量，优化器不写入权重。原路径的 BPE 与 N07 平均分别 {runs["B1","historical"]:.4f} 和 {runs["B3","historical"]:.4f}s/步；去掉即时诊断的独立实现为 {runs["B1","no_diagnostic_sync"]:.4f} 和 {runs["B3","no_diagnostic_sync"]:.4f}s/步。Chrome 独立 trace 与算子 self/total 时间在 data/training_profile_cpu。CPU 微基准中预训练事件更快，不能推广到 BF16 H20 的训练速度。
"""
    md(ROOT/"P159_Training_Profiler_Report.md",text)
    md(DIR["G"]/"P159G_Training_Profiler_Report.md",text)
    md(DIR["G"]/"P159G_Training_Efficiency_Decision.md","# 训练门\n\nH20 实测训练加速及其归因未确认。已完成实际 CPU 微基准和可复查的 FLOPs 近似。")
    dup(DIR["G"]/"P159G_Complexity_Derivation.md",ROOT/"P159_Algorithm_Complexity_Derivation.md")
    f=defaultdict(list)
    for r in csv_rows(DIR["H"]/"P159H_Frozen_Field_Probe.csv"):f[r["field"]].append(r)
    hh=[]
    for k,x in f.items():
        w=[int(r["fields"]) for r in x]
        hh.append(dict(field=k,edges=sum(w),structures=len(x),ablation="frozen teacher-forced",
                 **{key:float(np.average([float(r[key]) for r in x],weights=w)) for key in
                    ("gold_path_nll","removed_values_nll","gold_path_acc","removed_values_acc")}))
    table(DIR["H"]/"P159H_Prediction_Mechanism_Ablation.csv",hh)
    dup(DIR["H"]/"P159H_Tokenizer_Grid_Results.csv",DIR["H"]/"P159H_Tokenizer_Ablation_Results.csv")
    t=read(MAN/"statistical_tokenizer_match.json")
    m=min(t["grid"],key=lambda x:abs(x["relative_vs_event"]))
    doc=f"""# 表示与机制消融

训练区训练普通统计 BPE 词表，512 条旧留出做无损回放。N07 平均 {t["event_mean"]:.2f} 单位，383 BPE 为 85.15，贴近的容量 {m["requested_capacity"]} BPE 为 {m["mean"]:.2f}（相对长度 {pp(m["relative_vs_event"])}）。新增 P159H_Edge_Alignment_Comparison.csv 直接比较一个完整周期边是否一次进入主干。较宽 BPE 的共同主干仍采用 192/4/6，新增嵌入容量，正式训练与终点未测。

对冻结 N07 仅在 teacher-forced 场景移除条件字段嵌入，检查模型是否真实依赖 u/v。该诊断结果不能代替重新训练的等参数 B5，不能证明字段机制带来自由生成增量。B4、B5、BW 的启动入口已准备，GPU 资源阻塞。C2 固定跨臂，因此合法性来源与计算表示可分开说明。缺乏完全有定义的无 C2 事件解码器，未构造假 C0。
"""
    md(ROOT/"P159_Algorithm_Ablation_Results.md",doc)
    md(DIR["H"]/"P159H_Independent_Algorithm_Value.md",doc)


def main(scope,analysis):
    if (ROOT/"P159_Quality_Noninferiority_Report.md").exists():
        prev=DIR["D"]/analysis
        rr=[x for x in csv_rows(prev/"Paired_Quality.csv") if x["reference"]=="B1"]
        n=sum(x["noninferiority"]=="True" for x in rr)
        fail=sum(x["established_inferior"]=="True" for x in rr)
        arms=sorted({x["arm"] for x in csv_rows(prev/"Per_Target_Quality.csv")})
    else:
        n,fail,arms=quality(analysis)
    if (DIR["E"]/"P159E_Full_Panel_Replay_Report.md").exists():
        s=[x for x in csv_rows(ROOT/"P159_Model_Decode_Efficiency.csv") if x["batch"]=="8" and x["compact"]=="False"]
        val=next(x for x in s if x["metric"]=="wall_s")
        calls=next(x for x in s if x["metric"]=="suffix_steps")
    else:
        val,calls=speed()
    if (DIR["F"]/"P159F_End_to_End_Decision.md").exists():
        t=list(csv_rows(ROOT/"P159_Qualified_Unique_Throughput.csv"))
        m=[next(x for x in t if x["arm"]==a and x["selection"]=="D4") for a in ("B1","B3")]
        qq=float(m[1]["qualified_unique_per_min"])/float(m[0]["qualified_unique_per_min"])-1
        vv=float(m[1]["valid_unique_per_min"])/float(m[0]["valid_unique_per_min"])-1
    else:
        qq,vv=pipeline(analysis)
    if not (DIR["H"]/"P159H_Independent_Algorithm_Value.md").exists():train_and_mechanism()
    code=read(MAN/"gate0_codec.json")
    sizes=read(MAN/"target_validation_receipt.json")
    b0=read(MAN/"historical_b0_exposure.json")
    status="STOP" if fail else "INCONCLUSIVE"
    md(DIR["C"]/"P159C_Training_Overlap_Audit.md",f"""# 组成和历史曝光

{sizes["n"]} 个同一 MP-20 发布 val/test 组成，排除 N07 使用过的训练/验证/校准与历史 P146/P158 面板。新样本的实际源行、结构 SHA、状态和参考原词均保留。B0 使用 P93 锁中 D20000；独立目标对该确证训练组成重叠 {b0["rows"][0]["target_composition_overlap"]}，v4 三分区也逐项看过。未知外部权重和代理曝光的断言仍有边界。

旧 Final 仅来自排除整个 MP-20 三分区的 Alexandria B。本轮还排除整个 B 候选集合，从未读取 Final。第一次筛选的晶胞节点数不一致在独立生成前转为显式拒绝并保留日志，过滤标准及预定样本量不变。""")
    md(ROOT,"P159_Fair_Baseline_Audit.md",f"""# 公平对照

B1 BPE +16 与 B3 N07 +16 共享 1,959,936 参数规模、19,508 个训练结构、随机化条件、468,192 结构曝光与 7,320 更新。P153 每步循环累计加 P158 续训循环约 64.04s 与 73.34s，预算不同。B0 使用原有 P93 MLE/B2，体系不同且只使用形成能条件。B2 P153 短预算纯事件只作诊断。权重 SHA 及保存配置见 manifests/frozen_baselines.json。

B4 使用 B1 的原优化器状态和未看新数据的匹配训练秒数；其设计路径已实现，实际等计算权重缺失。B5 同架构移除上游字段的条件读出，BW 提高 BPE 容量以接近 N07 长度；二者也未训练。最终实际 CPU 臂为 {", ".join(arms)}。""")
    verdict=f"""# P159 最终裁决

**{status}。P160 未放行。**

| 门 | 结果 | 证据 |
| --- | --- | --- |
| 0 编解码与 C2 | PASS | {code["rows"]:,} 条真实序列、{code["tested_raw_positions"]:,} 次逐词精确验证 |
| 1 独立算法 | 未闭合 | 有固定事件边界与同 C2 计算粒度差异，缺等计算和压缩匹配质量、字段重训 |
| 2 非劣效 | {"FAIL" if fail else "INCONCLUSIVE"} | B3/B1 等曝光主要护栏 {n}/7；{fail} 项同时区间上界在护栏以下；B4 未测 |
| 3 H20 模型效率 | RESOURCE_BLOCKED | CPU FP32 batch8 的时间变化 {pp(val["relative_event_minus_base"])}，后缀调用变化 {pp(calls["relative_event_minus_base"])}，限当前 CPU 诊断 |
| 4 H20+CPU 系统吞吐 | RESOURCE_BLOCKED | CPU-only 单次同机合格唯一吞吐变化 {pp(qq)}，不足以决定 H20 实际收益 |

源码可逆性、原 C2 合法转移和本轮独立 CPU 实测可用。完整非劣、H20 峰值显存、实际 H20 训练加速和跨 Seed 推断仍需对应证据。形成能及带隙均属代理。"""
    md(ROOT,"P159_GO_STOP_Decision.md",verdict)
    md(DIR["I"]/"P159I_GO_STOP_Decision.md",verdict)
    md(ROOT,"P159_Compute_Cost_Summary.md",f"""# 成本与保全

GPU·h = 0。两主机的多轮空闲查询及进程证据在 logs/availability_*.csv。模型阶段 CPU 实验分臂 {", ".join(arms)}，独立正式原词生成 {len(arms)*2048:,} 条。P153 与 P158 冻结清单分别校验 7,268 / 9,723 项，旧 Final 未读取。初次独立面板步骤和开发 smoke 的工程错误均在实际生成前关闭并保留日志。B0 在 compute-2，B2 在 compute-1 核心对照完成后并行补跑，两者均未纳入核心性能比较。

初次两核心臂静态批包装有轻微版本差异。统一版本复测把实际模型时间和可复现性分开报告。历史日志的 suffix_dense_rows 重复计数已用物理调用与批行数分别复算，原数据保留。记账修订不影响生成产物、耗时和调用数。""")
    md(ROOT,"P159_Claim_Evidence_Matrix.md","""# 证据上限

- **可写** 支持域的可逆周期事件，冻结 C2 逐字段掩码，限定单 Seed 的配对 CPU 生成结果以及 P96 瓶颈。
- **可写** 名义计算复杂度和活动行的定量缩减，描述设备和评估口径。
- **待证** 公平等计算质量、近等压缩 BPE 的独立收益、GPU 训练吞吐、GPU 模型峰值显存与模型解码时间。
- **待证** 经过独立评价的 H20+CPU 完整合格唯一吞吐、三 Seed 确认、真实 DFT 属性。
""")
    md(ROOT,"P159_Optional_P160_Confirmation_Protocol.md","# P160 未放行\n\nP159 五道门尚未全部通过。本文件记录状态。未建立正式三 Seed 训练协议、未开启旧 Final，也未启动 P160。")
    md(ROOT,"P159_README.md",f"""# P159 独立周期事件验证

**{status}。** 256 个组成，2048 个请求/臂，{", ".join(arms)} 已完成。首要对照 BPE/N07 和公共基线详情见以下报告。GPU 使用 0 GPU·h。

- [架构及无损](P159_Architecture_and_Encoding_Report.md) · [C2](P159_C2_Compatibility_Report.md) · [公平基线](P159_Fair_Baseline_Audit.md)
- [非劣效](P159_Quality_Noninferiority_Report.md) · [独立清单](P159_Independent_Target_Manifest.csv)
- [批量效率](P159_Batch_Size_Comparison.csv) · [分臂端到端](P159_CPU_Reconstruction_Bottleneck.md) · [训练诊断](P159_Training_Profiler_Report.md)
- [方法消融](P159_Algorithm_Ablation_Results.md) · [原创性](P159_Literature_Novelty_Audit.md) · [最终裁决](P159_GO_STOP_Decision.md)
- [资源](P159_Compute_Cost_Summary.md) · [SHA256](SHA256SUMS)。
""")
    save(MAN/"p159_final_status.json",dict(status=status,N=sizes["n"],completed_arms=arms,requests=len(arms)*2048,
         pass_b1=n,established_inferior_b1=fail,CPU_batch8_delta=val["relative_event_minus_base"],
         CPU_batch8_suffix_call_delta=calls["relative_event_minus_base"],independent_cpu_e2e_qualified_change=qq,
         independent_cpu_e2e_valid_change=vv,B4="RESOURCE_BLOCKED",H20_gpu_h=0,P160_started=False))
    print(status,n,fail,arms,flush=True)


if __name__=="__main__":main(*sys.argv[1:])
