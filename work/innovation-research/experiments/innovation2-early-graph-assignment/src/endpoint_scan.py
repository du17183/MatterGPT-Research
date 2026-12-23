"""Apply the same maximal matching to pending-endpoint and completed-graph classes."""
from collections import Counter, defaultdict
import json
import os

import numpy as np
import torch

from assignment import class_key, coordinate, make_lane
from upper_cpu import (ROOT, EDGE_LIMIT, Grammar, Masks, SYSTEMS, distributions, load_cpu,
                       normalized_key, observation_records, q01, q07, read, save, snapshot, token_support, upper)


def endpoint_lane(before, cutoff, previous, support, phase):
    base = class_key(before[:len(before)-phase],cutoff)
    options = {}
    current = None
    for word, probability in support:
        pair = (int(word),) if phase == 0 else tuple(sorted((int(before[-1]),int(word))))
        key = (base,pair)
        qualities = (word==previous,probability,word)
        if key not in options or qualities > (options[key][0]==previous,options[key][1],options[key][0]):
            options[key]=(word,probability)
        if word==previous:
            current=key
    assert current is not None
    return dict(group=base,chosen=current,token=previous,options=options)


def checkpoint_scan(seed, panels, grammar, mask):
    model, hidden, _, _, _, _, draw, identity = load_cpu(seed)
    records = []
    for batch_pos in range(0,len(panels),4):
        batch=panels[batch_pos:batch_pos+4]
        raw=[[row["slices"].split() for row in p.rows] for p in batch]
        cutoffs=[next(i for i,w in enumerate(rows[0]) if w.isdecimal()) for rows in raw]
        tokens=[[grammar.stoi[">"]]+[grammar.stoi[w] for w in words[:cut+3*EDGE_LIMIT]]
                for rows,cut in zip(raw,cutoffs,strict=True) for words in rows]
        width=max(map(len,tokens))
        eos=grammar.stoi["<"]
        inp=torch.tensor([row+[eos]*(width-len(row)) for row in tokens])
        prop=torch.tensor([[p.target["property"]] for p in batch for _ in p.rows],dtype=torch.float32)
        sym=torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(p.target["phase"]) for p in batch for _ in p.rows]),7).float()
        with torch.inference_mode():
            logits=model(inp,prop=prop,sym=sym)[0]
            hidden.clear()
            for j,panel in enumerate(batch):
                cutoff=cutoffs[j]
                tape=np.random.default_rng(panel.rows[0]["sampling_seed"]).random((6,416))
                first_match=None
                mismatch=0
                scans=[]
                for offset in range(1,3*EDGE_LIMIT):
                    pos = cutoff+offset
                    phase = offset % 3
                    candidates, lanes = [], []
                    failed = 0
                    for i,words in enumerate(raw[j]):
                        if pos >= len(words):
                            continue
                        previous = words[pos]
                        before = words[:pos]
                        legal = token_support(mask,before)
                        _, policy = distributions(logits[6*j+i,pos],legal)
                        seen = int(draw(policy[None,:],torch.tensor([float(tape[i,pos])],dtype=torch.float64))[0])
                        exact=seen==grammar.stoi[previous]
                        support=[(grammar.itos[k],float(policy[k])) for k in legal if k!=eos and policy[k]>0.]
                        candidates.append(dict(slot=i,position=pos,original=previous,exact=exact,options=len(support),
                                                support=support))
                        if not exact:
                            failed+=1
                            continue
                        lanes.append(make_lane(before,cutoff,previous,support) if phase==2
                                     else endpoint_lane(before,cutoff,previous,support,phase))
                    mismatch += failed
                    if failed:
                        scans.append(dict(edge=offset//3+1,phase=phase,rows=candidates,mismatch=failed))
                        continue
                    output, stats = coordinate(lanes)
                    differences = [dict(slot=r["slot"],position=pos,original=r["original"],assigned=word)
                                   for r,word in zip(candidates,output,strict=True) if r["original"]!=word]
                    scans.append(dict(edge=offset//3+1,phase=phase,rows=candidates,**stats))
                    if differences and first_match is None:
                        first_match = dict(edge=offset//3+1,phase=phase,actions=differences,**stats)
                actual, pairs, archived, _ = observation_records(panel)
                original = max(archived.values())
                affected=[x["slot"] for x in first_match["actions"]] if first_match else []
                best=upper(original,actual,pairs,range(6) if mismatch else affected)
                classes={normalized_key(r) for r in panel.rows}
                witnesses=[]
                if first_match:
                    for arm, others, source in panel.variants:
                        path=source/"pools.json"
                        if not path.is_file():
                            continue
                        saved=read(path)[0]["rows"]
                        for choice in first_match["actions"]:
                            lane,pos=choice["slot"],choice["position"]
                            for k,(row,v) in enumerate(zip(others,saved,strict=True)):
                                donor=row["slices"].split()
                                target=normalized_key(row)
                                if (len(donor)>pos and donor[:pos]==raw[j][lane][:pos]
                                    and donor[pos]==choice["assigned"] and v["valid"]
                                    and target is not None and target not in classes):
                                    assert row["seed"]==panel.rows[lane]["seed"] and row["condition"]==panel.rows[lane]["condition"]
                                    witnesses.append(dict(arm=arm, lane=lane, donor_slot=k,
                                        same_seed=k==lane and row["reconstruction_seed"]==panel.rows[lane]["reconstruction_seed"]))
                records.append(dict(panel=panel.name,target=panel.target["structure_group"],
                    oracle=original,ceiling=best,choices=first_match,changed=affected,
                    replay_mismatches=mismatch,scans=scans,witnesses=witnesses))
    return identity,records


def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES")==""
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)["stoi"])
    mask=Masks(grammar)
    panels=defaultdict(list)
    for p in list(q01())+list(q07("pilot"))+list(q07("holdout")):
        panels[p.rows[0]["seed"]].append(p)
    shares=defaultdict(list)
    weights={}
    for seed,batch in sorted(panels.items()):
        identity,rows=checkpoint_scan(seed,batch,grammar,mask)
        weights[seed]=identity
        for row in rows:
            shares[row["panel"]].append(row)
        print("CPU checkpoint",seed,"pools",len(rows),flush=True)
    totals={}
    for key, rows in shares.items():
        values=Counter()
        phases=Counter()
        for row in rows:
            values.update(dict(compositions=1,original_oracle=row["oracle"],upper=row["ceiling"],
                               matched_pools=int(row["choices"] is not None),changed_slots=len(row["changed"]),
                               mismatch=row["replay_mismatches"],gaining_pools=row["ceiling"]>row["oracle"],
                               multi_positions=sum(v["options"]>1 for scan in row["scans"] for v in scan["rows"]),
                               points=sum(len(scan["rows"]) for scan in row["scans"]),
                               same_seed_actual_graph_witnesses=sum(w["same_seed"] for w in row["witnesses"])))
            if row["choices"]:
                phases[row["choices"]["phase"]]+=1
        values["generation_only_pct"]=100*(values["upper"]/values["original_oracle"]-1)
        totals[key]=dict(summary=values,phases=phases,targets=rows)
    save(ROOT/"raw/endpoint-bound.json",dict(panels=totals,weights=weights))
    print(json.dumps({k:v["summary"] for k,v in totals.items()},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
