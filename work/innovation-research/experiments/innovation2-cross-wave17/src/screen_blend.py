"""Run the frozen model for 50 first-action alignments before any B3 request."""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

from aligned_blend import POLICIES,physical_mix,top_action_distribution

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave12/src'))
from anchor import layouts
sys.path.insert(0,str(EXPS/'innovation2-cross-wave10/src'))
from prefill_coverage import features
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,SYSTEMS,load_cpu,read,snapshot


def prefill(model,hidden,entry,roster,grammar):
    tokens=entry['slices'].split()
    cut=next(j for j,t in enumerate(tokens) if t.isdecimal())
    species=tuple(w for w in tokens[:cut] if w in grammar.elements)
    n=len(species)
    orders=[tuple(range(n)),*layouts('tail_hamming',species)]
    head=[grammar.stoi['>'],*[grammar.stoi[w] for w in tokens[:cut-n]]]
    inputs=torch.tensor([head+[grammar.stoi[species[k]] for k in o]+[grammar.stoi['0']] for o in orders])
    prop=torch.tensor([[roster['property']]],dtype=torch.float32).repeat(len(orders),1)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(roster['phase'])]*len(orders)),7).float()
    z=model(inputs,prop=prop,sym=sym)[0][:,-1]
    hidden.clear()
    ids=torch.tensor([grammar.stoi[str(i)] for i in range(n)])
    local=(z[:,ids]/.9).softmax(-1)
    return species,orders,local


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)['stoi'])
    previous=EXPS/'innovation2-cross-wave14'
    tasks=defaultdict(list)
    for g in 'abc':
        roster=read(previous/'config'/f'roster-dev-{g}.json')
        origin=previous/'raw'/f'live-dev-{g}-six-generate'/'proposal-ledger'
        for i,x in enumerate(roster):
            row=read(origin/f'{i:03d}.json')['proposals'][0]
            assert x['structure_group']==row['target_id']
            tasks[row['seed']].append((g,x,row))
    aggregate=defaultdict(list)
    traces=[]
    with torch.inference_mode():
        for seed,items in tasks.items():
            model,hidden,*_=load_cpu(seed)
            for group,roster,row in items:
                species,orders,local=prefill(model,hidden,row,roster,grammar)
                order_t=torch.tensor(orders,dtype=torch.long)
                before=top_action_distribution(local)
                base=features(before.tolist(),orders,species)
                outcomes={}
                for k,a in POLICIES:
                    after=top_action_distribution(physical_mix(local,order_t,k,a))
                    diff=features(after.tolist(),orders,species)
                    tv=float((after[1:]-before[1:]).abs().sum()/max(1,2*(len(orders)-1)))
                    assert tv<=1.0000001
                    ticket=dict(typed_gain=diff['typed_coverage']-base['typed_coverage'],
                                pair_gain=diff['typed_pair_gain']-base['typed_pair_gain'],
                                station_gain=diff['physical_coverage']-base['physical_coverage'],
                                tv=tv,changed=bool(len(orders)>1),endpoint='UNKNOWN' if tv>1e-6 else 'unchanged')
                    key=f'{k}|{a:.2f}'
                    outcomes[key]=ticket
                    aggregate[key].append(ticket)
                traces.append(dict(target=row['target_id'],group=group,source=before.tolist(),orders=orders,policies=outcomes))
            del model,hidden
    results={}
    for k,records in aggregate.items():
        results[k]={x:sum(o[x] for o in records)/len(records) for x in ('typed_gain','pair_gain','station_gain','tv')}
        results[k]['positive_groups']=sum(sum(r['policies'][k]['typed_gain'] for r in traces if r['group']==g)>1e-6 for g in 'abc')
        results[k]['different_actions']=sum(r['tv']>1e-6 for r in records)
    assert len(results)==50 and len(traces)==24
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(policies=results,cases=traces),indent=2,allow_nan=False)+'\n')
    for k,r in sorted(results.items(),key=lambda z:(-z[1]['positive_groups'],-z[1]['typed_gain']))[:8]:
        print(k,r)


if __name__=='__main__':
    main()
