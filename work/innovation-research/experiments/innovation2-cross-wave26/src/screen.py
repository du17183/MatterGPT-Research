"""Audit exact repeats of a candidate's own oriented periodic edges."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from repeat_policy import MODES,POLICIES

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
q=EXPS/'innovation2-cross-wave21/src'
sys.path.insert(0,str(q))
from middle import edge,image
source=spec_from_file_location('middle_reference',q/'screen.py')
reference=module_from_spec(source)
source.loader.exec_module(reference)
from upper import SYSTEMS,distributions


def opportunity(model,hidden,rec,rows,grammar,ids,labels):
    words=[x['slices'].split() for x in rows]
    cut=next(i for i,w in enumerate(words[0]) if w.isdecimal())
    bos,eos=grammar.stoi['>'],grammar.stoi['<']
    test=[]
    horizon=cut+1+124
    for seq in words:
        ts=([bos]+[grammar.stoi[w] for w in seq])[:horizon]
        test.append(ts+[eos]*(horizon-len(ts)))
    props=torch.tensor([[rec['property']]]*6,dtype=torch.float32)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(rec['phase'])]*6),7).float()
    output=model(torch.tensor(test),prop=props,sym=sym)[0]
    hidden.clear()
    tape=np.random.default_rng(rows[0]['sampling_seed']).random((6,416))
    answers=defaultdict(list)
    replay=0
    disagreed=0
    for i,seq in enumerate(words):
        previous=set()
        graph=seq[cut:]
        graph=graph[:3*(len(graph)//3)]
        for ndx,(a,b,z) in enumerate(zip(graph[::3],graph[1::3],graph[2::3],strict=True)):
            offset=ndx*3+1
            if offset>=124:
                break
            u,v=int(a),int(b)
            k=edge(u,v,image(z))
            if k in previous and offset>=25:
                position=cut+1+offset
                raw,top=distributions(output[i,position],ids)
                p=top.double().numpy()
                expect=int(np.searchsorted(p.cumsum(),tape[i,position]*p.sum(),side='right'))
                replay+=1
                if expect!=grammar.stoi[z]:
                    disagreed+=1
                    continue
                alternatives=[j for j in ids if edge(u,v,image(labels[j])) not in previous and
                              (u!=v or labels[j]!='ooo')]
                def best(probs):
                    r=float(probs[expect])
                    if not r or not alternatives:
                        return 0.
                    return max(float(probs[j])/r for j in alternatives)
                answers[i].append(dict(step=offset,raw_ratio=best(raw),top_ratio=best(top)))
            previous.add(k)
    return answers,replay,disagreed


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    grammar=reference.Grammar(reference.read(reference.snapshot)['stoi'])
    ids=sorted(grammar.stoi[w] for w in grammar.labels)
    labels={j:grammar.itos[j] for j in ids}
    cohorts=defaultdict(list)
    for group,rec,rows,audit in reference.targets():
        cohorts[rows[0]['seed']].append((group,rec,rows,audit))
    output=[]
    counters=defaultdict(Counter)
    with torch.inference_mode():
        for seed,items in sorted(cohorts.items()):
            model,hidden,*_=reference.load_cpu(seed)
            for block,target,rows,audit in items:
                sites,checks,disagreed=opportunity(model,hidden,target,rows,grammar,ids,labels)
                for name,ratio in POLICIES:
                    begin,end,cap,raw=MODES[name]
                    options={i:[x for x in records if begin<=x['step']<end and x['raw_ratio' if raw else 'top_ratio']>=ratio][:cap]
                             for i,records in sites.items()}
                    changed={i for i,r in options.items() if r}
                    counters[f'{name}|{ratio:.2f}'].update(pools=int(bool(changed)),changed=len(changed),
                       changes=sum(map(len,options.values())),
                       underfilled=int(bool(changed) and audit['selected']['A6']['d4_unique']<3),
                       failures=sum(audit['outcomes'][i]!='UNIQUE_CIF' for i in changed),
                       headroom=(3-audit['selected']['A3']['d4_unique'])*int(bool(changed)))
                output.append(dict(target=target['structure_group'],block=block,opportunities=sites,
                                   checks=checks,disagreed=disagreed))
            del model,hidden
    assert len(output)==64 and len(counters)==50
    print(sum(r['checks'] for r in output),'repeat checks, mismatches',sum(r['disagreed'] for r in output))
    for k,v in sorted(counters.items(),key=lambda kv:(-kv[1]['headroom'],-kv[1]['failures']))[:12]:
        print(k,dict(v))
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(policies=counters,targets=output),indent=2)+'\n')


if __name__=='__main__':
    main()
