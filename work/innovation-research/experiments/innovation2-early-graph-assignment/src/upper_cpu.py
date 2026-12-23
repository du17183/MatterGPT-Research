"""Teacher-forced support scan and fixed-budget optimistic generation ceiling."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path

import numpy as np
import torch

from assignment import coordinate, make_lane
from upper import (Grammar, Masks, SYSTEMS, distributions, load_cpu, observation_records,
                   q01, q07, read, save, snapshot, token_support, upper, normalized_key)

ROOT = Path(__file__).resolve().parents[1]
EDGE_LIMIT = 4


def replay_batch(model, hidden, grammar, mask, batch, draw):
    raw = [[row["slices"].split() for row in panel.rows] for panel in batch]
    head = [[next(i for i,w in enumerate(sequence) if w.isdecimal()) for sequence in rows] for rows in raw]
    flat = [(j, k, seq[:head[j][k]+3*EDGE_LIMIT]) for j, rows in enumerate(raw) for k, seq in enumerate(rows)]
    eos = grammar.stoi["<"]
    tokens = [[grammar.stoi[">"]]+[grammar.stoi[w] for w in seq] for _,_,seq in flat]
    width = max(map(len,tokens))
    inp = torch.tensor([z+[eos]*(width-len(z)) for z in tokens])
    props = torch.tensor([[batch[j].target["property"]] for j,_,_ in flat],dtype=torch.float32)
    sym = torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(batch[j].target["phase"]) for j,_,_ in flat]),7).float()
    with torch.inference_mode():
        logits = model(inp,prop=props,sym=sym)[0]
        hidden.clear()
        answers = []
        for j, panel in enumerate(batch):
            # Exact archived IID tapes. Current step position indexes raw tokens without BOS.
            tape = np.random.default_rng(panel.rows[0]["sampling_seed"]).random((6,416))
            for k,row in enumerate(panel.rows):
                assert row["tape_sha"] == sha256(tape[k].astype("<f8").tobytes()).hexdigest()
            snapshots = []
            applied = None
            mismatch = 0
            for edge in range(EDGE_LIMIT):
                refs = []
                mapped = []
                for k,words in enumerate(raw[j]):
                    idx = head[j][k]+3*edge+2
                    if idx >= len(words):
                        continue
                    before = words[:idx]
                    legal = token_support(mask,before)
                    assert grammar.stoi[words[idx]] in legal
                    _, prob = distributions(logits[6*j+k,idx],legal)
                    inferred = int(draw(prob[None,:],torch.tensor([float(tape[k,idx])],dtype=torch.float64))[0])
                    exact = inferred == grammar.stoi[words[idx]]
                    support = [(grammar.itos[v],float(prob[v])) for v in legal if prob[v]>0.]
                    refs.append(dict(slot=k, pos=idx, original=words[idx], replay=grammar.itos[inferred],
                                     exact=exact, options=len(support), support=support))
                    if exact:
                        mapped.append(make_lane(before,head[j][k],words[idx],support))
                failed = sum(not v["exact"] for v in refs)
                mismatch += failed
                if failed:
                    snapshots.append(dict(edge=edge+1,rows=refs,mismatch=failed))
                    continue
                choices, group_stats = coordinate(mapped)
                changes = [dict(slot=v["slot"], position=v["pos"], original=v["original"], assigned=choice)
                           for v,choice in zip(refs,choices,strict=True) if choice!=v["original"]]
                snapshots.append(dict(edge=edge+1, rows=refs, **group_stats))
                if changes and applied is None:
                    applied = dict(edge=edge+1, actions=changes, **group_stats)
            answers.append((panel, snapshots, applied, mismatch))
    return answers


def audit(panel, snapshots, applied, mismatch):
    known,pairs,exact,_ = observation_records(panel)
    current = max(exact.values())
    changed = [x["slot"] for x in applied["actions"]] if applied else []
    # Conservative against falsely ruling out a real branch if CPU and historic draw disagree.
    admitted = range(6) if mismatch else changed
    cap = upper(current,known,pairs,admitted)
    witnesses = []
    retained_classes = {normalized_key(row) for row in panel.rows}
    if applied:
        for arm, proposals, artifact in panel.variants:
            path = artifact / "pools.json"
            if not path.is_file():
                continue
            valid = read(path)[0]["rows"]
            for action in applied["actions"]:
                lane = action["slot"]
                i = action["position"]
                prefix = panel.rows[lane]["slices"].split()[:i]
                for j,(row,endpoint) in enumerate(zip(proposals,valid,strict=True)):
                    seq = row["slices"].split()
                    if len(seq) <= i or seq[:i]!=prefix or seq[i]!=action["assigned"] or not endpoint["valid"]:
                        continue
                    key = normalized_key(row)
                    same_seed = j==lane and row["reconstruction_seed"]==panel.rows[lane]["reconstruction_seed"]
                    assert row["condition"] == panel.rows[lane]["condition"] and row["seed"] == panel.rows[lane]["seed"]
                    witnesses.append(dict(arm=arm, lane=lane, archival_lane=j, same_seed=same_seed,
                                          distinct_normalized_full_graph=key is not None and key not in retained_classes))
    return dict(target=panel.target["structure_group"], original_oracle=current, actual_a3=panel.selected["unique"],
                upper=cap, changes=changed, match=applied, replay_mismatch=mismatch,
                prefix_decisions=snapshots, witness=witnesses)


if __name__=="__main__":
    assert os.environ.get("CUDA_VISIBLE_DEVICES")==""
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)["stoi"])
    mask=Masks(grammar)
    all_panels=list(q01())+list(q07("pilot"))+list(q07("holdout"))
    by_seed = defaultdict(list)
    for panel in all_panels:
        by_seed[panel.rows[0]["seed"]].append(panel)
    results=defaultdict(list)
    models={}
    for seed,panels in sorted(by_seed.items()):
        model,hidden,_,_,_,_,draw,identity=load_cpu(seed)
        models[seed]=identity
        for i in range(0,len(panels),4):
            for panel,snapshots,applied,mismatch in replay_batch(model,hidden,grammar,mask,panels[i:i+4],draw):
                results[panel.name].append(audit(panel,snapshots,applied,mismatch))
        del model
        print("CPU checkpoint",seed,"pools",len(panels),flush=True)
    report={}
    for name, rows in results.items():
        totals=Counter()
        for row in rows:
            totals.update(dict(compositions=1,actual_a3=row["actual_a3"],original_oracle=row["original_oracle"],
                               generated_oracle_bound=row["upper"], matched_pools=int(row["match"] is not None),
                               changed_slots=len(row["changes"]),mismatch=row["replay_mismatch"],
                               generating_opportunity=row["upper"]>row["original_oracle"],
                               multi_action_positions=sum(x["options"]>1 for s in row["prefix_decisions"] for x in s["rows"]),
                               replayed_positions=sum(len(s["rows"]) for s in row["prefix_decisions"]),
                               archived_graph_witnesses=sum(w["distinct_normalized_full_graph"] for w in row["witness"]),
                               same_seed_graph_witnesses=sum(w["distinct_normalized_full_graph"] and w["same_seed"]
                                                            for w in row["witness"])))
        gain=100*(totals["generated_oracle_bound"]/totals["original_oracle"]-1)
        report[name]=dict(totals=totals,generation_only_pct=gain,targets=rows)
    save(ROOT/"raw/cpu-bound.json",dict(panels=report,checkpoints=models))
    print(json.dumps({k:dict(**v["totals"],generation_only_pct=v["generation_only_pct"])
                      for k,v in report.items()},ensure_ascii=False,indent=2))
