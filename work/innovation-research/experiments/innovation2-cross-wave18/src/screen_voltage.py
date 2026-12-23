"""First periodic displacement calibration conditional on paired physical endpoints."""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave17/src'))
from aligned_blend import POLICIES,physical_mix,top_action_distribution
sys.path.insert(0,str(EXPS/'innovation2-cross-wave10/src'))
from prefill_coverage import coverage,duplicate_pairs
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,SYSTEMS,load_cpu,read,snapshot

ANCHORS={0,1,4}


def first_context(row):
    words=row.get('permuted_prompt_slices',row['slices']).split()
    start=next(i for i,w in enumerate(words) if w.isdecimal())
    if len(words)<start+2:
        return None
    endpoint=int(words[start+1])
    atom_order=row.get('site_order')
    return words[:start+2],atom_order[endpoint] if atom_order is not None else endpoint,atom_order is not None


def read_panel():
    last=EXPS/'innovation2-cross-wave17'
    tasks=defaultdict(list)
    for group in 'abc':
        scope=last/'raw'/f'live-dev-{group}-fused-generate'/'proposal-ledger'
        cohort=read(last/'config'/f'roster-dev-{group}.json')
        for i,target in enumerate(cohort):
            rows=read(scope/f'{i:03d}.json')['proposals']
            assert all(r['target_id']==target['structure_group'] for r in rows)
            contexts=[first_context(x) for x in rows]
            if any(z is None for z in contexts):
                continue
            receipts=last/'raw'/f'live-dev-{group}-fused'/f'pool_{i:03d}'/'pipeline_result.json'
            delivered=read(receipts)['pools'][0]['selected_unique'] if receipts.exists() else 0
            tasks[rows[0]['seed']].append((group,target,contexts,delivered))
    return tasks


def expected(ps,contexts):
    dictionaries=[{(other,j):float(x) for j,x in enumerate(row)}
                  for row,(_,other,_) in zip(ps.tolist(),contexts,strict=True)]
    return coverage(dictionaries),duplicate_pairs(dictionaries)


def probability_of_change(before,after):
    a=before.double()
    b=after.double()
    a=(a/a.sum(-1,keepdim=True)).cumsum(-1)
    b=(b/b.sum(-1,keepdim=True)).cumsum(-1)
    lo=torch.maximum(F.pad(a[:,:-1],(1,0)),F.pad(b[:,:-1],(1,0)))
    same=(torch.minimum(a,b)-lo).clamp_min(0).sum(-1)
    return (1-same).clamp(0,1)


def score_probe(model,hidden,target,contexts,grammar,delivered):
    tensors=torch.tensor([[grammar.stoi['>'],*[grammar.stoi[w] for w in seq]] for seq,_,_ in contexts])
    n=len(contexts)
    p=torch.tensor([[target['property']]],dtype=torch.float32).repeat(n,1)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(target['phase'])]*n),7).float()
    logits=model(tensors,prop=p,sym=sym)[0][:,-1]
    hidden.clear()
    ids=sorted(grammar.stoi[z] for z in grammar.labels)
    original=(logits[:,ids]/.9).softmax(-1)
    groups=defaultdict(list)
    for i,(_,node,_) in enumerate(contexts):
        groups[node].append(i)
    layouts=[]
    for same in groups.values():
        anchors=[i for i in same if i in ANCHORS]
        alternates=[i for i in same if contexts[i][2]]
        if anchors and alternates:
            layouts.append((anchors,alternates))
    base=top_action_distribution(original)
    typical,copies=expected(base,contexts)
    results={}
    for k,alpha in POLICIES:
        change=original.clone()
        for anchors,alts in layouts:
            local=torch.cat((original[anchors].mean(0,keepdim=True),original[alts]))
            order=torch.arange(len(ids)).repeat(len(alts)+1,1)
            change[alts]=physical_mix(local,order,k,alpha)[1:]
        after=top_action_distribution(change)
        num,d=expected(after,contexts)
        odds=probability_of_change(base,after)
        any_change=float(1-(1-odds).prod())
        results[f'{k}|{alpha:.2f}']=dict(coverage_gain=num-typical,duplicate_gain=copies-d,
            tv=float((after-base).abs().sum()/(2*n)),observable_groups=len(layouts),
            first_displacement_change=any_change,conditional_expected_cif_upper=(3-delivered)*any_change,
            endpoint='UNKNOWN')
    return results


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)['stoi'])
    results=[]
    summary=defaultdict(list)
    with torch.inference_mode():
        for seed,jobs in read_panel().items():
            model,hidden,*_=load_cpu(seed)
            for group,target,contexts,delivered in jobs:
                r=score_probe(model,hidden,target,contexts,grammar,delivered)
                results.append(dict(group=group,target=target['structure_group'],policies=r))
                for key,v in r.items():
                    summary[key].append(v)
            del model,hidden
    out={}
    for key,rs in summary.items():
        out[key]=dict(coverage_gain=sum(r['coverage_gain'] for r in rs)/len(rs),
                      dup_gain=sum(r['duplicate_gain'] for r in rs)/len(rs),
                      mean_tv=sum(r['tv'] for r in rs)/len(rs),
                      affected=sum(r['tv']>1e-6 for r in rs),
                      conditional_expected_cif_upper=sum(r['conditional_expected_cif_upper'] for r in rs),
                      scopes=len(rs),
                      positive_groups=sum(sum(r['policies'][key]['coverage_gain'] for r in results if r['group']==g)>1e-6 for g in 'abc'))
    assert len(out)==50 and len(results)>=18
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(results=results,policies=out),indent=2,allow_nan=False)+'\n')
    for k,r in sorted(out.items(),key=lambda kv:(-kv[1]['positive_groups'],-kv[1]['coverage_gain']))[:8]:
        print(k,r)


if __name__=='__main__':
    main()
