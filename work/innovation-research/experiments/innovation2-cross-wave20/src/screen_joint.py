"""Evaluate structured first-edge endpoint/displacement proposals with the frozen model."""
from collections import defaultdict
from itertools import product
import json
import os
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave17/src'))
from aligned_blend import top_action_distribution
sys.path.insert(0,str(EXPS/'innovation2-cross-wave10/src'))
from prefill_coverage import coverage,duplicate_pairs
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,SYSTEMS,load_cpu,read,snapshot

FAMILIES=('joint_contrast','joint_agreement','endpoint_contrast','endpoint_agreement',
          'voltage_contrast','voltage_agreement','joint_arithmetic','joint_max',
          'joint_min','copy_free_volume')
STRENGTHS=(.05,.10,.20,.30,.40)
POLICIES=tuple(product(FAMILIES,STRENGTHS))


def first_context(row):
    words=row.get('permuted_prompt_slices',row['slices']).split()
    first=next(i for i,w in enumerate(words) if w.isdecimal())
    return words[:first+1],row.get('site_order')


def forward(model,hidden,target,grammar,contexts):
    seq=torch.tensor([[grammar.stoi['>'],*[grammar.stoi[w] for w in prompt]] for prompt in contexts])
    prop=torch.tensor([[target['property']]]*len(contexts),dtype=torch.float32)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(target['phase'])]*len(contexts)),7).float()
    result=model(seq,prop=prop,sym=sym)[0][:,-1]
    hidden.clear()
    return result


def laws(model,hidden,target,rows,grammar):
    contexts=[first_context(x) for x in rows]
    n=sum(x in grammar.elements for x in contexts[0][0])
    ids=[grammar.stoi[str(i)] for i in range(n)]
    images=sorted(grammar.stoi[x] for x in grammar.labels)
    coords=[tuple(range(n)) if order is None else tuple(order) for _,order in contexts]
    observed=[order is not None for _,order in contexts]
    distinct=list(dict.fromkeys(tuple(w) for w,_ in contexts))
    base=forward(model,hidden,target,grammar,distinct)[:,ids]
    endpoints=top_action_distribution((base/.9).softmax(-1))
    extended=[]
    choices=[]
    for i,(prefix,p) in enumerate(zip(distinct,endpoints,strict=True)):
        for j in torch.where(p>0)[0].tolist():
            choices.append((i,j))
            extended.append([*prefix,str(j)])
    displacement=top_action_distribution((forward(model,hidden,target,grammar,extended)[:,images]/.9).softmax(-1))
    law=torch.zeros((len(distinct),n,len(images)),dtype=torch.float64)
    for (i,j),q in zip(choices,displacement,strict=True):
        law[i,j]=endpoints[i,j]*q
    local=torch.stack([law[distinct.index(tuple(p))] for p,_ in contexts])
    for j,law_ in enumerate(local):
        local[j]=law_/law_.sum()
    return local,coords,observed


def physical(local,order):
    p=torch.zeros_like(local)
    p[torch.tensor(order)]=local
    return p


def normalized(x):
    return x/x.sum().clamp_min(1e-20)


def altered(candidate,anchor,kind,alpha):
    support=candidate>0
    c=candidate.clamp_min(1e-12)
    a=anchor.clamp_min(1e-12)
    if kind in ('joint_arithmetic','joint_max','joint_min'):
        ref={'joint_arithmetic':a,'joint_max':torch.maximum(c,a),'joint_min':torch.minimum(c,a)}[kind]
        return normalized(((1-alpha)*candidate+alpha*normalized(ref*support))*support)
    log_ratio=c.log()-a.log()
    if kind.startswith('endpoint'):
        log_ratio=c.sum(-1,keepdim=True).log()-a.sum(-1,keepdim=True).log()
    if kind.startswith('voltage'):
        log_ratio=log_ratio-c.sum(-1,keepdim=True).log()+a.sum(-1,keepdim=True).log()
    if kind=='copy_free_volume':
        log_ratio=-a.log()
    sign=-1 if kind.endswith('agreement') else 1
    return normalized(candidate*torch.exp(sign*alpha*log_ratio.clamp(-4.,4.)))


def interval_overlap(a,b):
    a=a.cumsum(-1)
    b=b.cumsum(-1)
    previous=torch.maximum(F.pad(a[...,:-1],(1,0)),F.pad(b[...,:-1],(1,0)))
    return (torch.minimum(a,b)-previous).clamp_min(0)


def changed_probability(a,b):
    pa,pb=[x.sum(-1) for x in (a,b)]
    same_endpoint=interval_overlap(pa,pb)
    dims=[x/x.sum(-1,keepdim=True).clamp_min(1e-20) for x in (a,b)]
    same_voltage=interval_overlap(*dims).sum(-1)
    return float((1-(same_endpoint*same_voltage).sum()).clamp(0,1))


def flatten(ps):
    return [dict(enumerate(j.flatten().tolist())) for j in ps]


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    archive=EXPS/'innovation2-cross-wave17'
    grammar=Grammar(read(snapshot)['stoi'])
    seed=read(archive/'config/live-seal.json')['rosters']
    results=[]
    all_policies=defaultdict(list)
    with torch.inference_mode():
        for group in 'abc':
            prefix=f'dev-{group}'
            cohort=read(archive/'config'/f'roster-{prefix}.json')
            raw=archive/'raw'/f'live-{prefix}-fused'
            model,hidden,*_=load_cpu(seed[prefix]['checkpoint'])
            for i,item in enumerate(cohort):
                pack=read(raw.with_name(raw.name+'-generate')/'proposal-ledger'/f'{i:03d}.json')
                assert item['structure_group']==pack['proposals'][0]['target_id']
                value=raw/f'pool_{i:03d}'/'pipeline_result.json'
                n0=read(value)['pools'][0]['selected_unique'] if value.exists() else 0
                local,order,changed=laws(model,hidden,item,pack['proposals'],grammar)
                mapped=[physical(p,o) for p,o in zip(local,order,strict=True)]
                base=flatten(mapped)
                transforms={}
                for kind,alpha in POLICIES:
                    adjusted=[altered(p,mapped[0],kind,alpha) if enabled else p
                              for p,enabled in zip(mapped,changed,strict=True)]
                    law=flatten(adjusted)
                    local_variants=[r[torch.tensor(mapping)] for r,mapping in zip(adjusted,order,strict=True)]
                    change=[changed_probability(a,b) for a,b in zip(local,local_variants,strict=True)]
                    p_any=1.
                    for odds in change:
                        p_any*=1.-odds
                    key=f'{kind}|{alpha:.2f}'
                    ticket=dict(coverage_gain=coverage(law)-coverage(base),collision_gain=duplicate_pairs(base)-duplicate_pairs(law),
                                conditional_expected_cif_upper=(1-p_any)*(3-n0),endpoint='UNKNOWN')
                    transforms[key]=ticket
                    all_policies[key].append(ticket)
                results.append(dict(target=item['structure_group'],group=group,baseline=n0,alternates=sum(changed),treatments=transforms))
            del model,hidden
    aggregates={}
    for k,rr in all_policies.items():
        aggregates[k]=dict(mean_coverage_gain=sum(r['coverage_gain'] for r in rr)/len(rr),
                           mean_collision_gain=sum(r['collision_gain'] for r in rr)/len(rr),
                           expected_cif_upper=sum(r['conditional_expected_cif_upper'] for r in rr))
    assert len(results)==24 and len(aggregates)==50
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(records=results,policies=aggregates),indent=2,allow_nan=False)+'\n')
    for k,r in sorted(aggregates.items(),key=lambda kv:-kv[1]['mean_coverage_gain'])[:10]:
        print(k,r)


if __name__=='__main__':
    main()
