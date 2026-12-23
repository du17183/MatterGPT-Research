"""Exact first-departure screen with teacher-forced frozen C2 distributions."""
from collections import Counter,defaultdict
from itertools import product
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path[:0]=[str(EXPS/'innovation2-cross-wave31/src'),str(EXPS/'innovation2-cross-wave33/src'),
              str(EXPS/'innovation2-eos-equivalence/src')]
from block import POINTS,SIGNALS,describe,partition
from temporal import coordinated
from upper import Grammar,Masks,SYSTEMS,distributions,load_cpu,q01,read,snapshot,token_support

SCHEDULES=(('coherent','stagger'),('endpoints','independent'),('staged','late'),
           ('opposite_ends','mirror'),('source_image','sparse'))
POLICIES={f'{rule}/{pattern}/{schedule}':(rule,pattern,schedule,POINTS)
          for rule,(pattern,schedule) in product(SIGNALS,SCHEDULES)}


def predict(cdf,u):
    return int(np.searchsorted(cdf,u*cdf[-1],side='right'))


def evaluate(setup, panel, grammar, masks, policies):
    model,hidden,*_=setup
    words=[row['slices'].split() for row in panel.rows]
    eos=grammar.stoi['<']
    width=max(len(w)+1 for w in words)
    traces=[[grammar.stoi['>'],*[grammar.stoi[v] for v in w],*[eos]*(width-1-len(w))] for w in words]
    phase=SYSTEMS.index(panel.target['phase'])
    props=torch.tensor([[panel.target['property']]]*6,dtype=torch.float32)
    sym=torch.nn.functional.one_hot(torch.full((6,),phase),7).float()
    result=model(torch.tensor(traces),prop=props,sym=sym)[0]
    hidden.clear()
    prompt=next(j for j,w in enumerate(words[0]) if w.isdecimal())+1
    n=sum(w.isalpha() and w[0].isupper() and len(w)<=2 for w in words[0][:prompt])
    seed=panel.rows[0]['sampling_seed']
    tape=np.random.default_rng(seed).random((6,416))
    stages={}
    checked={}
    mismatches=0
    checkpoints=sorted({f for policy in policies.values() for f in policy[3]})
    for f in checkpoints:
        i=prompt+f
        state={j:describe(w[:i],n,True) for j,w in enumerate(words) if i<=len(w)}
        by_lane={}
        for lane in state:
            paths=[]
            for pos in range(i,min(i+24,len(words[lane])+1)):
                if (lane,pos) in checked:
                    paths.append(checked[lane,pos])
                    continue
                w=words[lane]
                legal=token_support(masks,w[:pos])
                pdf=distributions(result[lane,pos],legal)[1].double().numpy()
                cdf=pdf.cumsum()
                actual=grammar.stoi[w[pos]] if pos<len(w) else eos
                match=predict(cdf,tape[lane,pos])==actual
                mismatches+=int(not match)
                checked[lane,pos]=(pos,cdf,actual,int(np.count_nonzero(pdf)))
                paths.append(checked[lane,pos])
            by_lane[lane]=paths
        stages[f]=(i,state,by_lane)
    findings={}
    for key,policy in policies.items():
        rule,pattern,schedule,chosen_points,*guard=policy
        encountered=[]
        first=None
        hist=Counter()
        last={}
        for f in chosen_points:
            i,state,by_lane=stages[f]
            groups=partition(state,last,rule)
            last=state
            at_step=[]
            work=guard[0](groups,state) if guard else [(g,g) for g in groups]
            for group,receivers in work:
                block=coordinated(tape,group,i,seed,pattern,schedule)
                for j,lane in enumerate(group):
                    if lane not in receivers:
                        continue
                    for pos,cdf,actual,support in by_lane[lane]:
                        hist['seen']+=1
                        hist['branchable']+=support>1
                        if predict(cdf,block[j,pos-i])!=actual:
                            at_step.append((pos,lane,support))
            if work:
                encountered.append(f)
            if at_step:
                first=min(at_step)
                break
        findings[key]=dict(
            first_departure=first,observed_checkpoints=encountered,window_support=hist)
    return findings,mismatches


def main(root=ROOT, policies=POLICIES):
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)['stoi'])
    masks=Masks(grammar)
    attribution={r['target']:r for r in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    panels=defaultdict(list)
    for panel in q01():
        panels[panel.rows[0]['seed']].append(panel)
    totals=defaultdict(Counter)
    audit=[]
    with torch.inference_mode():
        for seed,group in sorted(panels.items()):
            model=load_cpu(seed)
            for panel in group:
                label=panel.target['structure_group']
                observed=attribution[label]
                finding,mismatches=evaluate(model,panel,grammar,masks,policies)
                audit.append(dict(target=label,seed=seed,oracle=observed['ceiling'],
                                  actual=observed['a3'],mismatches=mismatches,policies=finding))
                for key,f in finding.items():
                    result=f['first_departure']
                    changed=bool(result) or bool(mismatches)
                    totals[key].update(
                        changed_pools=bool(result) and not mismatches,
                        uncertain_pools=bool(mismatches),
                        low_oracle_changed=bool(result) and not mismatches and observed['ceiling']<3,
                        potential_new_oracle_delivery=(3-observed['ceiling'])*changed,
                        potential_new_actual_delivery=(3-observed['a3'])*changed,
                        pools_with_cohort=bool(f['observed_checkpoints']),
                        total_support_positions=f['window_support']['seen'],
                        multi_choice_positions=f['window_support']['branchable'])
            print(seed,len(group),sum(x['mismatches'] for x in audit),flush=True)
    assert len(audit)==64 and len(totals)==50
    data=dict(rows=audit,policies=totals,baseline_actual=sum(r['actual'] for r in audit),
              baseline_oracle=sum(r['oracle'] for r in audit))
    (root/'raw/first-departure-50.json').write_text(json.dumps(data,indent=2)+'\n')
    for key,r in sorted(totals.items(),key=lambda item:-item[1]['potential_new_oracle_delivery'])[:8]:
        print(key,dict(r))


if __name__=='__main__':
    main()
