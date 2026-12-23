"""Replay only flagged pools and isolate the optimistic generator increment."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os

import numpy as np
import torch

from risk import ROOT, RISK_EDGE, panel_words
from targeting import select_changes
from upper import (Grammar,Masks,SYSTEMS,distributions,load_cpu,observation_records,
                   q01,q07,read,save,snapshot,token_support,upper)

DEPLOY_EDGE = 20
AUDIT_EDGE = 28


def scan(model_setup, panels, grammar, mask, *,
         selector=select_changes, deploy_edge=DEPLOY_EDGE, audit_edge=AUDIT_EDGE,
         verify_eos=False, selector_factory=None):
    model, hidden, _, _, _, _, draw, _ = model_setup
    eos = grammar.stoi["<"]
    archived = [panel_words(p) for p in panels]
    seqs = [[grammar.stoi[">"]]+[grammar.stoi[w] for w in s[:min(414,cut+3*audit_edge)]]
            for sequences,cut in archived for s in sequences]
    width = max(map(len,seqs))
    tensor = torch.tensor([seq+[eos]*(width-len(seq)) for seq in seqs])
    props = torch.tensor([[p.target["property"]] for p in panels for _ in p.rows],dtype=torch.float32)
    syms = torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(p.target["phase"]) for p in panels for _ in p.rows]),7).float()
    with torch.inference_mode():
        logits = model(tensor, prop=props,sym=syms)[0]
        hidden.clear()
        results=[]
        for j,(panel,(texts,cut)) in enumerate(zip(panels,archived,strict=True)):
            choose=selector_factory() if selector_factory is not None else selector
            reference,pairs,by_set,_ = observation_records(panel)
            base=max(by_set.values())
            rng=np.random.default_rng(panel.rows[0]["sampling_seed"]).random((6,416))
            for row, tape in zip(panel.rows,rng,strict=True):
                assert sha256(tape.astype("<f8").tobytes()).hexdigest()==row["tape_sha"]
            first=None
            theoretical=base
            wide=base
            opportunities=[]
            uncertain=[]
            measured=multi=0
            limit=min(max(map(len,texts))+int(verify_eos),cut+3*audit_edge,414)
            for step in range(cut+3*RISK_EDGE,limit):
                phase=(step-cut)%3
                edge=(step-cut)//3+1
                block=[]
                bad=[]
                for k,line in enumerate(texts):
                    is_eos=step==len(line) and verify_eos and panel.rows[k]["status"]=="EOS"
                    if step>=len(line) and not is_eos:
                        continue
                    prefix=line[:step]
                    legal=token_support(mask,prefix)
                    _,mass=distributions(logits[6*j+k,step],legal)
                    choice=int(draw(mass[None,:],torch.tensor([float(rng[k,step])],dtype=torch.float64))[0])
                    truth=eos if is_eos else grammar.stoi[line[step]]
                    measured+=1
                    support=[(grammar.itos[i],float(mass[i])) for i in legal if i!=eos and mass[i]>0.]
                    multi+=len(support)>1
                    if choice!=truth:
                        bad.append(k)
                    elif not is_eos:
                        block.append(dict(slot=k,before=tuple(prefix),phase=phase,original=line[step],support=support))
                if bad:
                    uncertain.append(dict(edge=edge,position=step,slots=bad))
                    continue
                changes=choose(cut,block)
                if not changes:
                    continue
                gain=upper(base,reference,pairs,{v["slot"] for v in changes})
                record=dict(edge=edge,position=step,phase=phase,changes=changes,ceiling=gain)
                opportunities.append(record)
                wide=max(wide,gain)
                if edge<=deploy_edge:
                    theoretical=max(theoretical,gain)
                    if first is None:
                        first=record
            main=first["ceiling"] if first else base
            results.append(dict(target=panel.target["structure_group"],panel=panel.name,oracle=base,
                                first=first,optimistic=main,any_step=theoretical,wide_any_step=wide,
                                measured=measured,multi=multi,uncertain=uncertain,sites=opportunities))
    return results


def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES")==""
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    g=Grammar(read(snapshot)["stoi"])
    mask=Masks(g)
    risk=read(ROOT/"raw/risk-audit.json")
    labels={(panel,row["target"]): row for panel,v in risk.items() for row in v["targets"]}
    groups=defaultdict(list)
    reports=defaultdict(list)
    for panel in list(q01())+list(q07("pilot"))+list(q07("holdout")):
        record=labels[panel.name,panel.target["structure_group"]]
        if record["signal"]:
            groups[panel.rows[0]["seed"]].append(panel)
        else:
            base=record["oracle"]
            reports[panel.name].append(dict(target=record["target"],panel=panel.name,oracle=base,
                   first=None,optimistic=base,any_step=base,wide_any_step=base,measured=0,multi=0,uncertain=[],sites=[]))
    checkpoints={}
    for seed,panels in sorted(groups.items()):
        setup=load_cpu(seed)
        checkpoints[seed]=setup[-1]
        for i in range(0,len(panels),3):
            for result in scan(setup,panels[i:i+3],g,mask):
                reports[result["panel"]].append(result)
        del setup
        print("CPU checkpoint",seed,"flagged pools",len(panels),flush=True)
    final={}
    for name, rows in reports.items():
        counters=Counter()
        for row in rows:
            it=labels[name,row["target"]]
            has_unknown_here=any(a["edge"]<=DEPLOY_EDGE for a in row["uncertain"])
            counters.update(dict(consumed=int(row["first"] is not None),expected_positives=int(it["signal"]),
                oracle=row["oracle"],optimistic=row["optimistic"],any_step=row["any_step"],
                wide_any_step=row["wide_any_step"],
                any_step_including_uncertain=3 if has_unknown_here else row["any_step"],
                wide_including_uncertain=3 if row["uncertain"] else row["wide_any_step"],
                true_improving_pool=int(row["optimistic"]>row["oracle"]),measured=row["measured"],
                multi=row["multi"],uncertain_positions=len(row["uncertain"])))
            row["risk"]=it
        final[name]=dict(summary=counters,targets=rows,
            primary_pct=100*(counters["optimistic"]/counters["oracle"]-1))
    save(ROOT/"raw/targeted-bound.json",dict(panels=final,checkpoints=checkpoints,deploy_edge=DEPLOY_EDGE,
                                          audit_edge=AUDIT_EDGE))
    print(json.dumps({k:dict(v["summary"],primary_pct=v["primary_pct"]) for k,v in final.items()},indent=2))


if __name__=="__main__":
    main()
