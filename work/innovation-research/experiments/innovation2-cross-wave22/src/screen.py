"""Screen 50 mid-decode policies on recorded Q01 proposals with real frozen logits."""
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from collision import CHECKPOINTS,MODES,POLICIES,choose,frontier

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,SYSTEMS,distributions,load_cpu,read,snapshot


def targets():
    archive=EXPS/'innovation2-q01-oracle'
    detail=read(archive/'raw/oracle-audit.json')
    endpoints={r['target']:r for r in detail['targets']}
    for group in 'abcdefgh':
        roster=read(archive/'config'/f'roster-{group}.json')
        for i,rec in enumerate(roster):
            ledger=read(archive/'raw'/f'block-{group}'/f'pool_{i:03d}'/'queue.json')
            assert len(ledger)==6
            assert all(x['target_id']==rec['structure_group'] for x in ledger)
            yield group,rec,ledger,endpoints[rec['structure_group']]


def get_fronts(model,hidden,rec,rows,grammar,images):
    bos,eos=grammar.stoi['>'],grammar.stoi['<']
    tokens=[r['slices'].split() for r in rows]
    cut=next(i for i,x in enumerate(tokens[0]) if x.isdecimal())
    assert all(x[:cut+1]==tokens[0][:cut+1] for x in tokens)
    width=cut+2+max(CHECKPOINTS)
    batch=[]
    for x in tokens:
        ts=([bos]+[grammar.stoi[w] for w in x])[:width]
        batch.append(ts+[eos]*(width-len(ts)))
    prop=torch.tensor([[rec['property']]]*6,dtype=torch.float32)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(rec['phase'])]*6),7).float()
    position=torch.tensor(batch)
    all_logits=model(position,prop=prop,sym=sym)[0]
    hidden.clear()
    n=sum(w in grammar.elements for w in tokens[0][:cut])
    tapes=np.random.default_rng(rows[0]['sampling_seed']).random((6,416))
    assert all(x['sampling_seed']==rows[0]['sampling_seed'] for x in rows)
    snapshots={}
    mismatch=0
    total=0
    for point in CHECKPOINTS:
        front,prob,actions={}, {}, {}
        loc=cut+1+point
        for lane,seq in enumerate(tokens):
            if len(seq)<=loc:
                continue
            observed=grammar.stoi[seq[loc]]
            assert observed in images
            raw,p=distributions(all_logits[lane,loc],images)
            nparr=p.double().numpy()
            sampled=int(np.searchsorted(nparr.cumsum(),tapes[lane,loc]*nparr.sum(),side='right'))
            total+=1
            if sampled!=observed:
                mismatch+=1
                continue
            front[lane]=frontier(seq[:loc],n)
            prob[lane]={j:float(raw[j]) for j in images if raw[j]>0}
            actions[lane]=observed
        snapshots[point]=front,prob,actions
    return snapshots,total,mismatch


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)['stoi'])
    images=sorted(grammar.stoi[x] for x in grammar.labels)
    labels={i:grammar.itos[i] for i in images}
    jobs=defaultdict(list)
    for group,target,rows,audit in targets():
        jobs[rows[0]['seed']].append((group,target,rows,audit))
    stats=defaultdict(Counter)
    reports=[]
    n_seen=0
    n_wrong=0
    with torch.inference_mode():
        for seed,cohort in sorted(jobs.items()):
            model,hidden,*_=load_cpu(seed)
            for block,target,proposals,audit in cohort:
                snapshots,seen,wrong=get_fronts(model,hidden,target,proposals,grammar,images)
                n_seen+=seen
                n_wrong+=wrong
                counts={}
                for mode,ratio in POLICIES:
                    key=f'{mode}|{ratio:.3f}'
                    actions=[]
                    modified=set()
                    for d in MODES[mode][0]:
                        if modified:
                            break
                        f,p,a=snapshots[d]
                        f={j:x for j,x in f.items() if j not in modified}
                        for lane,(other,gain,siblings) in choose(f,p,labels,a,mode,ratio).items():
                            modified.add(lane)
                            actions.append(dict(lane=lane,checkpoint=d,original=labels[a[lane]],
                                                replacement=labels[other],ratio=p[lane][other]/p[lane][a[lane]],
                                                residue_gain=gain,collision=1,sibling_count=siblings))
                    stats[key].update(proposals=len(actions),pools=int(bool(actions)),
                                      collision=sum(x['collision'] for x in actions),
                                      residue_gain=sum(x['residue_gain'] for x in actions),
                                      original_failures=sum(audit['outcomes'][i]!='UNIQUE_CIF' for i in modified),
                                      original_chosen=sum(i in audit['selected']['A3']['order'] for i in modified),
                                      oracle_underfilled_touched=int(bool(modified) and audit['selected']['A6']['d4_unique']<3))
                    counts[key]=actions
                reports.append(dict(target=target['structure_group'],block=block,oracle=audit['selected']['A6']['d4_unique'],
                                    actual=audit['selected']['A3']['d4_unique'],treatments=counts))
            del model,hidden
    assert len(reports)==64 and len(stats)==50
    for name,v in sorted(stats.items(),key=lambda x:(-x[1]['oracle_underfilled_touched'],-x[1]['collision'],-x[1]['original_failures']))[:12]:
        print(name,dict(v))
    print('frozen action matches',n_seen-n_wrong,'/',n_seen)
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(policies=stats,target_rows=reports,checks=n_seen,
                                                       cpu_gpu_mismatch=n_wrong),indent=2)+'\n')


if __name__=='__main__':
    main()
