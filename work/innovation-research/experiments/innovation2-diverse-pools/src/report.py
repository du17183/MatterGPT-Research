"""Write a reproducible research decision using the verified cold-start receipts."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"raw"
NAMES={"fixed":"固定共享快版","shared":"共享版","fenced":"首池触发版",
       "matched6":"六提议取前三","reserve6":"六选三路由","proposed":"同前缀分层＋六选三"}
STRONG=("fenced","shared","fixed")


def load(name):
    path=RAW/name
    return json.loads(path.read_bytes()) if path.is_file() else {}


def show_delta(x):
    return "不可算" if x is None else f"{x:+.2f}%"


def arms(rows):
    lines=[
        "| 方法 | GPU 提议 | 原生有效提议 | B3 入口槽 | 入口原生通过 | 入口严格图重复 | 合理 CIF | 三维合理唯一 CIF | D4 选出 | 壁钟 s | 唯一 CIF/min |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for variant,r in rows.items():
        p=r["proposal"]
        q=r["selected"]
        lines.append(f"| {NAMES[variant]} | {p['rows']} | {p['native_valid']} | {q['rows']} | "
                     f"{q['native_valid']} | {q.get('native_strict_duplicates',0)} | {r['reasonable_before_dedup']} | "
                     f"{r['reasonable_unique']} | {r['d4_unique']} | {r['total_s']:.2f} | {r['cifs_min']:.2f} |")
    return lines+[""]


def main():
    dev=load("development-audit.json")
    final=load("independent-audit.json")
    if final.get("complete"):
        dual="通过" if final["passes_user_dual"] else "未通过"
        strong="通过" if final["passes"] else "未通过"
        verdict=f"对共享版和首池触发版的逐组 10% 门槛{dual}。加入固定共享快版后，逐组 10% 门槛{strong}。"
    else:
        verdict="独立复验正在运行。"
    lines=["# MatterGPT 候选去重解码复验","",verdict,"",
       "## 解码方案","",
       "保留冻结 Transformer、C2 掩码和原生解析，固定每组成三个 B3 重构槽。"
       "六条 GPU 提议处于完全相同的词元前缀时，按当前同组大小等距偏移一个共享均匀随机数。"
       "分叉后各子组继续使用对应随机带。实数条件下，每条提议的当前位置随机数边际仍为均匀分布。"
       "进入 B3 的三个候选依次优先选择原生解析通过、商图连通、周期绕行秩为 3 的不同严格图。"
       "如果合格提议不足，仍会填满三个 B3 入口槽。 [联合离散抽样背景](https://proceedings.neurips.cc/paper/2021/hash/6e16656a6ee1de7232164767ccfa7920-Abstract.html) "
       "· [序列无放回抽样背景](https://proceedings.mlr.press/v97/kool19a.html) "
       "· [SLICES 周期商图](https://pmc.ncbi.nlm.nih.gov/articles/PMC10622439/)","",
       "严格图键固定站点编号与表头，只消除边顺序与反向表示。D4 的三维结构去重继续使用原冻结方法。"
       "前缀分层与三选路由作用于池，选中后的分布随排序变化。"
       "三份权重与种子配对。基线各提出三条，六选三各提出六条，所有实际生成、冷装载、"
       "校验、重构、属性评估与 D4 时间均计入。","",
       "三条历史强基线的底层候选、P96/B3 优化轨迹、预测与 D4 收据仍逐请求一致。"
       "新增方案检查每个提议的采样种子、原始编号、随机带和 C2 合法性，以及每个已选槽及对应输出。"
       "原 C2 与 B3 存档未改动。",""]
    if dev.get("complete"):
        lines+=["## 开发组与预算对照","", "八个开发组成，各臂 24 个 B3 入口槽。"
                "六提议取前三与六选三路由共享完全相同的生成结果。"
                "前缀分层臂比较相同的六条底层随机带。实际提议由新的联合抽样产生。",""]
        lines+=arms(dev["totals"])
    if final.get("blocks"):
        lines+=["## 六个独立区组及双基线对照","",
          "| 区组 | 本文唯一 CIF | 固定共享快版唯一 CIF | 本文 s | 首池触发 s | 共享 s | 固定共享快版 s | 较首池触发 | 较共享 | 较固定共享快版 | 双基线达标 | 三对照达标 |",
          "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |"]
        for name,b in final["blocks"].items():
            z=b["stats"]
            p=b["throughput_gain_pct"]
            times=" | ".join(f"{z[k]['total_s']:.2f}" for k in ("proposed",*STRONG))
            ratios=" | ".join(show_delta(p[k]) for k in STRONG)
            lines.append(f"| {name.upper()} | {z['proposed']['reasonable_unique']} | {z['fixed']['reasonable_unique']} | "
                         f"{times} | {ratios} | {'是' if b['dual_10'] else '否'} | {'是' if b['endorsement'] else '否'} |")
        lines.append("")
    if final.get("complete"):
        lines+=["## 独立结果合计","",
            "48 个此前未用的新组成，六套种子及三个冻结权重。固定 144 个 B3 入口槽/臂。"
            "有效产出以各候选池内合理 CIF 做 E3 三维结构去重后加总；D4 选出的结构另计。",""]
        lines+=arms(final["totals"])
        effects=final.get("effects",{})
        for arm in STRONG:
            if arm not in effects:
                continue
            d=effects[arm]
            ci=d["bootstrap_ci"]
            lines.append(f"- 相对{NAMES[arm]}合并吞吐 {d['pooled_pct']:+.2f}%，成对区组 bootstrap 区间 "
                         f"[{ci[0]:+.2f}%, {ci[1]:+.2f}%]。")
        lines.append("")
        verify=load("independent-c2-check.json")
        if verify.get("verified"):
            x=verify["verified"]
            lines.extend([f"冻结 C2 CPU 状态验证覆盖 {x['proposals']} 个实际提议与 "
                          f"{x['chosen_tokens']} 个自由生成词元。", ""])
    lines+=["## 证据", "",
      "- [开发组预算与输出审计](../raw/development-audit.json)",
      "- [独立区组及收据](../raw/independent-audit.json)",
      "- [原始组成封存](../config/external-seal.json)",
      "- [独立组随机带与执行顺序](../config/independent.json)",
      "- [原方法源实现与配置哈希](../config/SEALED_SHA256SUMS)",
      "- [复现命令与候选账本](reproduction.md)",
      "- [历史重复图筛查](../raw/archived-duplicate-screen.json)", ""]
    if (RAW/"independent-c2-check.json").exists():
        lines.append("- [正式提议的 C2 逐词验证](../raw/independent-c2-check.json)")
    if (ROOT/"reports/cold-throughput.png").exists():
        lines.append("- [独立区组吞吐图](cold-throughput.png)")
    (ROOT/"reports/diverse-decoding.md").write_text("\n".join(lines))


if __name__=="__main__":
    main()
