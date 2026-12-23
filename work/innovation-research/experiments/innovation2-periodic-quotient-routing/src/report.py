"""Describe the independent follow-up based on canonical periodic voltages."""
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PRIMARY=ROOT.parent/"innovation2-diverse-pools"
spec=importlib.util.spec_from_file_location("chapter_tables",PRIMARY/"src/report.py")
common=importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)


def read(path):
    return json.loads(path.read_bytes())


def main():
    stat=read(ROOT/"raw/independent-audit.json")
    hist=read(PRIMARY/"raw/archived-duplicate-screen.json")
    key=hist["signatures"]
    if stat["complete"]:
        dual="通过" if stat["passes_user_dual"] else "未通过"
        strong="通过" if stat["passes"] else "未通过"
        verdict=f"两条指定基线的逐组 10% 门槛{dual}。含固定共享快版的逐组 10% 门槛{strong}。"
    else:
        verdict="独立复验正在运行。"
    lines=["# 周期商图规范化的候选路由", "", verdict, "",
       "固定候选中的站点编号和表头。利用生成树把胞内站点的平移代表归一，再在 48 种坐标轴置换及符号翻转中取最小边表。"
       "排序时优先保留规范化周期图不同且商图连通、周期绕行秩为 3 的提议。"
       "同前缀 GPU 分层、六条提议、三个 B3 槽及 D4 三维结构判定沿用主方案。"
       "规范化仅用于选择顺序，C2 约束下生成的文本原样进入冻结 B3。",
       "", "[周期电压图背景](https://journals.iucr.org/a/issues/2025/06/00/zi5007/)","",
       f"在此前归档的 180 对候选中，E3 判为重复的有 57 对。原索引边键命中 {key['strict']['11']} 对，"
       f"规范化后命中 {key['axis_gauge']['11']} 对。对 123 对 E3 判为不同的候选，历史筛查中观察到 0 对被此键合并。"
       "独立实验使用此前未纳入的 32 个组成与四组随机带，沿用固定 GPU 与 B3 资源。","",
       "| 区组 | 本文唯一 CIF | 固定共享快版唯一 CIF | 本文 s | 首池触发 s | 共享 s | 固定共享快版 s | 较首池 | 较共享 | 较固定共享快版 |",
       "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name,b in stat["blocks"].items():
        z=b["stats"]
        delta=b["throughput_gain_pct"]
        times=" | ".join(f"{z[k]['total_s']:.2f}" for k in ("proposed",*common.STRONG))
        ratios=" | ".join(common.show_delta(delta[k]) for k in common.STRONG)
        lines.append(f"| {name.upper()} | {z['proposed']['reasonable_unique']} | {z['fixed']['reasonable_unique']} |"
                     f" {times} | {ratios} |")
    lines.append("")
    if stat["complete"]:
        lines+=common.arms(stat["totals"])
        for key in common.STRONG:
            if key in stat.get("effects",{}):
                x=stat["effects"][key]
                lines.append(f"- 相对{common.NAMES[key]}的合并吞吐变化 {x['pooled_pct']:+.2f}%。")
        lines.append("")
    lines+=["[历史重复对审计](../../innovation2-diverse-pools/raw/archived-duplicate-screen.json) · "
            "[正式独立复验](../raw/independent-audit.json) · [新组成封存](../config/external-seal.json)",""]
    (ROOT/"reports/periodic-quotient-routing.md").write_text("\n".join(lines))


if __name__=="__main__":
    main()
