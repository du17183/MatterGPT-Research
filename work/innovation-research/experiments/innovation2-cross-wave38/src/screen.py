"""Test frozen-model branch reach under a graph-conditioned residual intervention."""
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from steering import LAYER,POINTS,SCALE,vectors

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,Masks,SYSTEMS,distributions,load_cpu,q01,read,snapshot,token_support


def panel(model,hidden,p,g,m):
    words=[r['slices'].split() for r in p.rows]
    cut=next(i for i,w in enumerate(words[0]) if w.isdecimal())
    n=sum(w.isalpha() and w[0].isupper() and len(w)<=2 for w in words[0][:cut])
    width=max(map(len,words))+1
    batch=len(words)
    ids=torch.tensor([[g.stoi['>'],*[g.stoi[w] for w in row],*[g.stoi['<']]*(width-len(row)-1)] for row in words])
    props=torch.full((batch,1),p.target['property'],dtype=torch.float32)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(p.target['phase'])]*batch),7).float()
    original=model(ids,prop=props,sym=sym)[0]
    hidden.clear()
    tape=np.random.default_rng(p.rows[0]['sampling_seed']).random((batch,416))
    alter=torch.zeros((batch,width+1,model.tok_emb.embedding_dim))
    tests=[]
    for point in POINTS:
        place=cut+1+point
        prefixes={i:w[:place] for i,w in enumerate(words) if len(w)>=place}
        if len(prefixes)<2:
            continue
        z,active=vectors(prefixes,cut,n,g.stoi,model.tok_emb.weight,batch)
        for lane in active:
            # Earliest affected prediction follows the step that sets the register.
            stop=min(place+24,len(words[lane]))
            if place<stop:
                alter[lane,place+2:stop+2]=z[lane]
                tests.extend((lane,index) for index in range(place+1,stop+1))
    if not tests:
        return Counter()
    def steer(module,args,outputs):
        y,attn=outputs
        return y+(SCALE*torch.linalg.vector_norm(y,dim=-1,keepdim=True))*alter,attn
    hooks=[stream[LAYER].register_forward_hook(steer) for stream in (model.blocks_1,model.blocks_2)]
    try:
        updated=model(ids,prop=props,sym=sym)[0]
        hidden.clear()
    finally:
        for hook in hooks:
            hook.remove()
    found=Counter()
    for lane,pos in sorted(tests,key=lambda x:(x[1],x[0])):
        seq=words[lane]
        true=g.stoi[seq[pos]] if pos<len(seq) else g.stoi['<']
        legal=token_support(m,seq[:pos])
        base=distributions(original[lane,pos],legal)[1].double().numpy()
        changed=distributions(updated[lane,pos],legal)[1].double().numpy()
        x,y=(np.searchsorted(np.cumsum(w),tape[lane,pos]*sum(w),side='right') for w in (base,changed))
        found.update(tests=1,mismatch=int(x!=true),changed=int(x==true and x!=y))
        if found['changed']:
            break
    return found


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    g=Grammar(read(snapshot)['stoi'])
    m=Masks(g)
    truth={r['target']:r for r in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    packs=defaultdict(list)
    for p in q01():
        packs[p.rows[0]['seed']].append(p)
    total=Counter()
    rows=[]
    with torch.inference_mode():
        for seed,items in sorted(packs.items()):
            model,hidden,*_=load_cpu(seed)
            for p in items:
                stats=panel(model,hidden,p,g,m)
                target=p.target['structure_group']
                gap=3-truth[target]['ceiling']
                total.update(stats)
                total.update(targets=1,changed_pools=stats['changed']>0,
                    conditional_quantity=int(stats['changed']>0)*gap,shortage_changed=bool(gap and stats['changed']))
                rows.append(dict(target=target,stats=stats,oracle_gap=gap))
            print(seed,len(items),total,flush=True)
    (ROOT/'raw/steering-full-screen.json').write_text(json.dumps(dict(totals=total,rows=rows),indent=2)+'\n')


if __name__=='__main__':
    main()
