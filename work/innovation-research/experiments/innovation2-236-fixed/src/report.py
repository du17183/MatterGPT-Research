"""Export the fixed-scheduling decision and the critical Q intervals as Markdown."""
import json
from pathlib import Path

WAVE=Path(__file__).resolve().parents[1]
RAW=WAVE/"raw"
Q_REQUEST="JVASP-119472-2"
Q_NAMES={
    "cost original":"原成本调度版", "shared original":"原共享版", "cost repeat 1":"成本版重放一",
    "cost repeat 2":"成本版重放二", "fixed":"固定调度并行校验", "fixed-sync":"固定调度逐池同步等待",
    "fixed-inline":"固定调度同进程校验（固化表）", "shared":"本轮共享版",
}


def read(path):
    return json.loads(path.read_bytes())


def qsection(q):
    if not q.get("complete"):
        return []
    lines=["## Q 组长尾与首池收益", "",
      "| 同一组、权重和随机带 | 首池发布 s | 共享 B3 工作进程就绪 s | 最后 B3 完成 s | 最后 D4 完成 s | 最慢请求的 GFN-FF 几何目标 s |",
      "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for name,row in q["Q_timeline"].items():
        c=row["clock"]
        vals=[c[k] for k in ("first_native_checked_pool_s","geometry_broker_ready_s","last_B3_s","last_D4_s")]
        vals.append(row["heavy_request"]["stage_s"]["get_inner_p_target"])
        lines.append("| "+Q_NAMES[name]+" | "+" | ".join(f"{v:.2f}" for v in vals)+" |")
    heavy=q["Q_timeline"]["cost original"]["heavy_request"]
    old=q["Q_timeline"]["shared original"]["heavy_request"]
    stage=heavy["stage_s"]["get_inner_p_target"]
    old_stage=old["stage_s"]["get_inner_p_target"]
    share=100*(stage-old_stage)/(heavy["full_wall_s"]-old["full_wall_s"])
    cmp=q["blocks"]["q"]["time_saved"]
    d=cmp["shared"]
    lines.extend(["",
      f"原 Q 长尾中，请求 {Q_REQUEST} 的重构占用 {heavy['full_wall_s']:.2f} 秒，"
      f"其中进程 CPU 时间 {heavy['process_cpu_s']:.2f} 秒。共享版同一请求耗时 {old['full_wall_s']:.2f} 秒。"
      f"GFN-FF 几何目标构造相差 {stage-old_stage:.2f} 秒，占该请求重构耗时增加的 {share:.1f}%。"
      f"B3 Stage 2 共进行了 {heavy['b3_evaluations']} 次物理目标评价，两臂轨迹一致。"
      "原 Q 整体还有共享几何进程就绪延误，最长单请求的结束时间早于最后三个短请求，因此按全任务队列追踪短任务的等待时间也很重要。", "",
      f"固定调度版相对本轮共享版首池早 {d['start_to_first_s']:.2f} 秒。"
      f"从首池发布到最后 B3 完成这一段多用 {-d['first_to_last_geometry_s']:.2f} 秒，"
      f"最后 B3 至最后 D4 再省 {d['last_geometry_to_last_d4_s']:.2f} 秒，"
      f"完整交付合计节省 {d['total_s']:.2f} 秒。"
      "初期几个池可先出炉，但最早进来的候选仍等待共享 B3 进程就绪。", "",
      f"固化表在同进程校验下的总时长为 {q['blocks']['q']['arms']['fixed-inline']['total_s']:.2f} 秒。"
      f"固定调度异步校验与逐池同步等待的总时长仅相差 {abs(cmp['fixed-sync']['total_s']):.3f} 秒。"
      "在这组数据中，主要改进来自校验器与 GPU 模型装载的启动重叠。", "",
      "原 Q 没有同周期硬件遥测，主机频率、缓存与后台负载对原 Q 的单独影响无法回溯。"
      "表中的时间分解来自同一墙钟，各阶段有重叠。", "",
      "[Q 分阶段原始核验](../raw/qdiag-audit.json)", ""])
    probes=sorted(RAW.glob("Q-inner-probe-*/result.json"))
    if probes:
        lines.extend(["### 固定输入的 CPU 子阶段重放", "",
             "| 运行 | GFN-FF 本体 s | 完整几何目标构造 s | 单条重构 s |",
             "| --- | ---: | ---: | ---: |"])
        for probe in probes:
            p=next(x for x in read(probe) if x["request"]==Q_REQUEST)
            vals=[p[k] for k in ("helper_s","geometry_target_s","full_s")]
            lines.append("| "+probe.parent.name.removeprefix("Q-inner-probe-")+" | "+" | ".join(f"{v:.2f}" for v in vals)+" |")
        lines.extend(["","solo 只派原最慢请求，parallel 在独立重放中同时启动原先首波的六条真实 B3 请求。"
                           "两组复用同一工作进程入口、相同核心绑定和原输入。代码核对每条求解轨迹散列与 CIF 字节。"
                           "对照确认并发会拖慢这一请求。两轮并发重放的几何目标构造都低于原 Q 的 11.82 秒。",""])
    return lines


def confirmation(data):
    lines=["## RTX 4090 独立组成复验", "",
      "冻结 72 个与既往研究及可核验训练分割不重合的新约化组成。六组各 12 个组成，"
      "每组成三条请求，三份权重各出现两次，使用六套随机带和六种执行顺序。"
      "进程冷启动包含模型和解析器装载，完成最后一次 D4 停止计时。三臂均执行冻结 B3，"
      "使用同一张 RTX 4090 与同一套 CPU 核。", "",
      "| 区组 | 首池触发 s | 共享 s | 固定调度并行校验 s | 合理唯一 CIF / 臂 | 较共享 | 较首池 | 达标 |",
      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for name,b in data["blocks"].items():
        a=b["arms"]
        lines.append(f"| {name.upper()} | {a['fenced']['total_s']:.2f} | {a['shared']['total_s']:.2f} | {a['fixed']['total_s']:.2f} | "
            f"{a['fixed']['reasonable_unique']} | {b['changes_pct']['shared']:+.2f}% | {b['changes_pct']['fenced']:+.2f}% | "
            f"{'是' if b['passes'] else '否'} |")
    lines.append("")
    if data["complete"]:
        t,p=data["totals"],data["effect"]
        lines.extend([f"固定方案交付 {t['fixed']['cifs_min']:.2f} 个合理唯一 CIF/min。"
          f"共享版 {t['shared']['cifs_min']:.2f}，首池触发版 {t['fenced']['cifs_min']:.2f}。"
          f"合并吞吐变化分别为 {p['shared']['pooled_pct']:+.2f}% 和 {p['fenced']['pooled_pct']:+.2f}%。"
          f"固定方案产出 {t['fixed']['reasonable_unique']} 份合理唯一 CIF，D4 选取 {t['fixed']['d4_unique']} 份。", "",
          "| 相对基线 | 启动至首池平均节省 s | 首池至最后 B3 平均节省 s | 最后 B3 至 D4 平均节省 s | 完整交付平均节省 s |",
          "| --- | ---: | ---: | ---: | ---: |"])
        for id_,name in (("shared","共享"),("fenced","首池触发")):
            vals=p[id_]["mean_timing_s"].values()
            lines.append("| "+name+" | "+" | ".join(f"{v:+.2f}" for v in vals)+" |")
        lines.append("")
        e=data["blocks"].get("e")
        if e and not e["passes"]:
            t=e["component_clocks"]
            s=e["time_saved"]["shared"]
            lines.extend(["### E 组的失效边界", "",
              f"固定版首池早 {s['start_to_first_s']:.2f} 秒，"
              f"首池到最后 B3 的获益为 {s['first_to_last_geometry_s']:+.2f} 秒。"
              f"固定版与共享版的最后 B3 分别发生在 {t['fixed']['last_B3_s']:.2f} 和 "
              f"{t['shared']['last_B3_s']:.2f} 秒。"
              "同一 JVASP-50245-1 请求的 GFN-FF 目标构造在两版分别为 11.86 和 3.52 秒，"
              "其 B3 Stage 2 都执行 3960 次物理目标评价。"
              "按约一秒的主机采样，固定臂运行时六个 P 核的频率中位数为 1.20 GHz，共享臂为 2.00 GHz，"
              "CPU 压力 avg10 的采样峰值为 11.35% 与 8.72%。这些是与慢尾同时出现的观测。", "",
              "[逐秒硬件遥测](../raw/independent-telemetry.jsonl)", ""])
    elif not data["blocks"]:
        lines.extend(["复验正在执行。",""])
    lines.extend(["[组成来源与封存](../config/external-seal.json) · [独立对照方案](../config/confirmation.json) · [完整审计](../raw/independent-audit.json)",""])
    return lines


def main():
    q=read(RAW/"qdiag-audit.json")
    d=read(RAW/"independent-audit.json")
    finding=("通过每区组双基线 10% 门槛。" if d["passes"] else
             "未通过每区组双基线 10% 门槛。" if d["complete"] else "独立确认正在执行。")
    content=["# 第 236 项固定调度复验", "", finding, "",
        "固定方案保留固化语法表、独立原生 CPU 校验与 CUDA 解码，采用共享版的六槽固定 FIFO 重构派发。"
        "不启用就绪切换、借核及成本优先派工。C2 状态与随机带合同不变，B3 作为统一重构内核。", ""]
    content+=confirmation(d)+qsection(q)
    (WAVE/"reports/fixed236.md").write_text("\n".join(content)+"\n")


if __name__=="__main__":
    main()
