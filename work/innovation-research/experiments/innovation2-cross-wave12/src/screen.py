"""Evaluate 50 first-atom-preserving layouts using actual frozen prefill logits."""
import json
import os
from collections import defaultdict
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

from anchor import METRICS,POLICIES,layouts

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave10/src'))
from prefill_coverage import features
sys.path.insert(0,str(EXPS/'innovation2-cross-wave7/src'))
from diagnose import prior_pools
from prefix_policy import choose_permutations
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,Masks,Prefix,SYSTEMS,distributions,load_cpu,read,snapshot


def distribution(model,hidden,row,target,species,orders,grammar,masks):
    n=len(species)
    words=row['slices'].split()
    end=next(i for i,w in enumerate(words) if w.isdecimal())+1
    forced=words[:end]
    prompts=[forced[:-n-1]+[species[i] for i in order]+forced[-1:] for order in orders]
    inputs=torch.tensor([[grammar.stoi['>'],*[grammar.stoi[w] for w in text]] for text in prompts])
    probe=Prefix(grammar)
    for w in forced:
        probe.append(w)
    allowed=sorted(masks.allowed_ids(probe,416-inputs.shape[1]))
    ids=[grammar.stoi[str(i)] for i in range(n)]
    assert set(ids)==set(allowed)
    prop=torch.tensor([[target['property']]],dtype=torch.float32).repeat(len(orders),1)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(target['phase'])]*len(orders)),7).float()
    output=model(inputs,prop=prop,sym=sym)[0][:,-1]
    hidden.clear()
    return {order:distributions(z,allowed)[1][ids].tolist() for order,z in zip(orders,output,strict=True)}


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    prior=EXPS/'innovation2-cross-wave4'
    roster={f['structure_group']:f for p in (prior/'config').glob('roster-dev-*.json') for f in read(p)}
    tasks=defaultdict(list)
    for target,group,old,_,y0,y1,species in prior_pools():
        tasks[old[0]['seed']].append((target,group,old[0],y0,y1,tuple(species)))
    grammar=Grammar(read(snapshot)['stoi'])
    masks=Masks(grammar)
    rollup=defaultdict(list)
    records=[]
    with torch.inference_mode():
        for seed,rows in sorted(tasks.items()):
            model,hidden,*_=load_cpu(seed)
            for target,group,row,y0,y1,species in rows:
                identity=tuple(range(len(species)))
                independent=choose_permutations(species)
                proposals={metric:layouts(metric,species) for metric in METRICS}
                unique=sorted({identity,*independent,*(p for options in proposals.values() for p in options)})
                p=distribution(model,hidden,row,roster[target],species,unique,grammar,masks)
                assert all(abs(sum(probs)-1)<1e-6 for probs in p.values())
                outcomes={}
                for metric,lanes in POLICIES:
                    options=proposals[metric][:len(lanes)]
                    order=[identity,*options]
                    improvement=features([p[k] for k in order],order,species)
                    assert all(t[0]==0 for t in options)
                    key=metric+'|'+','.join(str(j+1) for j in lanes)
                    outcomes[key]=dict(scores=improvement,lanes=list(lanes[:len(options)]),orders=options,
                                       d4='UNKNOWN' if options else y0)
                    rollup[key].append(outcomes[key])
                records.append(dict(target=target,group=group,baseline=y0,old_orbit=y1,
                                    candidate_orders=len(unique),policies=outcomes))
            del model,hidden
    summary={}
    for key,outcomes in rollup.items():
        summary[key]=dict(pools=len(outcomes), changed=sum(bool(x['orders']) for x in outcomes),
                          mean_typed_gain=sum(x['scores']['typed_coverage'] for x in outcomes)/len(outcomes),
                          mean_physical_gain=sum(x['scores']['physical_coverage'] for x in outcomes)/len(outcomes),
                          positive_pool_count=sum(x['scores']['typed_coverage']>1e-6 for x in outcomes),
                          known_endpoint=sum(x['d4']!='UNKNOWN' for x in outcomes))
    assert len(summary)==50 and len(records)==24
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(policies=summary,records=records),
                                                   indent=2,allow_nan=False)+'\n')
    for name,result in sorted(summary.items(),key=lambda kv:(-kv[1]['mean_typed_gain'],kv[0]))[:8]:
        print(name,result)


if __name__=='__main__':
    main()
