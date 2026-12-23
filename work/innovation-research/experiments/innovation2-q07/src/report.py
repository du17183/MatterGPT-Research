"""Write the experiment comparison and stage decision from completed audits."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports"
NAMES = {"g0": "G0 冻结 IID", "g1": "G1 温度与 Top-p", "g3": "G3 周期边协同"}


def read(path):
    return json.loads(path.read_bytes())


def gpu_section(pilot, heading):
    totals = pilot["totals"]
    blocks = len(pilot["runs"])
    base = totals["g0"]
    lines = [f"## {heading}", "",
             f"{base['compositions']} 个新组成，{blocks} 个配对区组。每方法实跑 {base['proposals']} 条提议、{base['online_b3_slots']} 个计时内 B3 槽。另对每池余下提议各运行一次冻结 B3，复用已完成的正式三条，恢复六条池及其所有三元组。",
             "",
             "| 方法 | 六条合理率 | 六条池合理唯一数 | 池 Oracle 上限 | Oracle 满额组成 | 实际唯一交付 | 实际满额组成 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for arm, t in totals.items():
        lines.append(f"| {NAMES[arm]} | {t['raw_reasonable']}/{t['proposals']} ({100*t['reasonable_fraction']:.2f}%) "
                     f"| {t['pool_unique']} | {t['oracle']} | {t['oracle_full']}/{t['compositions']} "
                     f"| {t['reasonable_unique']} | {t['route_full']}/{t['compositions']} |")
    lines += ["", "| 方法 | 均值结构距离 | 属性联合命中 | EForm 命中槽 | Band gap 命中槽 | 合计秒 | 合理唯一 CIF/min |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for arm, t in totals.items():
        lines.append(f"| {NAMES[arm]} | {t['mean_pool_distance']:.4f}（{t['distance_targets']} 个组成） | "
                     f"{t['joint_unique']}/{t['d4_unique']} ({100*t['joint_fraction']:.2f}%) "
                     f"| {t['eform_hit']}/{t['online_b3_slots']} | {t['gap_hit']}/{t['online_b3_slots']} "
                     f"| {t['total_s']:.2f} | {t['cif_per_min']:.2f} |")
    lines += ["",
              "| 方法 | 生成词元含 EOS | 打包前向步数，预填充＋生成 | 累计解码秒 | 在线 B3 CPU 秒 | 协同步数 |",
              "|---|---:|---:|---:|---:|---:|"]
    for arm, t in totals.items():
        lines.append(f"| {NAMES[arm]} | {t['tokens']} | {t['packed_prefill_steps']}＋{t['packed_generation_steps']} | "
                     f"{t['gpu_seconds']:.2f} | {t['reconstruction_cpu_s']:.2f} | {t['interventions']} |")
    lines += ["", "打包前向步数包括固定宽度解码的空槽和 CUDA Graph 内尾部填充。冷启动耗时另包含模型加载、CUDA Graph 捕获、进程调度和最后一次 D4。累计解码与 B3 CPU 秒是各自收据的加总。",
              "",
              "| 方法 | 合并交付变化 | 合并吞吐变化 | 各区组吞吐变化 | 未通过的护栏 | 判定 |",
              "|---|---:|---:|---|---|---|"]
    names = dict(reasonable="合理率", properties="联合属性", diversity="三维多样性",
                 pool_oracle="池 Oracle", identical_budget="统一预算")
    for arm, gate in pilot["gates"].items():
        blocks_txt = "，".join(f"{k.upper()} {v:+.2f}%" for k, v in gate["blocks_pct"].items())
        guard = "、".join(names[k] for k, passed in gate["guardrails"].items() if not passed)
        lines.append(f"| {NAMES[arm]} | {gate['volume_gain_pct']:+.2f}% | {gate['throughput_gain_pct']:+.2f}% "
                     f"| {blocks_txt} | {guard or '各项通过'} | {'通过' if gate['passed'] else '未通过'} |")
    return lines


def main():
    pilot = read(ROOT / "raw/pilot-comparison.json")
    holdout_path = ROOT / "raw/holdout-comparison.json"
    holdout = read(holdout_path) if holdout_path.exists() else None
    passed = [arm for arm, gate in pilot["gates"].items() if gate["passed"]]
    if passed and holdout is None:
        raise RuntimeError("A passing development arm requires held-out evaluation")
    lines = ["# Q07 解码比较", "",
             "实际计时仅在等六条提议、等三个 B3 槽的在线流程内进行。性质和三维距离使用冻结评价。附加诊断请求均已列账且不计入在线性能。",
             ""]
    lines += gpu_section(pilot, "RTX 4090 开发对照")
    if holdout:
        lines += [""] + gpu_section(holdout, "RTX 4090 独立持出对照")
    g3 = pilot["totals"]["g3"]
    changed, affected = 0, 0
    for block in pilot["runs"]:
        p = ROOT / "raw" / f"pilot-{block}-g3-generate/proposal-ledger"
        base = ROOT / "raw" / f"pilot-{block}-g0-generate/proposal-ledger"
        for ledger in sorted(p.glob("*.json")):
            rows = read(ledger)["proposals"]
            contrast = read(base / ledger.name)["proposals"]
            differences = sum(a["slices"] != b["slices"] for a, b in zip(rows, contrast, strict=True))
            changed += differences
            affected += differences > 0
    lines += [
        "",
        f"G3 的软重权在 {g3['interventions']} 个词元步生效，{affected}/{g3['compositions']} 个组成的 {changed}/{g3['proposals']} 条最终提议变化。逐词通过 C2，G3 的第一槽与 G0 完全一致。现有遥测只记录触发次数，未单独记录高相似度、备选质量两种门控各自拒绝的原因。",
        "",
        "G3 第一次因 PyTorch 推理张量保护在生成前退出。保留原报错与封存版本，修复推理作用域后用原种子重跑。第一次诊断也在本地工作进程连接前退出，保留日志后用同一冻结入口运行。均未产生被替换的已完成计时或候选。",
        "",
        "[开发原始审计](../raw/pilot-comparison.json) · [冻结协议](../config/protocol.md) · [复现命令](Q07_Reproduction.md)",
    ]
    if holdout:
        lines += ["", "[持出原始审计](../raw/holdout-comparison.json)"]
    (REPORT/"Q07_Decoding_Comparison.md").write_text("\n".join(lines) + "\n")
    formal = [arm for arm, gate in (holdout["gates"].items() if holdout else []) if gate["passed"]]
    stage = "GO" if formal else "STOP"
    d = ["# Q07 GO / STOP 决策", "",
         f"**Q07 {stage}。** 在 64 组成的归因中，池内重复造成 23 个 Oracle 缺额，合理候选不足造成 4 个。受限候选池的主要问题是生成了相同或等效的周期图。", ""]
    baseline = pilot["totals"]["g0"]["reasonable_unique"]
    d += [f"新开发组实测基线为 {baseline} 份，数量门槛为至少 {math.ceil(1.05*baseline)} 份。历史 Q01 若以 161 份为分母，仍需至少 170 份。",
          ""]
    for arm, gate in pilot["gates"].items():
        d.append(f"- {NAMES[arm]} 的开发交付变化 {gate['volume_gain_pct']:+.2f}%，吞吐变化 {gate['throughput_gain_pct']:+.2f}%，判定 {'通过' if gate['passed'] else '未通过'}。")
    if holdout:
        for arm, gate in holdout["gates"].items():
            count = sum(value > 10 for value in gate["blocks_pct"].values())
            d.append(f"- {NAMES[arm]} 的六组持出复验中，{count}/6 组端到端吞吐超过 10%，合并变化 {gate['throughput_gain_pct']:+.2f}%。")
    else:
        d += ["- 开发门槛无人通过，封存的独立持出未启动。"]
    d += ["", "G3 使用已完成周期边来调整其他候选的实时端点概率，是本轮验证的算法机制。实际新技术收益按 G3 自己的交付与吞吐判断。G1 是已有采样手段的对照，无法证明有新的 Transformer 算法。",
          "", "C2、B3、E3、D4 保持冻结，R3 暂缓。未训练模型。本轮证据未提供扩大训练或修改 Transformer 架构与训练目标的依据。后续处置遵循本轮开发和正式门槛。",
          "", "[归因报告](Q07_Failure_Attribution.md) · [生成诊断](Q07_Generation_Diagnosis.md) · [配对实测](Q07_Decoding_Comparison.md) · [证据校验清单](EVIDENCE_SHA256SUMS)"]
    (REPORT/"Q07_GO_STOP_Decision.md").write_text("\n".join(d) + "\n")


if __name__ == "__main__":
    main()
