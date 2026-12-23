"""Assemble all deliverables using measured CPU results only."""
from shutil import copyfile
from statistics import mean,median

from common_s01 import OUT,MAN,PR,EX,csvrows,csvwrite,read
from closure_context import cold_metrics, quality_overview, supplemental_report
P=OUT/"P383_real_async_benchmark"
A=OUT/"P384_resource_ablation"
F=OUT/"P385_independent_confirmation"
IM=OUT/"P382_scheduler_implementation"
REPORT=OUT/"P386_final_report"
SIDECAR=OUT/"M01_GoldAnchor_CPU_Sidecar"


def f3(n):
    return f"{n:.3f}"


def report_m01():
    files=(SIDECAR/"M01_GoldAnchor_Results.csv",SIDECAR/"M01_GoldAnchor_Cost.csv")
    if not all(p.is_file() for p in files):
        result="NOT_RUN：未获得完整的独立 CPU 支线结果。"
    else:
        rows=csvrows(files[0])
        costs=csvrows(files[1])
        primary=[r for r in rows if float(r["alpha"])==.25]
        phases=sorted({r["phase"] for r in primary})
        table=[]
        readings=[]
        for f in (.10,.25,.50,1.0):
            for i in phases:
                a=[r for r in rows if float(r["alpha"])==f and r["phase"]==i]
                d=mean(float(r["delta"]) for r in a)
                severe=sum(r["severe_drop"]=="True" for r in a)
                tab=f"| {f:.2f} | {i} | {len(a)} | {d*100:+.2f} | {median(float(r['tv_to_gold']) for r in a):.4f} | {severe} |"
                table.append(tab)
                readings.append((f,i,d,severe/len(a)))
        pass_gold=all(d>=-.05 and bad<=.10 for f,_,d,bad in readings if f==.25)
        tv=median(float(r["tv_to_gold"]) for r in primary)
        dec="PASS，仅机制" if pass_gold and tv>.001 else "FAIL，本配方未通过冻结的开发概率门"
        result=f"""**{dec}。** 新面板 {len(primary)} 个前缀，每层固定 16 个。已排除 P375/P376 结构身份和 P376 已用约化组成。固定 α=0.25，Gold path 的全局 TV 中位 {tv:.5f}。计算共 {sum(int(r["fwd_calls"]) for r in costs)} 次 CPU 物理 forward。每个 α 重用同一精确教师分支计算，学生训练为零。

| α | 原生层 | n | 平均 Gold 概率差 pp | 相对真实首词路径的 TV 中位 | 严重低估数 |
|---|---|---:|---:|---:|---:|
{chr(10).join(table)}

完整枚举可用于检查概率模型。将来如果教师采用截断，还需重核计算预算。主状态试验和 α 灵敏度都属于开发诊断，未直接测试生成收益。
"""
    (SIDECAR/"M01_GoldAnchor_GO_STOP.md").write_text("# 独立 Gold Anchor\n\n"+result)
    (OUT/"P386_M01_GoldAnchor_Sidecar.md").write_text("# 独立 Gold Anchor\n\n"+result+"\n[支线公式](M01_GoldAnchor_CPU_Sidecar/M01_GoldAnchor_Formula.md) · [支线裁决](M01_GoldAnchor_CPU_Sidecar/M01_GoldAnchor_GO_STOP.md)\n")
    return result.split("\n")[0]


def main():
    receipt=read(REPORT/"decision_inputs.json")
    rows=csvrows(P/"P383_Throughput_Comparison.csv")
    warm=[r for r in rows if r["split"]=="warm"]
    cold=[r for r in rows if r["split"]=="cold"]
    e=receipt["comparison"]
    if receipt["independent_candidate"]:
        raise SystemExit("The independent gate has passed. Run independent confirmation before publishing closure.")
    comparisons=[]
    for arm in sorted({r["arm"] for r in warm}):
        x=[r for r in warm if r["arm"]==arm]
        comparisons.append(dict(arm=arm,warm_n=len(x),tasks=sum(int(r["tasks"]) for r in x),
            mean_makespan=mean(float(r["makespan_s"]) for r in x),
            median_makespan=median(float(r["makespan_s"]) for r in x),mean_unique_per_min=mean(float(r["plausible_unique_per_min"]) for r in x),
            all_correct=all(r["cif_semantics_pass"]=="True" for r in x),
            median_peak_rss_mib=median(float(r["rss_sum_kib"])/1024 for r in x),
            median_p95=median(float(r["p95_latency"]) for r in x),
            median_maxslow=median(float(r["max_slow_wait"]) for r in x)))
    csvwrite(OUT/"P386_Baseline_Comparison.csv",comparisons)
    bl=receipt["fastest_comparator"]
    supplemental_report(rows,bl)
    quality_line=quality_overview(rows)
    pp="待核"
    if e:
        pp=f"{e['effect']*100:+.2f}%（95% 区间 {e['ci_low']*100:+.2f}% 至 {e['ci_high']*100:+.2f}%）"
    effects=csvrows(P/"paired_effects.csv")
    throughput=next((r for r in effects if r["control"]==bl and r["metric"]=="plausible_unique_per_min"),None)
    equivalent=receipt["whole_corpus_identical"]
    if not equivalent:
        status="INCONCLUSIVE"
        why="至少一对任务的状态或严格数值证据不一致。"
    elif e and e["ci_high"]<.05 and throughput and float(throughput["ci_high"])<.05 and len(warm)==40:
        status="STOP"
        why="固定 CPU 工作负载和当前策略下，未达到预设的 5% 端到端收益门。"
    else:
        status="INCONCLUSIVE"
        why="现有批次没有达到独立确认所需精度、效果或负载广度。"
    tp="未核" if throughput is None else f"{float(throughput['effect'])*100:+.2f}%（95% 区间 {float(throughput['ci_low'])*100:+.2f}% 至 {float(throughput['ci_high'])*100:+.2f}%）"
    lpt=next((r for r in effects if r["control"]=="B5" and r["metric"]=="makespan_s"),None)
    lpt_line="" if lpt is None or bl=="B5" else f"对只需预测成本的 LPT，S01 降时 {float(lpt['effect'])*100:+.2f}%，其 95% 区间为 {float(lpt['ci_low'])*100:+.2f}% 至 {float(lpt['ci_high'])*100:+.2f}%。"
    scope=f"共 {receipt['batches']} 批真实执行，其中暖态 {len(warm)} 批、冷态 {len(cold)} 批。资源消融/压力/工作负载 {receipt['batches']-len(warm)-len(cold)} 批。相对最强暖态基线 {bl}，完整批降时为 {pp}，合理唯一 CIF/min 变化为 {tp}。{lpt_line}S01 在四种开发负载子集中的 {receipt['workload_positive']}/4 优于 LPT。"
    ind="P385 开启门未过。没有读取 P146 Final，独立工作负载未执行。"
    for name in ("Independent_Workloads","Paired_Scheduling_Results","Makespan_Results","Throughput_Results","Resource_Results","Quality_Results"):
        csvwrite(F/f"P385_{name}.csv",[dict(status="NOT_RUN",reason=ind)])
    (F/"P385_95CI_Analysis.md").write_text("# 独立区间\n\nNOT_RUN。"+ind+"暖态排列共有一批任务，区间只描述这批次。\n")
    (F/"P385_GO_STOP_Decision.md").write_text("# P385\n\n**NOT_RUN。** "+ind+"\n")
    (A/"P384_GPU_Scaling.csv").write_text("status,reason\nHARDWARE_BLOCKED,P96 CPU lock and all compute-1 GPUs occupied at preflight\n")
    (P/"P383_Async_Benchmark_Protocol.md").write_text("# P383 预注册执行\n\n[冻结执行合同](../manifests/prereg.md) · [源码身份](../manifests/execution_source_lock.json) · [真实 Worker 资源](../manifests/cpu_map.json)\n\n同一批任务同时入外队列，真实阶段结束决定下一次派工。暖态将池启动排除，冷态为每臂新建后端和 Worker。共同依赖导入单列，沿用宿主 OS 页缓存。[冷启动和各负载结果](../P386_Dev_Benchmark_Context.md)。\n")
    copyfile(MAN/"benchmark_roster.json",P/"workload_manifest.json")
    roster=read(MAN/"benchmark_roster.json")
    csvwrite(P/"P383_Workload_Manifest.csv",roster)
    (IM/"P382_GO_STOP_Decision.md").write_text("# 运行合同\n\n异步工程运行已执行。正确性比对见 [P383 状态与 CIF](../P383_real_async_benchmark/same_frozen_results.csv)。\n")
    (P/"P383_GO_STOP_Decision.md").write_text(f"# P383 决策\n\n**{status}。** {scope} {why} {ind}\n")
    (A/"P384_GO_STOP_Decision.md").write_text(f"# P384 决策\n\nCPU 消融与资源条件比较保留完整实测。GPU 为 HARDWARE_BLOCKED。P385 门未过，因为 {why} 各消融为单次批。[消融和压力条件的逐项结果](../P386_Dev_Benchmark_Context.md)。\n")
    r=[x for x in rows if x["arm"]=="B7"]
    starve=f"""# 调度公平性与队列

S01 共 {len(r)} 个实际 CPU 批。共观察到 {sum(int(x["age_overrides"]) for x in r)} 轮老化允许候选通过软信用，候选可能仍需等待派工。最大首派等待 {max(float(x["max_initial_wait"]) for x in r):.3f}s，慢组最大首派等待 {max(float(x["max_slow_wait"]) for x in r):.3f}s。所有派工与排队事件来自真实 Worker 主机单调钟。资源等待轮询计数含忙等待与软信用拒绝。实验为有限批完成测试，不能证明无限到达过程无饥饿。

八臂各阶段资源槽位相同。P96 活跃段总和除以固定 CPU 核份额边界可估计 Worker 槽占用，和操作系统真正的 CPU 使用率有区别。RSS 是多个 Worker 的离散 RSS 聚合，可能重复共享页。
"""
    (A/"P384_Starvation_Analysis.md").write_text(starve)
    (P/"P383_Queue_Analysis.md").write_text(starve)
    table="\n".join("| "+" | ".join([x["arm"],str(x["warm_n"]),f3(x["mean_makespan"]),f3(x["mean_unique_per_min"]),f3(x["median_p95"]),f3(x["median_maxslow"])])+" |" for x in comparisons)
    (OUT/"P386_GO_STOP_Decision.md").write_text(f"""# P386 最终裁决

**{status}。** {why} {scope} {ind}

| 策略 | 暖批 | 平均 Makespan s | 平均合理唯一 CIF/min | 批 P95 延迟中位 s | 慢组最大等待中位 s |
|---|---:|---:|---:|---:|---:|
{table}

结果一致性 {'全部通过' if equivalent else '出现不一致'}。{quality_line} 本次使用固定 P96 的 CPU 多阶段异步执行。GPU 阶段为 HARDWARE_BLOCKED。有效 CIF 计数以冻结合理状态和复算文件 SHA 为准。任务面板内约化组成均异，已核 P96 保留输入元素。因此此面板中合格单任务 CIF 可作为独立唯一结构计数。暖态跨中断前后两次执行会话，五种顺序共享同一结构面板，配对区间只描述该面板。历史成本基线 B3 利用同一请求已有的旧回执，新任务可用的预测基线见 B5。冷态使用共同 Python 依赖导入与逐臂独立载入模型的口径。[消融、冷态和逐排列结果](P386_Dev_Benchmark_Context.md)。

保持 C2 为第一创新点，D4 为系统模块，D01/有序 FP64 为工程优化。S01 当前得不到独立算法创新结论。
""")
    cpu=sum(float(x["cpu_quota_core_h"]) for x in rows)
    cpu_s=sum(float(x["worker_cpu_s"]) for x in rows)
    controller=sum(float(x["overhead_cpu_s"]) for x in rows)
    cold_records,imports=cold_metrics(rows)
    cold_pools=sum(float(r["cold_start_s"]) for r in cold_records)
    quoted_import=f"{imports:.2f}" if imports is not None else "未核"
    e=csvrows(OUT/"P383_real_async_benchmark/same_frozen_results.csv")
    benchmark_quality=f"{sum(x['case_correct']=='True' and x['disk_sha_ok']=='True' for x in e)}/{len(e)}"
    (OUT/"P386_Compute_Cost_Summary.md").write_text(f"# 资源台账\n\n实际 GPU 0 GPU·h。计入汇总的 P96 执行窗口分配 {cpu:.3f} CPU core·h，Worker Python 进程 CPU {cpu_s:.2f} 秒，调度器进程 CPU {controller:.2f} 秒。分配时间包含闲置，进程 CPU 数不包括其外部 xTB 子进程 CPU。正式窗统计未含 P381、旁路和冻结回归。冷池逐臂初始化合计 {cold_pools:.2f} 秒，恢复时共同库初始化 {quoted_import} 秒。宿主为共享服务器。\n")
    (OUT/"P386_Claim_Evidence_Matrix.md").write_text(f"""# 论断与边界

| 论断 | 证据 |
|---|---|
| 结构特征和阶段时长相关 | P381 真实配对，跨组成组已分开，相关性与预测误差有明显差距 |
| 真实多阶段异步工作 | {receipt['batches']} 个实测批和原始 dispatch/release/finish |
| 对最强简单基线端到端收益 | {bl}，{pp}，只在 12 任务的五种顺序 |
| 合理唯一结构、CIF 数值 | {benchmark_quality} 个回执与同一冻结归档严格对照，逐请求回执和 CIF 文件保存 |
| GPU 异构与独立效果 | HARDWARE_BLOCKED / NOT_RUN |
| 独立算法贡献 | 当前 {status}，相对成熟规则的增量未被确认 |
""")
    (OUT/"P386_Second_Contribution_Recommendation.md").write_text("# 论文定位\n\n不将当前 S01 列为第二算法创新。真实同后端调度、阶段资源测量和正确性审计可写为工程评估。若进一步投入，优先检查真正可迁移的异构阶段、冻结另一批任务和精确估算分布的需要，再决定是否增加独立资源。R02 是尚未经过同等执行成本确认的备选。\n")
    m=report_m01()
    (OUT/"P386_README.md").write_text(f"""# P381–P386 交付导览

**{status}。** {scope} {why}  GPU 0 GPU·h，硬件异构门 HARDWARE_BLOCKED。{ind}

- [历史成本与预测](P386_P381_Historical_Profile.md)
- [异步调度实现](P386_Scheduler_Architecture.md) · [真实批次](P386_Async_Benchmark_Results.csv) · [基线](P386_Baseline_Comparison.csv)
- [配对效应](P386_Paired_Effects.csv) · [同会话敏感性](P386_SameSession_Sensitivity.csv) · [机制消融](P386_Ablation_Results.csv) · [资源](P386_Compute_Cost_Summary.md) · [各阶段测量边界](P386_Dev_Benchmark_Context.md)
- [Gold Anchor](P386_M01_GoldAnchor_Sidecar.md) · [论文定位](P386_Second_Contribution_Recommendation.md)
- [最终裁决](P386_GO_STOP_Decision.md) · [封存 SHA256](SHA256SUMS)

Gold Anchor 独立支线：{m}
""")
    mapfiles={
        "P381_Historical_Profile.md":PR/"P381_P96_Cost_Analysis.md", "Task_Cost_Model.md":PR/"P381_P96_Cost_Analysis.md",
        "Stage_Cost_Profile.csv":PR/"P381_Stage_Cost_Profile.csv","Cost_Prediction_Results.csv":PR/"P381_Cost_Prediction_Results.csv",
        "Resource_Requirement_Profile.csv":PR/"P381_Resource_Requirement_Profile.csv","S01_Algorithm.md":IM/"P382_S01_Algorithm.md",
        "Scheduler_Architecture.md":IM/"P382_Scheduler_Architecture.md","Scheduling_Trace.csv":P/"P383_Scheduling_Trace.csv",
        "Async_Benchmark_Results.csv":P/"P383_Throughput_Comparison.csv","Makespan_Comparison.csv":P/"P383_Makespan_Comparison.csv",
        "Throughput_Comparison.csv":P/"P383_Throughput_Comparison.csv","Resource_Utilization.csv":P/"P383_Resource_Utilization.csv",
        "Ablation_Results.csv":A/"P384_Ablation_Results.csv","Workload_Generalization.csv":A/"P384_Workload_Generalization.csv",
        "Starvation_Analysis.md":A/"P384_Starvation_Analysis.md","Independent_Confirmation.csv":F/"P385_Paired_Scheduling_Results.csv",
        "Paired_Effects.csv":P/"paired_effects.csv",
        "Next_20_Directions_Registry.csv":EX/"P371_P375_historical_mtp_reassessment/P375_Next_20_Directions_Registry.csv",
    }
    if (P/"P383_Scheduling_Trace.csv").is_file():
        copyfile(P/"P383_Scheduling_Trace.csv",IM/"P382_Scheduling_Trace.csv")
    for name,path in mapfiles.items():
        target=OUT/("P386_"+name)
        if path.suffix==".md":
            rel=path.parent.relative_to(OUT)
            import re
            s=path.read_text()
            s=re.sub(r"\]\(([^()/]+)\)", lambda m:f"]({rel}/{m[1]})",s)
            target.write_text(s)
        elif path.is_file():
            copyfile(path,target)
        else:
            csvwrite(target,[dict(status="NOT_RUN",reason="No finished matching measurement")])
    directions=csvrows(OUT/"P386_Next_20_Directions_Registry.csv")
    for row in directions:
        row["p386_disposition"]=status if row["id"]=="S01" else (
            "GOLD_ANCHOR_MECHANISM_ONLY" if row["id"]=="M01" else "RETAIN_AS_INDEPENDENT_CANDIDATE" if row["id"]=="R02" else "UNTOUCHED")
    csvwrite(OUT/"P386_Next_20_Directions_Registry.csv",directions)
    print(status,scope,m)


if __name__=="__main__":
    main()
