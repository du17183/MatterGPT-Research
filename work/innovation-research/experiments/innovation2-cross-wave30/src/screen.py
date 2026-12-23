"""Probe 50 positional C2-neutral context masks on 24 historical CPU trajectories."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import ast
from pathlib import Path
from types import SimpleNamespace
import json
import os
import sys

import numpy as np
import torch
from torch.nn import functional as F

from itertools import product
CONTEXT=Path(__file__).resolve().parents[2]/'innovation2-cross-wave28/src'
sys.path.insert(0,str(CONTEXT))
from context import MODES,arc_keys,mask
POLICIES=tuple(product(MODES,(.20,.40,.60,.80,1.0)))

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent


def load(name,path):
    spec=spec_from_file_location(name,path)
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


s=EXPS/'innovation2-cross-wave19/src'
sys.path.insert(0,str(s))
reference=load('parallel_reference',s/'probe_parallel.py')
from prompt_parallel import prefill_parallel
from upper import SYSTEMS,distributions


def read(path):
    return json.loads(path.read_bytes())


def one_query():
    path=EXPS/'innovation2-wave5/src/device_graph.py'
    code=ast.parse(path.read_text())
    cls,=[n for n in code.body if isinstance(n,ast.ClassDef) and n.name=='DeviceLoop']
    method,=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='transformer']
    item,=[n for n in ast.walk(method) if isinstance(n,ast.keyword) and n.arg=='attn_mask']
    item.value=ast.parse('(causal[None,:] & self.visible[:,:cap])[None,:,None,None,:].expand(2,-1,-1,-1,-1).reshape(2*b,1,1,cap)',mode='eval').body
    scope=dict(torch=torch,F=F)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),str(path),'exec'),scope)
    return scope['transformer']


def tokens(p,tape):
    a=p.double().numpy()
    return int(np.searchsorted(a.cumsum(),tape*a.sum(),side='right'))


def probability_of_change(a,b):
    a=np.cumsum(a.double().numpy())
    b=np.cumsum(b.double().numpy())
    a=a/a[-1]
    b=b/b[-1]
    lower=np.maximum(np.r_[0.,a[:-1]],np.r_[0.,b[:-1]])
    return max(0.,1-np.maximum(0.,np.minimum(a,b)-lower).sum())


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    g=reference.Grammar(reference.read(reference.snapshot)['stoi'])
    images=sorted(g.stoi[z] for z in g.labels)
    exp=EXPS/'innovation2-cross-wave17'
    ckpt=read(exp/'config/live-seal.json')['rosters']
    probe=one_query()
    Packed=reference.get_packed()
    totals=defaultdict(Counter)
    records=[]
    with torch.inference_mode():
        for block in 'abc':
            name='dev-'+block
            roster=read(exp/'config'/f'roster-{name}.json')
            fixture=exp/'raw'/f'live-{name}-six'
            model,hidden,*_=reference.load_cpu(ckpt[name]['checkpoint'])
            for i,target in enumerate(roster):
                key=f'proposal-ledger/{i:03d}.json'
                rows=read(fixture.with_name(fixture.name+'-generate')/key)['proposals']
                seq=[row['slices'].split() for row in rows]
                cut=next(j for j,w in enumerate(seq[0]) if w.isdecimal())
                random=np.random.default_rng(rows[0]['sampling_seed']).random((6,416))
                run=fixture/f'pool_{i:03d}'/'pipeline_result.json'
                count=read(run)['pools'][0]['selected_unique'] if run.exists() else 0
                answers={}
                for f in (48,72):
                    pos=cut+1+f
                    # Guard both tested positions. The mask is chosen before the
                    # next real destination and tested on its following image.
                    live=[j for j,w in enumerate(seq) if len(w)>pos+1]
                    if not live:
                        continue
                    p=Packed(model,len(live),'packed')
                    first=torch.tensor([[g.stoi['>'],*[g.stoi[w] for w in seq[j][:pos]]] for j in live])
                    props=torch.tensor([[target['property']]]*len(live),dtype=torch.float32)
                    sy=F.one_hot(torch.tensor([SYSTEMS.index(target['phase'])]*len(live)),7).float()
                    prefill_parallel(p,first,props,sy)
                    hidden.clear()
                    current=torch.tensor([g.stoi[seq[j][pos]] for j in live])
                    rule=SimpleNamespace(size=len(live),model=model,kv=p,current=current,
                                         depth_range=torch.arange(p.depth))
                    length=first.shape[1]+2
                    old=torch.ones((len(live),length),dtype=torch.bool)
                    rule.visible=old
                    q=torch.tensor([pos+1])
                    rt=probe(rule,q,length)
                    old_codes=[tokens(distributions(z,images)[1],random[j,pos+1]) for j,z in zip(live,rt,strict=True)]
                    baseline_matches=[v==g.stoi[seq[j][pos+1]] for j,v in zip(live,old_codes,strict=True)]
                    for mode,(step,kind,_) in MODES.items():
                        if step!=f:
                            continue
                        frontier=[arc_keys(seq[j][:pos],kind) for j in live]
                        edits=[mask(now,frontier[:i],mode,6) for i,now in enumerate(frontier)]
                        rule.visible=old.clone()
                        for row,r in enumerate(edits):
                            rule.visible[row,r]=False
                        proposal=probe(rule,q,length) if any(edits) else rt
                        originals=[distributions(x,images)[1] for x in rt]
                        alternates=[distributions(x,images)[1] for x in proposal]
                        for alpha in (.20,.40,.60,.80,1.0):
                            label=f'{mode}|{alpha:.2f}'
                            laws=[(1-alpha)*a+alpha*b for a,b in zip(originals,alternates,strict=True)]
                            actions=[tokens(a,random[j,pos+1]) for j,a in zip(live,laws,strict=True)]
                            differences=[probability_of_change(x,y) for x,y in zip(originals,laws,strict=True)]
                            pool_probability=1-float(np.prod([1-d for d in differences]))
                            total_upper=(3-count)*pool_probability
                            changes=sum(v!=u and same for v,u,same in zip(actions,old_codes,baseline_matches,strict=True))
                            totals[label].update(changed=changes,pools=int(changes>0),
                                expected_upper=total_upper,mismatches=baseline_matches.count(False))
                            answers[label]=dict(changed=changes,probability_any=pool_probability,
                                                expected_upper=total_upper,baseline=count)
                records.append(dict(target=target['structure_group'],block=block,rules=answers))
    assert len(records)==24 and len(totals)==50
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(rules=totals,records=records),indent=2)+'\n')
    for k,r in sorted(totals.items(),key=lambda rv:(-rv[1]['expected_upper'],-rv[1]['changed']))[:10]:
        print(k,dict(r))


if __name__=='__main__':
    main()
