"""Produce a signed-off interpretation of the measured fixed-grid ceiling."""
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
ARMS = ("b6g6", "b6g3", "b6g2", "b6g1", "b3g3", "b3g1")
REPEATS = ("r1", "r2")


def sec(value):
    return f"{value:.3f}" if value is not None else "未记录"


def main():
    study = json.loads((RAW/"sweep-audit.json").read_bytes())
    cpu_check = json.loads((RAW/"c2-reference.json").read_bytes())
    assert study["completed"] == 72
    runs = study["samples"]
    result = study["best"]
    keys = ("new_requests", "geometry", "proxy", "d4", "optimizer_trace", "queue_exact", "weights")
    parity_good = sum(all(values.get(key, False) for key in keys) for values in study["parity"].values())
    raw_order = sum(values["proxy_publication_order"] for values in study["parity"].values())
    passed = result["passes_all"] and parity_good == len(runs)
    n = 2 * study["total_unique_check"]
    best = result["best_fixed"]
    count = sum(row["gain_pct"] > 10 for row in result["blocks"].values())
    overall_best = 60*n/result["per_fixed_seconds"][best]
    overall_oracle = 60*n/result["oracle_seconds"]
    doc = [
        "# RTX 4090 固定阶段并发上界实验", "",
        f"**{'GO 候选' if passed else 'STOP'}。** 48 个新组成、六组种子、六种预置并发组合，各两次冷进程，共 72 次。"
        f"每组各自取实测最快配置，相对全局最佳固定配置 **{best}** 的合并吞吐增益为 "
        f"**{result['oracle_gain_pct']:+.2f}%**，六组中 **{count}/6** 超过 10%。"
        f"吞吐为 **{overall_best:.2f} → {overall_oracle:.2f}** 个合理唯一 CIF/min。",
        "",
        "## 全局相同固定配置",
        "",
        "| 配置 | B3 并发上限 | GFN‑FF helper 上限 | 合计耗时 s | 合理唯一 CIF/min | B3 排队 P95 s | GFN‑FF P95 执行 s | 许可等待 P95 s |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm in ARMS:
        t = result["per_fixed_seconds"][arm]
        helper = study["helper_summary"][arm]
        doc.append(f"| {arm} | {arm[1]} | {arm[-1]} | {t:.2f} | {60*n/t:.2f} | {sec(helper['b3_wait']['p95'])} | "
                   f"{sec(helper['helper_service']['p95'])} | {sec(helper['helper_wait']['p95'])} |")
    doc += [
        "", "## 每组可选实测最优配置", "",
        "| 新组成组 | 两次冷启动的最佳配置 | 最佳固定 s | 每组 Oracle s | 相对增益 |",
        "|---|---|---:|---:|---:|",
    ]
    for block, v in result["blocks"].items():
        doc.append(f"| {block.upper()} | {v['recommended']} | {v['fixed_s']:.2f} | {v['oracle_s']:.2f} | {v['gain_pct']:+.2f}% |")
    doc += ["", "每组 Oracle 可以事后从六种真实固定配置中选择。这个上界覆盖本次静态配置网格，在线按池切换、捡取同一臂的最小单次耗时及未实测配置均未计入。",
            "", "### 另一轮验证选择的稳定性", ""]
    for cross in study["cross_selection"]:
        per_group = "，".join(f"{name.upper()} {row['gain_pct']:+.2f}%" for name, row in cross["blocks"].items())
        doc.append(f"- 用 {cross['selection']} 选各组配置及全局固定配置 {cross['best_fixed']}，在 "
                   f"{cross['measured']} 实跑结果上核算合并增益 {cross['pooled_pct']:+.2f}%。{per_group}。")
    noise = []
    for block in "abcdef":
        for arm in ARMS:
            times = [runs[f"{r}-{block}-{arm}"]["stats"]["total_s"] for r in REPEATS]
            noise.append(100*(max(times)/min(times)-1))
    doc += ["", f"同一组成组、同一配置两次冷进程的较慢值相对较快值，中位差为 {median(noise):.2f}%。"]
    doc += ["", "## GFN‑FF 长尾归因", "",
            "| 固定配置 | 有效调用数 | 匹配输入调用数 | helper 原生执行累计 s | 许可等待累计 s | Linux 就绪队列 p95 s |",
            "|---|---:|---:|---:|---:|---:|"]
    for arm, s in study["helper_summary"].items():
        doc.append(f"| {arm} | {s['helper_service']['n']} | {s['matched_calls']} | {s['helper_service']['sum']:.2f} "
                   f"| {s['helper_wait']['sum']:.2f} | {sec(s['run_queue']['p95'])} |")
    doc += ["",
            "GFN‑FF 的许可等待在进入 helper 本体前，Linux 就绪队列等待则发生于已经拿到许可之后。GFN‑FF 目标构造更外层，还包括输入准备和求解约束构造。就绪队列、CPU 消耗、实际开始/结束与同一输入哈希在逐调用收据中独立记录。",
            "",
            "### 同输入慢调用对照", "",
            "| 时段／组成 | 请求 | 配置 | 固定核 | 本体墙钟 s | 进程 CPU s | 就绪等待 s | 许可等待 s | 与同核 D4 派发区间重叠 s |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    baseline_calls = []
    for r in REPEATS:
        for b in "abcdef":
            baseline_calls.extend((r,b,c) for c in runs[f"{r}-{b}-b6g6"]["gfn_calls"])
    key = lambda row: (row["request"],row["index"],row["nbf_sha256"])
    cases = [max((x for x in baseline_calls if x[:2] == ("r1","a")), key=lambda item:item[2]["service_s"]),
             max(baseline_calls, key=lambda item:item[2]["service_s"])]
    for r,b,reference in dict.fromkeys((r,b,key(c)) for r,b,c in cases):
        for arm in dict.fromkeys(("b6g6","b6g1",best)):
            rows = [v for v in runs[f"{r}-{b}-{arm}"]["gfn_calls"] if key(v) == reference]
            if rows:
                c = rows[0]
                doc.append(f"| {r}/{b.upper()} | {c['request']} | {arm} | {c['core']} | "
                           f"{sec(c['service_s'])} | {sec(c['cpu_s'])} | {sec(c['run_queue_s'])} | "
                           f"{sec(c['q_s'])} | {sec(c['d4_dispatch_overlap_s'])} |")
    doc += ["",
            "同核 D4 派发区间含工作进程通信和就绪等待。它与 GFN‑FF Linux 就绪等待可互证时序重叠，单独不足以归因给某一个进程。"
            "各阶段所用核心频率和系统压力保留为相关观测。即使限流使 helper 执行段缩短，新增许可等待仍可能推迟最终 D4。",
            "", "## 冻结一致性与决策", "",
            f"{parity_good}/72 次与组内参考的完整候选、独立随机带、B3 求解轨迹、CIF 字节、代理数值和 D4 选择一致。"
            f"其中 {raw_order}/72 次连代理输出的物理发布顺序也相同。代理比较按结构内容重排，保留原始发布顺序。"
            f"144 条参考候选与冻结 C2 逐词核对，覆盖 {cpu_check['reference_checked']['chosen_tokens']:,} 个自由词元。",
            "",
            "CPU 后端沿用六个固定工作进程与实际原生校验，D4 保留原有核心 10 绑定。"
            "计时包含真实 GPU 加载、生成和整条流程完成，未人为清空系统页缓存。另有常驻 GPU 进程在开跑时占用 485 MiB。"
            "主吞吐分母沿用既有在线运行回执。源归档冻结标签、C2、B3、E3 与 D4 均保留。未实现在线控制器或训练模型，R3 暂缓。",
            "",
            "[72 次实测审计](../raw/sweep-audit.json) · [候选 C2 核对](../raw/c2-reference.json) · "
            "[配置与种子](../config/protocol.md) · [复现命令](Reproduction.md) · [SHA 校验](EVIDENCE_SHA256SUMS)", ""]
    (ROOT/"reports/Contention_Ceiling.md").write_text("\n".join(doc))


if __name__ == "__main__":
    main()
