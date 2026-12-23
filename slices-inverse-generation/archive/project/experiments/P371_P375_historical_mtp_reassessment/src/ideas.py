"""Publish the 20 concrete proposals and protocol metadata from one input ledger."""
import csv
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[1]
PAPERS={"MTP":"https://proceedings.mlr.press/v235/gloeckle24a.html | https://arxiv.org/abs/2608.00434",
        "搜索":"https://arxiv.org/abs/2405.21047 | https://arxiv.org/abs/1610.02424",
        "Tokenizer":"https://aclanthology.org/P16-1162/ | https://proceedings.mlr.press/v80/you18a.html",
        "恢复":"https://doi.org/10.1184/R1/6604547 | https://doi.org/10.1038/s41467-023-42870-7",
        "数值":"https://docs.scipy.org/doc/scipy-1.16.0/reference/optimize.minimize-lbfgsb.html",
        "系统":"https://www.usenix.org/conference/osdi22/presentation/yu | https://arxiv.org/abs/2411.15100"}
def wr(name,a):
    with (R/name).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
def main():
    with (R/"manifests/ideas.tsv").open(newline="") as f:
        a=list(csv.DictReader(f,delimiter="\t"))
    assert len(a)==20 and len({r["id"] for r in a})==20
    with (R/"manifests/idea_boundaries.tsv").open(newline="") as f:
        boundaries={row["id"]:row for row in csv.DictReader(f,delimiter="\t")}
    top=("M01","S01","N01","T01","R01")
    for row in a:
        row.update(boundaries[row["id"]])
        row.update(papers=PAPERS[row["family"]],access_date="2026-12-09",
                   evidence_scope="基于历史证据的设计；未经验证的收益为假设",
                   feasibility="Top5 CPU gated" if row["id"] in top else "DESIGN_ONLY")
    wr("P374_20_Research_Ideas.csv",a)
    wr("P374_Related_Work_Comparison.csv",[{k:r[k] for k in ("id","papers","access_date","historical_problem","mechanism","baseline","risk","related_difference","first_stop")} for r in a])
    aa=sorted(a,key=lambda r:(r["id"] not in top, top.index(r["id"]) if r["id"] in top else a.index(r)))
    wr("P374_Feasibility_Ranking.csv",[dict(rank=i,**r) for i,r in enumerate(aa,1)])
    wr("P375_Next_20_Directions_Registry.csv",[dict(rank=i,**r) for i,r in enumerate(aa,1)])
    items=[]
    for r in aa:
        items.append(f"## {r['id']} {r['name']}\n\n"
                     f"【历史证据】{r['historical_problem']}。\n\n"
                     f"【待验机制】{r['mechanism']}。主终点为{r['statistical_endpoint']}。\n\n"
                     f"对照为{r['baseline']}。用{r['data_checkpoint']}。消融包括{r['ablation']}。\n\n"
                     f"预算与种子计划为{r['seed_cost']}。主要风险为{r['risk']}。\n\n"
                     f"与相关工作差异。{r['related_difference']}\n\n"
                     f"停止条件。{r['first_stop']}。"
                     +" ".join(f"[相关工作 {i}]({url})" for i,url in enumerate(r['papers'].split(" | "),1)))
    (R/"P374_20_Research_Ideas.md").write_text("# 二十条改进研究草案\n\n目标收益属于假设。公共来源访问于 2026-12-09。\n\n"+"\n\n".join(items)+"\n")
    print(Counter(r["family"] for r in a))
if __name__=="__main__":main()
