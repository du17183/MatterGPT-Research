"""Descriptive decomposition of the observed prespecified header gate failure."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

P=Path(__file__).resolve().parents[1]/"P376_stratified_probability_validation"
grouped=defaultdict(list)
with (P/"branch_receipts.jsonl").open() as f:
    for line in f:
        r=json.loads(line)
        grouped[r["id"]].append(r)
with (P/"P376_Gold_Token_Mass.csv").open(newline="") as f:
    gold=list(csv.DictReader(f))
rows=[]
for r in gold:
    if r["phase"]!="header" or not r["gold_second"] or float(r["gold_path"])<=0:
        continue
    variants=grouped[r["id"]]
    qid=int(r["gold_second"])
    missed=sum(x["branch_first_mass"] for x in variants if qid not in x["legal_second"])
    delta=float(r["delta"])
    boundary=-float(r["gold_path"])*missed
    assert abs(sum(x["gold_second_contribution"] for x in variants)-float(r["marginal"]))<1e-12
    rows.append(dict(id=r["id"],group=r["group"],gold_path=float(r["gold_path"]),q2_gold=float(r["marginal"]),delta=delta,
        unavailable_branch_mass=missed,support_exclusion_contribution=boundary,inside_support_shift=delta-boundary))
with (P/"header_gold_decomposition.csv").open("w",newline="") as f:
    wr=csv.DictWriter(f,rows[0].keys())
    wr.writeheader()
    wr.writerows(rows)
summary={k:float(np.mean([r[k] for r in rows])) for k in ("gold_path","q2_gold","delta","unavailable_branch_mass","support_exclusion_contribution","inside_support_shift")}
values=np.array([r["delta"] for r in rows])
idx=np.random.default_rng(3760380).integers(0,len(rows),(20000,len(rows)))
summary.update(n=len(rows),descriptive_bootstrap_ci=np.quantile(np.mean(values[idx],axis=1),[.025,.975]).tolist(),
     iterations=20000,seed=3760380,separate_from_frozen_gate=True)
(P/"header_gold_decomposition.json").write_text(json.dumps(summary,indent=2)+"\n")
print(summary)
