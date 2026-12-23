"""Verify the first departure under checkpoint rerouting on the fixed C2 support."""
from collections import Counter
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from route import POINTS,SLOTS,activate,alternate

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,Masks,SYSTEMS,distributions,load_cpu,q01,read,snapshot,token_support


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    g=Grammar(read(snapshot)['stoi'])
    mask=Masks(g)
    q07={x['target']:x for x in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    models={seed:load_cpu(seed) for seed in (9301,9302,9303)}
    result=Counter()
    rows=[]
    with torch.inference_mode():
        for panel in q01():
            target=panel.target['structure_group']
            seed=panel.rows[0]['seed']
            words=[r['slices'].split() for r in panel.rows]
            cut=next(j for j,w in enumerate(words[0]) if w.isdecimal())
            switches=[(s,cut+1+s) for s in POINTS
                      if activate([words[j][:cut+1+s] for j in SLOTS if len(words[j])>=cut+1+s],cut)]
            if not switches:
                rows.append(dict(target=target,changed=False))
                continue
            s,pos=switches[0]
            seq=[words[k] for k in SLOTS]
            width=max(map(len,seq))+1
            batch=len(seq)
            ids=torch.tensor([[g.stoi['>'],*[g.stoi[w] for w in seq1],*[g.stoi['<']]*(width-len(seq1)-1)] for seq1 in seq])
            props=torch.full((batch,1),panel.target['property'],dtype=torch.float32)
            phase=SYSTEMS.index(panel.target['phase'])
            sym=F.one_hot(torch.full((batch,),phase),7).float()
            data=[]
            for ckpt in (seed,alternate(seed)):
                model,hidden,*_=models[ckpt]
                data.append(model(ids,prop=props,sym=sym)[0])
                hidden.clear()
            rng=np.random.default_rng(panel.rows[0]['sampling_seed']).random((6,416))
            first=None
            for t in range(pos,min(width,pos+24)):
                for i,lane in enumerate(SLOTS):
                    row=seq[i]
                    if t>len(row):
                        continue
                    support=token_support(mask,row[:t])
                    p,q=(distributions(m[i,t],support)[1].double().numpy() for m in data)
                    previous=g.stoi[row[t]] if t<len(row) else g.stoi['<']
                    old,new=(int(np.searchsorted(np.cumsum(k),rng[lane,t]*sum(k),side='right')) for k in (p,q))
                    result['matches']+=int(old==previous)
                    result['mismatches']+=int(old!=previous)
                    if old==previous and new!=previous:
                        first=[lane,t]
                        break
                if first:
                    break
            gap=3-q07[target]['ceiling']
            result.update(triggers=1,changed=bool(first),ceiling_gain=int(first is not None)*gap,
                          short_changed=bool(first and gap))
            rows.append(dict(target=target,changed=bool(first),switch=s,first=first,oracle_gap=gap))
    assert len(rows)==64
    (ROOT/'raw/switch-screen.json').write_text(json.dumps(dict(totals=result,rows=rows),indent=2)+'\n')
    print(dict(result),flush=True)


if __name__=='__main__':
    main()
