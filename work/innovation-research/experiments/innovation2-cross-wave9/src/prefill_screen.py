"""Use frozen first-action probabilities to screen early triggers without training or complete extra generation."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave7/src'))
from diagnose import prior_pools
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar, Masks, Prefix, SYSTEMS, distributions, load_cpu, read, snapshot

W4=EXPS/'innovation2-cross-wave4'
FEATURES=('mode_mass','normalized_entropy','self_mass','other_element_mass','support_fraction',
          'typed_entropy','typed_mode_mass','sampled_endpoint_classes','removed_top_p_mass','top_gap')
RULES=('upper_quartile','upper_half','lower_quartile','lower_half','middle_half')


def entropy(p):
    q=p[p>0]
    return float(-(q*q.log()).sum())


def measure(model, hidden, draw, grammar, masks, row, source, species):
    text=row['slices'].split()
    cut=next(i for i,w in enumerate(text) if w.isdecimal())+1
    forced=text[:cut]
    bos=grammar.stoi['>']
    seq=[bos]+[grammar.stoi[w] for w in forced]
    state=Prefix(grammar)
    for word in forced:
        state.append(word)
    assert state.phase=='second'
    allowed=sorted(masks.allowed_ids(state,416-len(seq)))
    assert {grammar.itos[j] for j in allowed}=={str(i) for i in range(len(species))}
    prop=torch.tensor([[source['property']]],dtype=torch.float32)
    symmetry=F.one_hot(torch.tensor([SYSTEMS.index(source['phase'])]),7).float()
    raw_logits=model(torch.tensor([seq]),prop=prop,sym=symmetry)[0][0,-1]
    hidden.clear()
    raw,p=distributions(raw_logits,allowed)
    outgoing=torch.tensor([p[grammar.stoi[str(i)]] for i in range(len(species))])
    tpc={el:0. for el in species}
    for el,prob in zip(species,outgoing,strict=True):
        tpc[el]+=float(prob)
    draws=np.random.default_rng(row['sampling_seed']).random((6,416))[:,len(seq)-1]
    endpoints=draw(p[None,:].expand(6,-1),torch.tensor(draws,dtype=torch.float64)).tolist()
    sorted_mass=torch.sort(outgoing,descending=True).values
    return dict(mode_mass=float(sorted_mass[0]),normalized_entropy=entropy(outgoing)/np.log(len(species)),
                self_mass=float(outgoing[0]),other_element_mass=1-tpc[species[0]],
                support_fraction=float((outgoing>0).sum())/len(species),
                typed_entropy=entropy(torch.tensor(list(tpc.values()))),typed_mode_mass=max(tpc.values()),
                sampled_endpoint_classes=len(set(endpoints)),removed_top_p_mass=float(raw[p==0].sum()),
                top_gap=float(sorted_mass[0]-sorted_mass[1]))


def activation(feature,limit,rule):
    low,mid,high=limit
    if rule=='upper_quartile':
        return feature>high
    if rule=='upper_half':
        return feature>mid
    if rule=='lower_quartile':
        return feature<low
    if rule=='lower_half':
        return feature<mid
    assert rule=='middle_half'
    return low<feature<high


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    roster={j['structure_group']:j for f in (W4/'config').glob('roster-dev-*.json') for j in read(f)}
    examples=defaultdict(list)
    for target,pool,original,changed,y0,y1,species in prior_pools():
        examples[original[0]['seed']].append((target,pool,original[0],y0,y1,species))
    assert sum(map(len,examples.values()))==24
    grammar=Grammar(read(snapshot)['stoi'])
    masks=Masks(grammar)
    rows=[]
    provenance={}
    with torch.inference_mode():
        for seed,items in sorted(examples.items()):
            model,hidden,_,_,_,_,draw,provenance[seed]=load_cpu(seed)
            for target,pool,row,y0,y1,species in items:
                values=measure(model,hidden,draw,grammar,masks,row,roster[target],species)
                rows.append(dict(target=target,pool=pool,baseline=y0,orbit=y1,features=values))
            del model,hidden
    policies={}
    for feature in FEATURES:
        for rule in RULES:
            hits=[]
            for group in 'abc':
                ref=[r['features'][feature] for r in rows if not r['pool'].startswith(group)]
                limits=np.quantile(ref,[.25,.50,.75]).tolist()
                for row in rows:
                    if row['pool'].startswith(group) and activation(row['features'][feature],limits,rule):
                        hits.append(row)
            key=f'{feature}|{rule}'
            policies[key]=dict(triggered=len(hits),net_unique_delta=sum(r['orbit']-r['baseline'] for r in hits),
                               b_kept=all(r['target']!='JVASP-79050' for r in hits),targets=[r['target'] for r in hits])
    report=dict(rows=rows,policies=policies,checkpoint_hashes=provenance)
    (ROOT/'raw/prefill.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    best=max(policies.values(),key=lambda r:r['net_unique_delta'])
    print(len(policies),'frozen rules; maximum historical net delta',best['net_unique_delta'])


if __name__=='__main__':
    main()
