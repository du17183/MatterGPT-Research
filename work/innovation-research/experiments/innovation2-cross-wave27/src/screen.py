"""Run 50 exact-prefix probability interventions with the frozen CPU Transformer."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from itertools import product
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from tail_floor import CHECKPOINTS,EXPS,FLOORS,SIGNALS,WINDOW,adjusted,choose,summaries

ROOT=Path(__file__).resolve().parents[1]
ref=EXPS/'innovation2-cross-wave21/src'
sys.path.insert(0,str(ref))
s=spec_from_file_location('reference_util',ref/'screen.py')
arch=module_from_spec(s)
s.loader.exec_module(arch)
from upper import SYSTEMS,distributions


def quantity(arr,tape):
    p=arr.double().numpy()
    return int(np.searchsorted(p.cumsum(),tape*p.sum(),side='right'))


def frontiers(model,hidden,rec,rows,grammar):
    words=[r['slices'].split() for r in rows]
    cut=next(i for i,w in enumerate(words[0]) if w.isdecimal())
    n=sum(x in grammar.elements for x in words[0][:cut])
    images=sorted(grammar.stoi[x] for x in grammar.labels)
    endpoints=[grammar.stoi[str(i)] for i in range(n)]
    width=cut+1+CHECKPOINTS[-1]+WINDOW
    prefix=[]
    for w in words:
        ts=([grammar.stoi['>']]+[grammar.stoi[x] for x in w])[:width]
        prefix.append(ts+[grammar.stoi['<']]*(width-len(ts)))
    prop=torch.tensor([[rec['property']]]*6,dtype=torch.float32)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(rec['phase'])]*6),7).float()
    logits=model(torch.tensor(prefix),prop=prop,sym=sym)[0]
    hidden.clear()
    tapes=np.random.default_rng(rows[0]['sampling_seed']).random((6,416))
    by_lane={}
    for i,w in enumerate(words):
        eligible={}
        for f in range(CHECKPOINTS[0],CHECKPOINTS[-1]+WINDOW):
            if f%3==2 or len(w)<=cut+1+f:
                continue
            loc=cut+1+f
            ids=images if f%3==1 else endpoints
            raw,base=distributions(logits[i,loc],ids)
            u=tapes[i,loc]
            old=grammar.stoi[w[loc]]
            expected=quantity(base,u)
            if expected!=old:
                continue
            eligible[f]={level:(quantity(adjusted(base,raw,level),u)!=old) for level in FLOORS}
        by_lane[i]=eligible
    obs={f:{i:summaries(w[:cut+1+f]) for i,w in enumerate(words) if len(w)>cut+1+f} for f in CHECKPOINTS}
    return by_lane,obs


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    grammar=arch.Grammar(arch.read(arch.snapshot)['stoi'])
    tasks=defaultdict(list)
    for group,rec,rows,audit in arch.targets():
        tasks[rows[0]['seed']].append((group,rec,rows,audit))
    diagno=arch.read(EXPS/'innovation2-q07/raw/attribution.json')
    labels={x['target']:{(p['i'],p['j']):p['final_pair_match'] for p in x['pairs']} for x in diagno['targets']}
    stats=defaultdict(Counter)
    outputs=[]
    with torch.inference_mode():
        for checkpoint,cohort in tasks.items():
            model,hidden,*_=arch.load_cpu(checkpoint)
            for group,rec,rows,audit in cohort:
                table,obs=frontiers(model,hidden,rec,rows,grammar)
                r={}
                target=rec['structure_group']
                for signal,level in product(SIGNALS,FLOORS):
                    prev={}
                    activated={}
                    for f,keys in obs.items():
                        for lane,(anchor,_) in choose(keys,prev,signal).items():
                            if lane not in activated:
                                first=next((i for i in range(f,f+WINDOW) if table[lane].get(i,{}).get(level)),None)
                                activated[lane]=dict(start=f,change=first,anchor=anchor)
                        prev=keys
                    key=f'{signal}|{level:.2f}'
                    actual={i:x for i,x in activated.items() if x['change'] is not None}
                    stats[key].update(pools=int(bool(actual)),changes=len(actual),activated=len(activated),
                        known_duplicates=sum(labels[target][a['anchor'],i] is True for i,a in actual.items()),
                        known_distinct=sum(labels[target][a['anchor'],i] is False for i,a in actual.items()),
                        headroom=(3-audit['selected']['A3']['d4_unique'])*int(bool(actual)),
                        deficient=int(bool(actual) and audit['selected']['A6']['d4_unique']<3))
                    r[key]=activated
                outputs.append(dict(target=target,block=group,rules=r))
            del model,hidden
    assert len(outputs)==64 and len(stats)==50
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(policies=stats,targets=outputs),indent=2)+'\n')
    for k,v in sorted(stats.items(),key=lambda kv:(-kv[1]['headroom'],kv[1]['known_distinct'],-kv[1]['known_duplicates']))[:10]:
        print(k,dict(v))


if __name__=='__main__':
    main()
