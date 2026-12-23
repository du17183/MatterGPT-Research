"""Describe measured workload sensitivity, fixture continuity and actual cold startup."""
from collections import Counter
from statistics import mean

from common_s01 import OUT, MAN, csvrows, read


def number(row, key):
    return float(row[key])


def table_row(*fields):
    return "| " + " | ".join(map(str, fields)) + " |"


def cold_metrics(rows):
    records = sorted((x for x in rows if x["split"] == "cold"), key=lambda x: x["arm"])
    broker = [read(p) for p in sorted((MAN/"resume_runs").glob("*/broker_import.json"))]
    seconds = broker[-1]["library_import_s"] if broker else None
    return records, seconds


def supplemental_report(rows, strongest):
    root = OUT/"P386_Dev_Benchmark_Context.md"
    sections = ["# P383/P384 执行条件与描述性复核", "",
                "五种暖态输入顺序共享同一 12 个任务。表中效应为完整批墙钟差，负值代表 S01 更快。"]
    warm = {(r["workload"],r["arm"]):r for r in rows if r["split"]=="warm"}
    attempts = sorted((MAN/"resume_runs").glob("*/pending.json"))
    restarted = set(read(attempts[0])["warm"]) if attempts else set()
    if strongest:
        sections.extend(["", "| 输入顺序 | 最快暖态基线 s | S01 s | S01 相对差 | 两臂会话 |",
                         "|---|---:|---:|---:|---|"])
        for x in ("original","random","small_first","alternating","resource_mix"):
            a,b = warm.get((x,strongest)),warm.get((x,"B7"))
            if a is None or b is None:
                continue
            t,z = number(a,"makespan_s"),number(b,"makespan_s")
            origins = ["恢复后" if r["directory"] in restarted else "恢复前" for r in (a,b)]
            sections.append(table_row(x,f"{t:.3f}",f"{z:.3f}",f"{(z/t-1)*100:+.2f}%", "/".join(origins)))
    sections.extend(["", "暖态同序配对同时报告两段会话。共享主机的资源争用与缓存温度可以改变墙钟。"
                     "相同任务集合的五次排列反映顺序与计时波动，无法代表五套独立结构。[仅同会话的描述性区间](P386_SameSession_Sensitivity.csv)。"])
    all_cold, seconds = cold_metrics(rows)
    if all_cold:
        sections += ["", "## 模型与 Worker 冷启动", "",
                     f"共同 Python 依赖导入 {seconds:.3f} 秒。各臂独立加载同一 CPU 版 NequIP，并建立尚未处理任务的 Worker。"
                     "各臂报告模型/进程初始化与任务计算。磁盘页缓存沿用宿主状态。" if seconds is not None
                     else "各臂从未处理过任务的模型与 Worker 开始。共同 Python 导入没有可关联记录。",
                     "", "| 臂 | 模型及 Worker 初始化 s | 重建任务 s | 两者合计 s |",
                     "|---|---:|---:|---:|"]
        for r in all_cold:
            sections.append(table_row(r["arm"],*(f"{number(r,k):.3f}" for k in
                            ("cold_start_s","makespan_s","from_cold_s"))))
    sections += ["", "## 机制消融", "",
                 "每种消融实际执行同一混合队列一次。A2 仅去掉软阶段匹配奖励，所有硬性资源槽继续执行。"
                 "A1 将预估总成本均分到三个阶段。A3 固定初始成本。A4 关闭软信用背压。"
                 "A5 不给各任务的下游估计加预测误差余量，批级信用线保持共用。A6 关闭等待老化。"
                 "A7 是 SPT，A8 是资源贪心。单次观测只描述方向。",
                 "", "| 臂 | 完整批 s | 对完整 S01 的变化 | P95 s | 合理唯一 CIF/min |",
                 "|---|---:|---:|---:|---:|"]
    group = {r["arm"]:r for r in rows if r["split"]=="ablation"}
    if "B7" in group:
        for arm in ["B7", *(f"A{i}" for i in range(1,9))]:
            if arm not in group:
                continue
            r = group[arm]
            total = number(r,"makespan_s")
            delta = (total/number(group["B7"],"makespan_s")-1)*100
            sections.append(table_row(arm, f"{total:.3f}", f"{delta:+.2f}%",
                             f"{number(r,'p95_latency'):.3f}", f"{number(r,'plausible_unique_per_min'):.3f}"))
    else:
        sections.append("未得到完整 S01 消融锚点。")
    sections += ["", "## 负载、核与内存条件", "",
                 "小结构、大结构、角键代理偏重以及慢/失败偏重均取自同一开发面板。"
                 "控制与 S01 各用完全相同的子面板和资源。RSS 是进程当前常驻内存之和，含可能重复的共享页。",
                 "", "| 条件 | 控制 | 对数 | 控制 s | S01 s | S01 降时 | S01 峰值 RSS GiB | S01 计算核·秒/合格 CIF |",
                 "|---|---|---:|---:|---:|---:|---:|---:|"]
    for split, control in (("workload","B5"),("cpu","B5"),("memory","B1"),("worker","B5")):
        cohorts = sorted({x["workload"] for x in rows if x["split"]==split})
        for cohort in cohorts:
            pair = {r["arm"]:r for r in rows if r["split"]==split and r["workload"]==cohort}
            if control not in pair or "B7" not in pair:
                continue
            a,b = pair[control],pair["B7"]
            t,z = number(a,"makespan_s"),number(b,"makespan_s")
            cost = b["assigned_core_s_per_plausible_cif"]
            sections.append(table_row(f"{split}/{cohort}",control,b["tasks"],f"{t:.3f}",f"{z:.3f}",
                             f"{(1-z/t)*100:+.2f}%",f"{number(b,'rss_sum_kib')/1048576:.3f}",
                             f"{float(cost):.3f}" if cost else "NA"))
    sections += ["", "运行时资源记录保存了分阶段核租约、尾延迟、失败和超时。单批消融无法判断每个模块的稳定独立贡献。"]
    root.write_text("\n".join(sections)+"\n")


def quality_overview(rows):
    q = csvrows(OUT/"P383_real_async_benchmark/same_frozen_results.csv")
    result = Counter(row["status"] for row in q)
    counter = sum(int(r["timed_out"]) for r in rows)
    exact = sum(r["case_correct"]=="True" and r["disk_sha_ok"]=="True" for r in q)
    count = sum(bool(r["cif_sha256"]) for r in q)
    peak = max(number(r,"rss_sum_kib") for r in rows)/1048576
    overhead = mean(number(r,"decision_s")/number(r,"makespan_s") for r in rows)*100
    return f"严格一致 {exact}/{len(q)} 个任务回执，有 CIF 的任务 {count} 个。" \
           f"状态计数为 {dict(sorted(result.items()))}，含 {counter} 个超时。" \
           f"进程聚合峰值 RSS 最高 {peak:.2f} GiB，平均每批做派工选择的墙钟占比 {overhead:.2f}%。"
