"""Summarize the fresh follow-up with normalized-graph diversity selection."""
import json
from pathlib import Path

EXP=Path(__file__).resolve().parents[1]


def main():
    p=EXP/"raw/independent-audit.json"
    a=json.loads(p.read_bytes())
    if not a["complete"]:
        finding="独立常规对照正在运行。"
    else:
        finding=("多样性排序通过各区组 10% 门槛。" if a["passes"]["diversity"] else
                 "多样性排序未达到各区组 10% 门槛。")
    lines=["# 周期图多样性排序追加验证","",finding,"",
      "对同一六条提议枚举所有三条组合。依次优先保留具有三维周期秩且商图连通的提议、"
      "原生解析通过的提议和不同的规范化周期图。之后比较规范化周期边多重集的两两 Jaccard 距离。"
      "此方案沿用同前缀分层和固定共享调度，只改变六选三选择规则。"
      "冻结 C2、B3 与 D4 及 GPU 资源一致。","",
      "四组各 8 个新组成，三份权重以及四套随机带，候选方案和原方案拥有相同的六条实际提议。","",
      "| 区组 | 基线 CIF 数 | 原方案 CIF 数 | 多样性排序 CIF 数 | 基线 s | 原方案 s | 多样性排序 s | 原方案增益 | 多样性排序增益 |",
      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    order=("fixed","s1n6g1","diversity")
    for k,b in a["blocks"].items():
        z=b["stats"]
        gain=b["throughput_gain_pct"]
        items=[str(z[n]["reasonable_unique"]) for n in order]
        items+=[f"{z[n]['total_s']:.2f}" for n in order]
        items+=[f"{gain[n]:+.2f}%" if gain[n] is not None else "不可计算" for n in order[1:]]
        lines.append("| "+" | ".join((k.upper(),*items))+" |")
    if a["complete"]:
        lines.append("")
        for n,name in (("s1n6g1","原方案"),("diversity","多样性排序")):
            d=a["effects"][n]
            count=sum(b["passes"][n] for b in a["blocks"].values())
            lines.append(f"- {name}合并吞吐变化 {d['pooled_pct']:+.2f}%，最低区组 {d['min_block_pct']:+.2f}%，"
                         f"达到 10% 的区组数为 {count}/{len(a['blocks'])}。")
        lines.extend(["",f"在同一批 GPU 提议上，多样性排序替换了 {a['diversity_route_changes']} 个 B3 槽的提议。"])
    lines.extend(["","[逐组冷启动审计](../raw/independent-audit.json) · [组成和随机带封存](../config/SEALED_SHA256SUMS)",""])
    (EXP/"reports/diversity-routing.md").write_text("\n".join(lines))


if __name__=="__main__":
    main()
