"""Check the three original-support fork positions immediately preceding EOS."""
from collections import Counter, defaultdict
import json
import os

import numpy as np
import torch

from upper import (ROOT, Grammar, Masks, SYSTEMS, EQUAL_TOLERANCE, distributions, load_cpu,
                   normalized_key, observation_records, q01, q07, read, save, snapshot, token_support, upper)


def branch_probability(logit, words, pos, action, uniform, mask):
    grammar = mask.g
    legal = token_support(mask, words[:pos])
    assert action in legal
    raw, policy = distributions(logit, legal)
    actual = int((policy.double().cumsum(0) <= uniform * policy.double().sum()).sum())
    alternatives = [grammar.itos[i] for i in legal if i!=action and policy[i]>0.]
    uncertain = actual != action or abs(float(raw.max())-.90)<EQUAL_TOLERANCE
    return dict(position=pos, observed=grammar.itos[action], replay_matches=actual==action,
                uncertain=uncertain, alternatives=alternatives, optimistic=bool(alternatives) or uncertain)


def variants(panel):
    rows = []
    for arm, proposals, pool in panel.variants:
        path = pool/"pools.json"
        if not path.is_file():
            continue
        saved, = read(path)
        for j,(proposal, row) in enumerate(zip(proposals, saved["rows"], strict=True)):
            if row["valid"]:
                rows.append((arm,j,proposal))
    return rows


def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    archive = read(ROOT/"raw/upper-bound.json")
    base = {(panel,target["target"]): target for panel,val in archive["panels"].items() for target in val["targets"]}
    panels = list(q01())+list(q07("pilot"))+list(q07("holdout"))
    grammar = Grammar(read(snapshot)["stoi"])
    mask = Masks(grammar)
    jobs = defaultdict(list)
    entries = []
    for p in panels:
        old = base[p.name,p.target["structure_group"]]
        valid,pairs,_,_ = observation_records(p)
        entry = dict(panel=p, old=old, valid=valid, pairs=pairs, forks=[])
        entries.append(entry)
        for trigger in old["triggers"]:
            lane = trigger["lane"]
            row = p.rows[lane]
            jobs[row["seed"]].append((entry,lane,row))
    for seed, replay in jobs.items():
        replay.sort(key=lambda item: len(item[2]["slices"].split()))
        model, hidden, *_ = load_cpu(seed)
        for start in range(0,len(replay),8):
            batch = replay[start:start+8]
            complete = [row["slices"].split() for _,_,row in batch]
            sequences = [[grammar.stoi[">"]]+[grammar.stoi[w] for w in words] for words in complete]
            width = max(map(len,sequences))
            eos = grammar.stoi["<"]
            inp = torch.tensor([z+[eos]*(width-len(z)) for z in sequences])
            props = torch.tensor([[entry["panel"].target["property"]] for entry,_,_ in batch],dtype=torch.float32)
            phase = torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(entry["panel"].target["phase"])
                                                               for entry,_,_ in batch]),7).float()
            with torch.inference_mode():
                out = model(inp, prop=props, sym=phase)[0]
                hidden.clear()
                for i,(entry,lane,row) in enumerate(batch):
                    words = complete[i]
                    tape = np.random.default_rng(row["sampling_seed"]).random((6,416))[lane]
                    span = [branch_probability(out[i,pos],words,pos,grammar.stoi[words[pos]],float(tape[pos]),mask)
                            for pos in range(len(words)-1,len(words)-4,-1)]
                    latest = next((x for x in span if x["alternatives"]),None)
                    cites = []
                    if latest is not None:
                        p = entry["panel"]
                        prev = {normalized_key(x) for x in p.rows}
                        pos = latest["position"]
                        for arm,j,donor in variants(p):
                            donor_text = donor["slices"].split()
                            if (len(donor_text)>pos and donor_text[:pos]==words[:pos]
                                and donor_text[pos] in latest["alternatives"]):
                                cites.append(dict(arm=arm, lane=j, next=donor_text[pos],
                                    same_b3_seed=(j==lane and donor["reconstruction_seed"]==row["reconstruction_seed"]),
                                    new_graph=normalized_key(donor) not in prev,
                                    donor=donor))
                    entry["forks"].append(dict(lane=lane, positions=span,latest=latest,actual_archived=cites))
        del model
        print(f"CPU checkpoint {seed}: {3*len(replay)} last-edge decisions",flush=True)
    result = {}
    for name in ("Q01","Q07-pilot","Q07-holdout"):
        counts = Counter()
        targets = []
        for entry in entries:
            p=entry["panel"]
            if p.name!=name:
                continue
            fork=entry["forks"]
            lanes = [v["lane"] for v in fork if any(x["optimistic"] for x in v["positions"])]
            original=entry["old"]["original"]
            ceiling=upper(original,entry["valid"],entry["pairs"],lanes)
            known = [c for v in fork for c in v["actual_archived"] if c["same_b3_seed"] and c["new_graph"]]
            counts.update(dict(compositions=1,original=original,ceiling=ceiling,eligible_slots=len(lanes),
                               point_replay_mismatches=sum(not x["replay_matches"] for v in fork for x in v["positions"]),
                               real_same_seed_nonpool_witnesses=len(known),gaining_groups=ceiling>original))
            targets.append(dict(target=p.target["structure_group"],original=original,ceiling=ceiling,forks=fork))
        result[name]=dict(summary=counts,targets=targets)
    save(ROOT/"raw/last-edge-bound.json",result)
    print(json.dumps({k:v["summary"] for k,v in result.items()},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
