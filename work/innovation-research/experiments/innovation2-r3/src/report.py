"""Write the cold-start comparison and factorial effects directly from the audits."""
import json
from pathlib import Path
from statistics import mean

WAVE = Path(__file__).resolve().parents[1]


def audit(name):
    file = WAVE / "raw" / f"{name}-audit.json"
    return json.loads(file.read_bytes()) if file.exists() else {}


def comparison(data, candidate, title):
    if not data.get("complete"):
        return []
    output = [f"### {title}", "",
              "| 区组 | 首池版 s | 共享版 s | 新方案 s | 合理唯一 CIF | 较首池 | 较共享 | 达标 |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for name, block in data["blocks"].items():
        arms = block["arms"]
        g1 = block["changes_pct"]["fenced"]
        g2 = block["changes_pct"]["shared"]
        marker = "是" if block["passes"] else "否"
        output.append(f"| {name.upper()} | {arms['fenced']['total_s']:.2f} | {arms['shared']['total_s']:.2f} | "
                      f"{arms[candidate]['total_s']:.2f} | {arms[candidate]['reasonable_unique']} | "
                      f"{g1:+.2f}% | {g2:+.2f}% | {marker} |")
    totals = data["totals"]
    effects = data["effects"]
    worst = effects["shared"]["min_pct"]
    labels = ("首池触发", "共享", "新方案")
    headline = "、".join(f"{label} {totals[key]['cifs_min']:.2f}" for label, key in
                         zip(labels, ("fenced", "shared", candidate), strict=True))
    secure = "逐请求一致" if all(x["parity_ok"] for x in data["blocks"].values()) else "检测到输出差异"
    interval = effects["shared"]["block_bootstrap_ci_pct"]
    output.extend(["", f"合并吞吐（合理唯一 CIF/min）为{headline}。新方案较共享版合并变化 "
        f"{effects['shared']['pooled_pct']:+.2f}%，最小区组变化 {worst:+.2f}%，成对区组重采样区间 "
        f"[{interval[0]:.2f}%, {interval[1]:.2f}%]。全阶段共计 "
        f"{totals[candidate]['reasonable_unique']} 份合理唯一 CIF，D4 选中 "
        f"{totals[candidate]['d4_selected_unique']} 份。各时间列由独立冷进程到最后一次 D4，{secure}。", ""])
    return output


def factorial(data, title):
    if not data.get("complete"):
        return []
    totals = data["totals"]
    a = data["pooled_attribution"]
    blocks = data["blocks"]
    n = len(blocks)
    first = data.get("pooled_first_publication_attribution", {}).get("factors", {})
    labels = ("语法表固化", "并行原生校验", "自适应调度")
    output = [f"### {title}", "",
              "| 因素 | 首池发布归因节省 s | 完整交付归因节省 s | 完整交付区组范围 s | 全开较单项移除的吞吐变化 |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for label, (key, f) in zip(labels, a["factors"].items(), strict=True):
        times = [b["attribution"]["factors"][key]["shapley_s"] for b in blocks.values()]
        early = f"{first[key]['shapley_s']/n:+.2f}" if key in first else "待复核"
        output.append(f"| {label} | {early} | {f['shapley_s']/n:+.2f} | {min(times):+.2f} 至 {max(times):+.2f} | "
                      f"{f['removal_relative_throughput_pct']:+.2f}% |")
    all0, all1 = (totals[k] for k in ("t0v0a0", "t1v1a1"))
    output.extend(["",f"全关组平均 {all0['seconds']/n:.2f} 秒，全开组平均 {all1['seconds']/n:.2f} 秒，"
                        f"合计差值 {a['total_s']/n:+.2f} 秒/区组。从全开组改为每池同步等待后，平均变化 "
                        f"{a['streaming_only_s']/n:+.2f} 秒/区组。正归因表示该因素平均缩短完整交付时间。"
                        "单项移除只比较其余因素全开时的两组。", "",
                   "| T | V | A | "+" | ".join(n.upper()+" s" for n in blocks)+" | 平均 s |",
                   "| ---: | ---: | ---: | "+" | ".join("---:" for _ in blocks)+" | ---: |"])
    for arm in sorted(totals):
        times = [block["arms"][arm]["total_s"] for block in blocks.values()]
        code = (arm[1],arm[3],arm[5]) if arm != "sync" else ("1","同步","1")
        output.append("| "+" | ".join((*code, *(f"{v:.2f}" for v in times), f"{mean(times):.2f}"))+" |")
    output.extend(["",f"完整性及逐请求输出核验{'通过' if data['passes'] else '未通过'}。全开组合在各区组共 "
                       f"{all1['reasonable_unique']} 份合理唯一 CIF，D4 选中 {all1['d4_selected_unique']} 份。", ""])
    return output


def main():
    first, refined, cost, abl, new_abl = map(audit, ("confirm", "refined", "cost", "ablation", "cost-ablation"))
    go = (refined.get("passes") and abl.get("passes")) or (cost.get("passes") and new_abl.get("passes"))
    decision = "通过" if go else "尚未满足 R3 验收门槛"
    out = ["# 第 236 项扩大复验与消融", "", "## 验收结论", "", decision+"。", "",
           "每个独立区组须在两条强基线之上达到至少 10% 的合理唯一 CIF/min 增益，"
           "并完成逐请求输出核验。评估范围从 GPU 和 CPU 工作进程冷启动起，直到最后一个池完成 D4。"
           "所有协议用同一 B3 重构内核。", "",
           "## 独立复验", ""]
    for data, arm, title in (
        (first,"split","初版，恢复验证集上的 72 个新组成与 216 条请求"),
        (refined,"readiness","就绪调度修订版，另 48 个新组成与 144 条请求"),
        (cost,"cost","成本调度修订版，48 个独立 JARVIS-DFT 组成与 144 条请求"),
    ):
        out += comparison(data, arm, title)
    diag_file=WAVE/"raw/q-diagnosis.json"
    if diag_file.is_file():
        diag=json.loads(diag_file.read_bytes())
        out.extend(["## Q 区组诊断重放", "",
            "两轮重放使用原组成、权重和随机带，轮换方法顺序，并追加主机压力、P 核频率及 GPU 使用率采样。"
            "原 Q 结果保留在独立验收。原始 Q 运行缺少连续机器负载遥测。", "",
            "| 轮次 | 首池触发 s | 共享 s | 成本版 s | 成本版较共享吞吐 |",
            "| --- | ---: | ---: | ---: | ---: |"])
        for name,row in diag["runs"].items():
            value=[row["arms"][arm]["total_s"] for arm in ("fenced","shared","cost")]
            relative=row["relative_gain_pct"]["shared"]
            out.append(f"| {name} | {value[0]:.2f} | {value[1]:.2f} | {value[2]:.2f} | {relative:+.2f}% |")
        replay_cost=sum(row["arms"]["cost"]["total_s"] for row in diag["runs"].values())
        replay_shared=sum(row["arms"]["shared"]["total_s"] for row in diag["runs"].values())
        out.extend(["",f"计入原始运行的三轮合并结果中，成本版相对共享版吞吐变化 "
                    f"{100*(replay_shared/replay_cost-1):+.2f}%。"
                    f"九次运行的逐请求、B3 和 D4 一致性{'通过' if diag['parity_all_9_runs'] else '未通过'}。",
                    "", "[诊断与机器负载摘要](../raw/q-diagnosis.json)", ""])
    out.extend(["## 因子消融", ""])
    out += factorial(abl,"就绪调度修订版，24 个新组成，三个权重")
    out += factorial(new_abl,"成本调度修订版，另 24 个 JARVIS-DFT 组成，三个权重")
    out.extend(["## 实验口径与证据", "",
          "- [控制条件与计时边界](protocol.md)",
          "- [复验命令](reproduction.md)",
          "- [区组吞吐图](cold-delivery-throughput.png)",
          "- [成本调度和回退修订](cost-method.md)",
          "- [组成和试验封存](../config/roster-seal.json)",
          "- [独立 JARVIS-DFT 组成与来源](../config/external-seal.json)",
          "- [初版逐区组复核](../raw/confirm-audit.json)",
          "- [就绪修订逐区组复核](../raw/refined-audit.json)",
          "- [就绪修订三因素复核](../raw/ablation-audit.json)"])
    if audit("cost-dev").get("complete"):
        out.append("- [两个原样本的成本调度诊断](../raw/cost-dev-audit.json)")
    if cost.get("complete"):
        out.append("- [成本修订逐区组复核](../raw/cost-audit.json)")
    if new_abl.get("complete"):
        out.append("- [成本修订三因素复核](../raw/cost-ablation-audit.json)")
    (WAVE/"reports/decision.md").write_text("\n".join(out)+"\n")


if __name__ == "__main__":
    main()
