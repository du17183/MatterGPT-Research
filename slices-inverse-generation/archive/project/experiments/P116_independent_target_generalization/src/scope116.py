"""Expand frozen target provenance by actual dataset membership without shifting the roster."""
from collections import Counter,defaultdict
import csv
from pathlib import Path

from io111 import emit,read,sha
from prep116 import from_counts,from_formula,SYMBOL

H=Path(__file__).resolve().parents[1]
P=H.parent.parent
M=H/"manifests"
by=defaultdict(set)
base=[]
for split in ("train","val","test"):
    paths=[("MP20_"+split,P/f"repositories/SLICES/data/mp20/{split}.csv"),("V4_"+split,P/f"data/splits/{split}.csv")]
    for name,fp in paths:
        with fp.open() as f:
            for r in csv.DictReader(f):
                c=from_formula(r["pretty_formula"]) if name.startswith("MP20") else from_counts(Counter(
                    e for e in r["SLICES"].split() if SYMBOL.fullmatch(e)))
                by[c].add(name)
        base.append((name,fp))
a=P/"experiments/P81_supervised_data_scaling/manifests/D20000_rows.json"
base.append(("exact_D20000",a))
for row in read(a):
    c=row["composition"]
    by[from_counts(c) if isinstance(c,dict) else from_formula(c)].add("exact_D20000")
history=list(csv.DictReader((M/"historical_target_conditions.csv").open()))
direct=defaultdict(set)
for r in history:
    if r["composition"]:
        direct[r["composition"]].add(r["P"].split("_",1)[0])
panels=[]
for f in ("pilot","test"):
    for r in read(M/f"{f}_targets.json"):
        c=r["composition"]
        memberships=by[c]
        if r["category"]=="B":assert not memberships and not direct[c]
        panels.append(dict(target_id=r["target_id"],category=r["category"],panel=f,composition=c,
              **{name:name in memberships for name,_ in base},prior_P111_to_P115_composition=sorted(direct[c]),
              conservative_historical_member=r["historical_evaluation_composition_member"]))
emit(M/"target_source_membership.csv",panels)
emit(M/"membership_sources.csv",[dict(label=name,path=str(p),sha256=sha(p)) for name,p in base])
totals={f:dict(Counter((r["category"],r["exact_D20000"]) for r in panels if r["panel"]==f)) for f in ("pilot","test")}
with (H/"reports/P116_Historical_Target_Audit.md").open("a") as f:
    f.write(f"""\n## 分数据集的组成归属补充\n\n目标 manifest 中历史评价组成标志采用最保守的历史暴露并集，包含原监督集、MP-20 三份排除集与已读历史 ledger，并非每个 A 都出现在实际评估或 D20000。实际 D20000 归属与 A/B 交叉计数 {totals}。MP-20 train/val/test、v4 train/val/test、真实 P81 D20000 及已记录 P111–P115 对照覆盖分别列出，每个来源都有 SHA。阈值曾影响的精确目标只在可核查的校准/验证记录上登记，单个历史目标对 checkpoint 选择的决定性作用始终限制在实际记录。\n\n[逐目标来源归属](../manifests/target_source_membership.csv) · [来源 SHA](../manifests/membership_sources.csv)。\n""")
print(totals,flush=True)
