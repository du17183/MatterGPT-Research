"""Pair original and permuted prefill on the CPU, without sampling any alternative tokens."""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from prefill_coverage import POLICIES,active,features

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave7/src'))
from diagnose import prior_pools
from prefix_policy import choose_permutations
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar, Masks, Prefix, SYSTEMS, distributions, load_cpu, read, snapshot


def prefill(model,hidden,state,roster,species,grammar,masks):
    block=state['slices'].split()
    cut=next(i for i,w in enumerate(block) if w.isdecimal())
    forced=block[:cut+1]
    n=len(species)
    orders=[tuple(range(n)),*choose_permutations(species)]
    words=[forced[:-n-1]+[species[i] for i in order]+forced[-1:] for order in orders]
    inputs=torch.tensor([[grammar.stoi['>'],*[grammar.stoi[w] for w in row]] for row in words])
    probe=Prefix(grammar)
    for w in forced:
        probe.append(w)
    legal=sorted(masks.allowed_ids(probe,416-inputs.shape[1]))
    atom_ids=[grammar.stoi[str(i)] for i in range(n)]
    assert set(legal)==set(atom_ids)
    prop=torch.tensor([[roster['property']]],dtype=torch.float32).repeat(len(orders),1)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(roster['phase'])]*len(orders)),7).float()
    logits=model(inputs,prop=prop,sym=sym)[0][:,-1]
    hidden.clear()
    p=[distributions(z,legal)[1][atom_ids].tolist() for z in logits]
    assert all(abs(sum(row)-1)<1e-6 for row in p)
    return features(p,orders,species),p


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    archive=EXPS/'innovation2-cross-wave4'
    cohort={r['structure_group']:r for f in (archive/'config').glob('roster-dev-*.json') for r in read(f)}
    blocks=defaultdict(list)
    for target,pool,original,_,y0,y1,species in prior_pools():
        blocks[original[0]['seed']].append((target,pool,original[0],y0,y1,species))
    grammar=Grammar(read(snapshot)['stoi'])
    masks=Masks(grammar)
    rows=[]
    with torch.inference_mode():
        for seed,items in sorted(blocks.items()):
            model,hidden,*_=load_cpu(seed)
            for target,pool,row,y0,y1,species in items:
                x,p=prefill(model,hidden,row,cohort[target],species,grammar,masks)
                rows.append(dict(target=target,pool=pool,baseline=y0,orbit=y1,
                                 features=x,probabilities=p))
            del model,hidden
    assert len(rows)==24
    policies={}
    for feature,rule in POLICIES:
        hits=[]
        for fold in 'abc':
            reference=[r['features'][feature] for r in rows if not r['pool'].startswith(fold)]
            q=np.quantile(reference,[.25,.50,.75])
            hits.extend(r for r in rows if r['pool'].startswith(fold) and active(r['features'][feature],q,rule))
        limits=np.quantile([r['features'][feature] for r in rows],[.25,.50,.75]).tolist()
        deployed=[r for r in rows if active(r['features'][feature],limits,rule)]
        def summarize(selected):
            return dict(net_unique_delta=sum(r['orbit']-r['baseline'] for r in selected),
                        triggered=len(selected),preserved_b='JVASP-79050' not in {r['target'] for r in selected},
                        targets=[r['target'] for r in selected])
        policies[feature+'|'+rule]=dict(block_held_out=summarize(hits),full_dev=summarize(deployed),limits=limits)
    assert len(policies)==50
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(rows=rows,policies=policies),indent=2,allow_nan=False)+'\n')
    best=sorted(policies.items(),key=lambda kv:(-min(kv[1][m]['net_unique_delta'] for m in
                ('block_held_out','full_dev')),kv[1]['full_dev']['triggered']))
    for key,r in best[:6]:
        print(key,r['block_held_out'],r['full_dev'])
    print('evaluated',len(policies))


if __name__=='__main__':
    main()
