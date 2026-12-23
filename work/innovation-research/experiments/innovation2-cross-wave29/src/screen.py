"""Compute supported donor transfers from frozen CPU frontiers on Q01."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from template import EXPS,MODES,POINTS as CHECKPOINTS,POLICIES,choose,closed,front_for_second

ROOT=Path(__file__).resolve().parents[1]
source=spec_from_file_location('midpoint_reference',EXPS/'innovation2-cross-wave21/src/screen.py')
reference=module_from_spec(source)
source.loader.exec_module(reference)


from upper import SYSTEMS,distributions

def get_fronts(model,hidden,rec,rows,grammar,all_indices):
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
    images=all_indices[:n]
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
            front[lane]=front_for_second(seq[:loc],n)
            prob[lane]={j:float(raw[j]) for j in images if raw[j]>0}
            actions[lane]=observed
        complete={j:g for j,seq in enumerate(tokens) if len(seq)<loc and rows[j]['status']=='EOS'
                  and (g:=closed(seq)) is not None}
        snapshots[point]=front,prob,actions,complete
    return snapshots,total,mismatch

def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    g=reference.Grammar(reference.read(reference.snapshot)['stoi'])
    images=[g.stoi[str(i)] for i in range(len(g.indices))]
    labels={i:g.itos[i] for i in images}
    archives=defaultdict(list)
    for group,target,rows,audit in reference.targets():
        archives[rows[0]['seed']].append((group,target,rows,audit))
    diag=reference.read(EXPS/'innovation2-q07/raw/attribution.json')
    truth={r['target']:{(x['i'],x['j']):x['final_pair_match'] for x in r['pairs']} for r in diag['targets']}
    scores=defaultdict(Counter)
    data=[]
    with torch.inference_mode():
        for seed,panel in sorted(archives.items()):
            model,hidden,*_=reference.load_cpu(seed)
            for block,rec,rows,audit in panel:
                snapshots,seen,wrong=get_fronts(model,hidden,rec,rows,g,images)
                name=rec['structure_group']
                dispositions={}
                actual=audit['selected']['A3']['d4_unique']
                for mode,ratio in POLICIES:
                    key=f'{mode}|{ratio:.3f}'
                    hit=None
                    for offset in MODES[mode][0]:
                        front,p,draws,complete=snapshots[offset]
                        hit=choose(front,p,labels,draws,complete,mode,ratio)
                        if hit is not None:
                            hit.update(checkpoint=offset)
                            hit['alternate']=labels[hit['alternate']]
                            break
                    score=scores[key]
                    if hit is not None:
                        rec_i=hit['receiver']
                        receive_ok=audit['outcomes'][rec_i]=='UNIQUE_CIF'
                        anchor_ok=audit['outcomes'][hit['anchor']]=='UNIQUE_CIF'
                        duplicate=any(v is True and rec_i in pair for pair,v in truth[name].items())
                        score.update(pools=1,cover=int(audit['selected']['A6']['d4_unique']<3),
                                     anchor_valid=int(anchor_ok),recipient_failed=int(not receive_ok),
                                     recipient_duplicate=int(duplicate),
                                     headroom=3-actual)
                    dispositions[key]=hit
                data.append(dict(target=name,arms=dispositions,cpu_matches=seen-wrong,receipts=seen))
            del model,hidden
    assert len(data)==64
    for mode,ratio in POLICIES:
        scores.setdefault(f'{mode}|{ratio:.3f}',Counter())
    print('checks',sum(d['cpu_matches'] for d in data),sum(d['receipts'] for d in data))
    for k,r in sorted(scores.items(),key=lambda x:(-x[1]['cover'],-x[1]['anchor_valid']))[:10]:
        print(k,dict(r))
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(rules=scores,targets=data),indent=2)+'\n')


if __name__=='__main__':
    main()
