"""Independent NumPy replay from archived logits and per-branch C2 supports."""
import csv
import json
from pathlib import Path

import numpy as np

OUT=Path(__file__).resolve().parents[1]
P=OUT/"P376_stratified_probability_validation"

with (P/"P376_Prefix_Manifest.csv").open(newline="") as source:
    original=list(csv.DictReader(source))
with (P/"branch_receipts.jsonl").open() as stream:
    events=[json.loads(line) for line in stream]
arrays=np.load(P/"frozen_exact_distributions.npz",allow_pickle=False)
q, first, second, branch_p=(arrays[k] for k in ("q","first_logits","second_logits","second_probability"))
lookup={e["id"]:[] for e in original}
for i,e in enumerate(events):
    lookup[e["id"]].append(i)
worst_p=worst_q=0.
n_eos=0
for i,r in enumerate(original):
    event_ids=lookup[r["id"]]
    a=np.array(json.loads(r["allowed"]))
    p1=np.zeros(q.shape[1])
    z=first[i,a].astype(np.float64)
    w=np.exp(z-z.max())
    p1[a]=w/w.sum()
    assert {events[k]["branch"] for k in event_ids}==set(a)
    out=np.zeros_like(q[i])
    u=set()
    for k in event_ids:
        e=events[k]
        s=np.array(e["legal_second"])
        u.update(s)
        p=np.zeros_like(out)
        if not e["forward"]:
            assert len(s)==1 and s[0]==e["branch"] and e["phase_after"]=="ended"
            assert np.isnan(second[k]).all()
            p[s]=1.
            n_eos+=1
        else:
            z=second[k,s].astype(np.float64)
            w=np.exp(z-z.max())
            p[s]=w/w.sum()
        worst_p=max(worst_p,float(np.max(np.abs(p-branch_p[k]))))
        assert abs(p1[e["branch"]]-e["branch_first_mass"])<=1e-12
        out+=p1[e["branch"]]*p
    assert set(np.flatnonzero(out))==u
    worst_q=max(worst_q,float(np.max(np.abs(out-q[i]))))
    assert abs(out.sum()-1)<1e-10
assert worst_p<1e-12 and worst_q<1e-12
print(json.dumps(dict(prefixes=len(original),branches=len(events),absorbing_eos=n_eos,maximum_branch_error=worst_p,
                      maximum_marginal_error=worst_q,status="PASS")))
