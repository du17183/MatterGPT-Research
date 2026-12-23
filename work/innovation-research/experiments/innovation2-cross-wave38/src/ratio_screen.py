"""Use frozen teacher-forced likelihoods to audit whole-prefix exchange proposals."""
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

from ratio_edit import POINTS,decide,propose

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,Masks,Prefix,SYSTEMS,load_cpu,q01,read,snapshot,structure


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    g=Grammar(read(snapshot)['stoi'])
    mask=Masks(g)
    truth={r['target']:r for r in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    groups=defaultdict(list)
    for p in q01():
        groups[p.rows[0]['seed']].append(p)
    stats=Counter()
    records=[]
    with torch.inference_mode():
        for seed,panels in sorted(groups.items()):
            model,hidden,*_=load_cpu(seed)
            for panel in panels:
                name=panel.target['structure_group']
                w=[r['slices'].split() for r in panel.rows]
                cut=next(i for i,x in enumerate(w[0]) if x.isdecimal())
                s=panel.rows[0]['sampling_seed']
                outcomes=[]
                used=set()
                for step in POINTS:
                    length=cut+1+step
                    active={j:x[:length] for j,x in enumerate(w) if len(x)>=length}
                    move=propose(active,cut,s,step,used,structure)
                    if move is None:
                        continue
                    props=torch.full((2,1),panel.target['property'],dtype=torch.float32)
                    phase=SYSTEMS.index(panel.target['phase'])
                    sym=F.one_hot(torch.full((2,),phase),7).float()
                    ids=torch.tensor([[g.stoi['>'],*[g.stoi[x] for x in move[k]]] for k in ('old','new')])
                    logits=model(ids,prop=props,sym=sym)[0]
                    hidden.clear()
                    result=decide(move,logits,mask,Prefix)
                    stats['tries']+=1
                    if result is not None:
                        used.add(move['lane'])
                        stats['accepts']+=1
                    outcomes.append(dict(step=step,lane=move['lane'],delta=move['delta'],
                                         accepted=result is not None))
                gap=3-truth[name]['ceiling']
                stats.update(targets=1,affected=bool(used),shortage=int(bool(used) and gap>0),
                             ceiling_gain=gap*int(bool(used)))
                records.append(dict(target=name,oracle_gap=gap,trials=outcomes))
            print(seed,stats,flush=True)
    (ROOT/'raw/ratio-screen.json').write_text(json.dumps(dict(totals=stats,rows=records),indent=2)+'\n')


if __name__=='__main__':
    main()
