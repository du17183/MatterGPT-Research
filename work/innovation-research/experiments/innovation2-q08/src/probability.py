from collections import defaultdict
from hashlib import sha256
from math import log
import os
import sys

import numpy as np
import torch

from q08_common import EXPERIMENTS, ROOT, save

sys.path.insert(0,str(EXPERIMENTS/'innovation2-eos-equivalence/src'))
from upper import Grammar, Masks, SYSTEMS, distributions, load_cpu, q01, read, snapshot, token_support


def score(setup, panels, grammar, masks):
    model, hidden, _, _, _, _, draw, _ = setup
    traces=[[w for w in row['slices'].split()] for panel in panels for row in panel.rows]
    eos=grammar.stoi['<']
    width=max(len(words)+1 for words in traces)
    tensors=[[grammar.stoi['>'],*[grammar.stoi[w] for w in words],*[eos]*(width-len(words)-1)] for words in traces]
    energy=torch.tensor([[p.target['property']] for p in panels for _ in p.rows],dtype=torch.float32)
    phases=torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(p.target['phase']) for p in panels for _ in p.rows]),7).float()
    with torch.inference_mode():
        outcomes=model(torch.tensor(tensors),prop=energy,sym=phases)[0]
        hidden.clear()
        for j,panel in enumerate(panels):
            tape=np.random.default_rng(panel.rows[0]['sampling_seed']).random((6,416))
            for slot,row in enumerate(panel.rows):
                seq=traces[6*j+slot]
                assert row['status']=='EOS'
                assert sha256(tape[slot].astype('<f8').tobytes()).hexdigest()==row['tape_sha']
                first=next(i for i,w in enumerate(seq) if w.isdecimal())+1
                assert seq[first-1]=='0'
                legal_nll=top_nll=0.
                disagreement=0
                zero_support=0
                entropies=[]
                peak=[]
                for step in range(first, len(seq)+1):
                    actual=grammar.stoi[seq[step]] if step < len(seq) else eos
                    legal=token_support(masks,seq[:step])
                    assert actual in legal
                    before,after=distributions(outcomes[6*j+slot,step],legal)
                    choice=int(draw(after[None,:],torch.tensor([tape[slot,step]],dtype=torch.float64))[0])
                    disagreement+=choice!=actual
                    legal_nll-=log(float(before[actual]))
                    mass=float(after[actual])
                    zero_support+=mass==0.
                    top_nll-=log(mass) if mass>0. else 0.
                    if step<first+12:
                        allowed=after[after>0]
                        entropies.append(float(-(allowed*allowed.log()).sum()))
                        peak.append(float(allowed.max()))
                yield dict(target=panel.target['structure_group'],slot=slot,seed=row['seed'],
                           tokens=len(seq)+1-first,nll_precut=legal_nll,
                           nll_top_p=top_nll if not zero_support else None,
                           early_entropy=float(np.mean(entropies)),early_max_prob=float(np.mean(peak)),
                           mismatch=disagreement,zeros=zero_support)


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    g=Grammar(read(snapshot)['stoi'])
    mask=Masks(g)
    seed_groups=defaultdict(list)
    for panel in q01():
        seed_groups[panel.rows[0]['seed']].append(panel)
    trace=[]
    hashes={}
    for seed,panels in sorted(seed_groups.items()):
        setup=load_cpu(seed)
        hashes[seed]=setup[-1]
        for start in range(0,len(panels),2):
            trace.extend(score(setup,panels[start:start+2],g,mask))
        del setup
        print(seed,len(panels),sum(r['mismatch'] for r in trace),flush=True)
    assert len(trace)==384
    save(ROOT/'raw/probability.json',dict(checkpoints=hashes,rows=trace))


if __name__=='__main__':
    main()
