"""Measure original and alternate prompt likelihood on archived development inputs."""
from collections import defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from itertools import product
import json
import os
from pathlib import Path
from statistics import quantiles
import sys

import torch
from torch.nn import functional as F

from prompt_fit import FEATURES,compare,inventory,nll

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
source=spec_from_file_location('wave13_source',EXPS/'innovation2-cross-wave13/src/screen.py')
historical=module_from_spec(source)
source.loader.exec_module(historical)
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,SYSTEMS,load_cpu,read,snapshot

DEPTHS=('upper_third','upper_half','lower_half','lower_third','middle_third')


def measure(model,hidden,row,target,alt,grammar):
    prefix=row['slices'].split()
    cut=next(i for i,w in enumerate(prefix) if w.isdecimal())
    first=next(i for i,w in enumerate(prefix[:cut]) if w in grammar.elements)
    sites=[grammar.stoi[w] for w in prefix[first:cut]]
    orders=[tuple(range(len(sites))),*alt]
    variants=[[sites[j] for j in order] for order in orders]
    titles=[grammar.stoi['>'],*[grammar.stoi[w] for w in prefix[:first]]]
    full=[[*titles,*v] for v in variants]
    n=len(full)
    prop=torch.tensor([[target['property']]],dtype=torch.float32).repeat(n,1)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(target['phase'])]*n),7).float()
    output=model(torch.tensor(full),prop=prop,sym=sym)[0][:,len(titles)-1:-1]
    hidden.clear()
    tokens=sorted(set(sites))
    pos,domain=inventory(variants,tokens)
    rest,complete=nll(output,torch.tensor(pos),torch.tensor(tokens),torch.tensor(domain))
    return compare(rest.tolist(),complete.tolist())


def threshold(examples,key):
    q=quantiles([x['symmetry_fit'][key] for x in examples if x['changed']],n=6,method='inclusive')
    return q[1],q[2],q[3]


def included(row,key,policy,limit):
    if not row['changed']:
        return False
    value=row['symmetry_fit'][key]
    lo,mid,hi=limit
    return {'upper_third':value>hi,'upper_half':value>mid,'lower_half':value<mid,
            'lower_third':value<lo,'middle_third':lo<value<hi}[policy]


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    dev=EXPS/'innovation2-cross-wave12'
    roster={r['structure_group']:r for f in (dev/'config').glob('roster-dev-*.json') for r in read(f)}
    old=read(EXPS/'innovation2-cross-wave13/raw/screen.json')['records']
    annotated={r['target']:r for r in old}
    tasks=defaultdict(list)
    for group in 'abc':
        six=dev/'raw'/f'live-dev-{group}-six-generate'
        chosen=read(dev/'raw'/f'live-dev-{group}-anchored-generate'/'results.json')
        for i,x in enumerate(chosen['measurements']):
            row=read(six/'proposal-ledger'/f'{i:03d}.json')['proposals'][0]
            target=row['target_id']
            assert target==x['target']
            r=annotated[target]
            if r['changed']:
                orders=[tuple(y) for y in x['alternative_site_orders'].values()]
                tasks[row['seed']].append((r,row,orders))
            else:
                r['symmetry_fit']=None
    grammar=Grammar(read(snapshot)['stoi'])
    with torch.inference_mode():
        for seed,batch in tasks.items():
            model,hidden,*_=load_cpu(seed)
            for rec,row,alts in batch:
                rec['symmetry_fit']=measure(model,hidden,row,roster[rec['target']],alts,grammar)
            del model,hidden
    policies={}
    for signal,gate in product(FEATURES,DEPTHS):
        hits=[]
        for fold in 'abc':
            ref=[r for r in old if r['block']!=fold]
            limit=threshold(ref,signal)
            hits.extend(r for r in old if r['block']==fold and included(r,signal,gate,limit))
        limit=threshold(old,signal)
        fit=[r for r in old if included(r,signal,gate,limit)]
        policies[f'{signal}|{gate}']=dict(lodo=historical.known(old,hits),full=historical.known(old,fit),limit=limit)
    out=dict(proposals=old,policies=policies)
    assert len(policies)==50
    (ROOT/'raw/screen.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    for name,d in sorted(policies.items(),key=lambda x:(-min(x[1][k]['totals']['unique'] for k in ('lodo','full')),
        -min(x[1][k]['totals']['joint'] for k in ('lodo','full')),x[0]))[:10]:
        print(name,d['lodo']['totals'],d['full']['totals'])


if __name__=='__main__':
    main()
