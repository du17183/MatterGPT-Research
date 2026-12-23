"""Fit the predeclared Train-only composition diagnostic once for both proposal pools."""
from collections import Counter,defaultdict
import json
import numpy as np
from data189 import dump,write_csv,sha
from prepare200 import D,read
from stats200 import P200,P201,lines,composition_key,f_comp,stats

p200=lines(D/"p200_factorial/proposals.jsonl")
p201=lines(D/"p201_response/proposals.jsonl")
all_rows=p200+p201
info=f_comp(all_rows)
fields=("target_id","policy","draw_index","comp_prediction_E","comp_prediction_B","present_in_train_reduced_formula")
a={tag:[{k:r[k] for k in fields} for r in qs] for tag,qs in (("p200_factorial",p200),("p201_response",p201))}
dump(D/"composition_predictions.json",dict(fit=info,values=a,source_sha={k:sha(D/k/"proposals.jsonl") for k in a}))
t=read(D/"targets.json")
y={r["id"]:(r["e"],r["b"]) for r in t["factorial"]}
group=defaultdict(list)
for r in p200:
    g=y[r["target_id"]]
    group[r["target_id"],r["policy"]].append(dict(
        E_error=abs(r["comp_prediction_E"]-g[0]) if r["comp_prediction_E"] is not None else None,
        B_error=abs(r["comp_prediction_B"]-g[1]) if r["comp_prediction_B"] is not None else None,
        seen_reduced=r["present_in_train_reduced_formula"],atoms=r["atom_count"]))
rows=[]
for k in ("E_error","B_error","seen_reduced","atoms"):
    bias=[]
    for g in sorted(y):
        v=[[v[k] for v in group[g,tg] if v[k] is not None] for tg in ("CD","CM")]
        bias.append(np.mean(v[0])-np.mean(v[1]))
    rows.append(dict(metric=k,source="CD minus CM, descriptive Train-only composition surrogate",**stats(bias)))
write_csv(P200/"P200_Composition_Only_Sensitivity.csv",rows)
print(info,rows,flush=True)
