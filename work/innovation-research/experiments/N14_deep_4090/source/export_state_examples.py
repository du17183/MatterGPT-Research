"""Verify deterministic prefix fingerprints and retain a replayable state per split."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import json
import pickle
import sys

import numpy as np
from deep_solver import DeepProblem,optimize
from slices.core import SLICES

lab=Path(sys.argv[1])
par=SLICES(relax_model="none")
work=lab/"datasets/counterfactual"
rows=[]
done=set()
examples=lab/"datasets/state_examples"
examples.mkdir(exist_ok=True)
digest=lambda x:sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()
for file in sorted(work.glob("c*.json")):
    r=json.loads(file.read_text())
    for state in r:
        reuse,full=[state["actions"][x] for x in ("reuse","full")]
        rows.append(dict(state_id=state["state_id"],composition=state["composition"],split=state["split"],
             input_sha=state["input_sha"],physical_state_fingerprint=state["state_fingerprint"],
             exact_restore_checks=state["replay_identical"],steps_per_branch=state["horizon"],branch_during_proposal=state["branch"],
             reuse_seconds=reuse["wall"],full_seconds=full["wall"],reuse_final_objective=reuse["objective"],
             full_final_objective=full["objective"],reuse_failed_quality=reuse["quality_risk"],
             full_failed_quality=full["quality_risk"],reuse_full_jac_calls=reuse["count"]["full_n"],
             full_full_jac_calls=full["count"]["full_n"],data_path=str(file.relative_to(lab)),
             exact_snapshot_path=""))
    if not r or r[0]["split"] in done:
        continue
    source=lab/"development/capture"/file.stem/"state_0.pickle"
    initial=pickle.loads(source.read_bytes())
    assert sha256(source.read_bytes()).hexdigest()==r[0]["input_sha"]
    obs=r[0]
    found=[]
    def check(d):
        f=sha256((digest(d.state.x)+digest(d.state.jac)+digest(d.xnew)+digest(d.candidate.value)+
                  repr((d.state.age,d.state.radius,d.rho,d.budget,d.state.streak))).encode()).hexdigest()
        if f==obs["state_fingerprint"] and not found:
            found.append(d)
    for trial in ("p4","p8","C"):
        model=DeepProblem(par.func,initial["args"])
        optimize(model,initial["x0"],initial["lo"],initial["hi"],trial,record=check)
        if found:
            break
    assert found,obs["state_id"]
    name=examples/f"{obs['split']}.pickle"
    name.write_bytes(pickle.dumps(dict(state=found[0],initial=initial,label=obs["state_id"],
                                      fingerprint=obs["state_fingerprint"]),protocol=5))
    rows[-len(r)]["exact_snapshot_path"]=str(name.relative_to(lab))
    done.add(obs["split"])
with (lab/"Counterfactual_State_Manifest.csv").open("w") as f:
    w=csv.DictWriter(f,list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(dict(Counter(x["split"] for x in rows)), sorted(done))
