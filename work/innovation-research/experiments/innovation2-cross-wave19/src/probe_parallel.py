"""Compare serialized and batched prefix equations for 50 real CPU test cases."""
import ast
import json
import os
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

from prompt_parallel import prefill_parallel

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave12/src'))
from anchor import layouts
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,SYSTEMS,distributions,load_cpu,read,snapshot


def get_packed():
    old=EXPS/'innovation2-wave3/src/paired_decode.py'
    stmt,=[c for c in ast.parse(old.read_text()).body if isinstance(c,ast.ClassDef) and c.name=='Packed']
    changed=0
    for c in ast.walk(stmt):
        if isinstance(c,ast.keyword) and c.arg=='device' and isinstance(c.value,ast.Constant) and c.value.value=='cuda':
            c.value.value='cpu'
            changed+=1
    assert changed==1
    space=dict(torch=torch,F=F)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[stmt],type_ignores=[])),str(old),'exec'),space)
    return space['Packed']


def evaluate(model,row,grammar,g,base,fast):
    original=row['raw'].split()
    cut=next(i for i,w in enumerate(original) if w.isdecimal())
    words=original[:cut]
    first=next(i for i,x in enumerate(words) if x in grammar.elements)
    species=tuple(words[first:])
    identity=tuple(range(len(species)))
    ops=layouts('tail_hamming',species)
    lanes=[identity]*6
    for i,p in zip((2,3,5)[:len(ops)],ops,strict=True):
        lanes[i]=p
    before=[grammar.stoi['>'],*[grammar.stoi[w] for w in words[:first]]]
    raw=[before+[grammar.stoi[species[i]] for i in p]+[grammar.stoi['0']] for p in lanes]
    tokens=torch.tensor(raw)
    prop=torch.tensor([[row['property']]]*6,dtype=torch.float32)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(row['phase'])]*6),7).float()
    base.prefill(prop,sym)
    reference=torch.cat([base.step(i,tokens[:,i,None]) for i in range(tokens.shape[1])],dim=1)
    masks=[grammar.stoi[str(i)] for i in range(len(species))]
    a=[distributions(r,masks)[1] for r in reference[:,-1]]
    results=[]
    for tile in (1,2,4,8,None):
        attempt=prefill_parallel(fast,tokens,prop,sym,tile)[:,1:]
        b=[distributions(r,masks)[1] for r in attempt[:,-1]]
        logit=float((reference-attempt).abs().max())
        error=max(float((u-v).abs().max()) for u,v in zip(a,b,strict=True))
        same=all(torch.equal(u>0,v>0) for u,v in zip(a,b,strict=True))
        depth=tokens.shape[1]+1
        cache=max(float((u[...,:depth,:]-v[...,:depth,:]).abs().max())
                  for u,v in zip(base.cache,fast.cache,strict=True))
        results.append(dict(chunk=tile,logit_max=logit,cache_max=cache,first_top_p_same=same,
                            first_distribution_max=error))
    return dict(group=g,target=row['structure_group'],prompt_words=tokens.shape[1],cases=results)


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    archive=EXPS/'innovation2-cross-wave17/config'
    ledger=read(archive/'live-seal.json')
    grammar=Grammar(read(snapshot)['stoi'])
    Packed=get_packed()
    data=[]
    with torch.inference_mode():
        for name,count in [('dev-a',3),('dev-b',3),('dev-c',4)]:
            checkpoint=ledger['rosters'][name]['checkpoint']
            model,hidden,*_=load_cpu(checkpoint)
            base,fast=Packed(model,6,'packed'),Packed(model,6,'packed')
            roster=read(archive/f'roster-{name}.json')
            picked=sorted(roster,key=lambda r:next(i for i,w in enumerate(r['raw'].split()) if w.isdecimal()))
            for row in [*picked[:count//2],*picked[-(count-count//2):]]:
                data.append(evaluate(model,row,grammar,name,base,fast))
            hidden.clear()
            del model,hidden,base,fast
    assert len(data)==10 and sum(len(x['cases']) for x in data)==50
    (ROOT/'raw/screen.json').write_text(json.dumps(data,indent=2)+'\n')
    for tile in (1,2,4,8,None):
        a=[c for r in data for c in r['cases'] if c['chunk']==tile]
        print(tile,'worst prompt logit',max(c['logit_max'] for c in a),
              'top-p match',sum(c['first_top_p_same'] for c in a),'/',len(a),
              'worst cache',max(c['cache_max'] for c in a))


if __name__=='__main__':
    main()
