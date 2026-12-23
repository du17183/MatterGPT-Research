"""Propose reversible two-edge moves and check the likelihood of the whole prefix."""
import math
from itertools import combinations

import numpy as np
import torch

POINTS=(32,56)
GAMMA=9.0


def index_set(words,cut):
    return {(min(int(x),int(y)),max(int(x),int(y)))
            for x,y,_ in zip(words[cut::3],words[cut+1::3],words[cut+2::3])}


def jaccard(left,right):
    return len(left&right)/max(1,len(left|right))


def propose(prefixes,cut,seed,step,used,shape):
    if len(prefixes)<2:
        return None
    keys={j:index_set(w,cut) for j,w in prefixes.items()}
    active=[]
    for j,old in prefixes.items():
        if j==min(prefixes) or j in used:
            continue
        crowd=max(jaccard(keys[j],keys[k]) for k in keys if k!=j)
        active.append((crowd,-j,j))
    if not active:
        return None
    crowd,_,lane=max(active)
    if crowd<.60:
        return None
    old=prefixes[lane]
    first=len(old)-3*min(9,(len(old)-cut)//3)
    pairs=list(combinations(range(first+1,len(old),3),2))
    rng=np.random.default_rng(np.random.SeedSequence([seed,step,615247]))
    pick=pairs[rng.integers(len(pairs))]
    new=old.copy()
    x,y=pick
    new[x],new[y]=new[y],new[x]
    if new==old:
        return None
    _,old_parts,old_rank=shape(old)
    _,new_parts,new_rank=shape(new)
    if new_parts!=old_parts or new_rank!=old_rank:
        # Reject reverse moves symmetrically when they cross either topology class.
        return None
    new_key=index_set(new,cut)
    after=max(jaccard(new_key,other) for j,other in keys.items() if j!=lane)
    return dict(lane=lane,old=old,new=new,start=x,sites=[x,y],delta=crowd-after,
                log_u=math.log(max(np.finfo(float).tiny,rng.random())))


def log_likelihood(scores,words,offset,mask,phase_state):
    state=phase_state(mask.g)
    for w in words[:offset]:
        state.append(w)
    examples=[]
    for i,w in enumerate(words[offset:],offset):
        legal=sorted(mask.allowed_ids(state,415-i))
        actual=mask.g.stoi[w]
        if actual not in legal:
            return None
        examples.append((i,legal,actual))
        state.append(w)
    score=0.0
    for i,legal,actual in examples:
        logits=scores[i]/.9
        score+=float(logits[actual]-torch.logsumexp(logits[legal],0))
    return score,state


def decide(move,scores,mask,phase_state):
    original=log_likelihood(scores[0],move['old'],move['start'],mask,phase_state)
    changed=log_likelihood(scores[1],move['new'],move['start'],mask,phase_state)
    assert original is not None
    if changed is None:
        return None
    log_alpha=changed[0]-original[0]+GAMMA*move['delta']
    if move['log_u']<min(0.,log_alpha):
        return log_alpha,changed[1]
    return None
