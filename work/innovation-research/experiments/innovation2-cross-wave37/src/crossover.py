"""Splice a verified multi-edge fragment between unfinished periodic graphs."""
from collections import Counter
from dataclasses import dataclass

POINTS=(32,56)
BLOCK_EDGES=4


@dataclass(frozen=True)
class Plan:
    lane: int
    donor: int
    start: int
    donor_start: int
    tokens: tuple
    score: tuple


def edges(words,cut):
    triplets=zip(words[cut::3],words[cut+1::3],words[cut+2::3])
    return Counter((min(int(a),int(b)),max(int(a),int(b))) for a,b,_ in triplets)


def overlap(a,b):
    return (a&b).total()/max(1,(a|b).total())


def coverage(words,cut):
    return {int(word) for i,word in enumerate(words[cut:]) if i%3!=2}


def shortlist(rows,cut,used,shape):
    """Use only current prefixes. Retain an anchor for each affected motif."""
    if len(rows)<3:
        return []
    keys={k:edges(w,cut) for k,w in rows.items()}
    out=[]
    for dst,w in rows.items():
        if dst==min(rows) or dst in used or len(w)-cut<9*3:
            continue
        anchor=max((k for k in rows if k<dst),key=lambda k:overlap(keys[dst],keys[k]))
        initial=overlap(keys[dst],keys[anchor])
        if initial<.72:
            continue
        start=len(w)-3*BLOCK_EDGES
        base_key,components,rank=shape(w)
        start_cov=coverage(w,cut)
        for donor,words in rows.items():
            if donor in (dst,anchor):
                continue
            for at in (start-3*BLOCK_EDGES,start):
                fragment=tuple(words[at:at+3*BLOCK_EDGES])
                if len(fragment)!=3*BLOCK_EDGES:
                    continue
                patched=(*w[:start],*fragment)
                if patched==tuple(w):
                    continue
                if not start_cov<=coverage(patched,cut):
                    continue
                edit_key,new_components,new_rank=shape(patched)
                if not new_components or new_components>components or new_rank<rank or edit_key==base_key:
                    continue
                others=[k for k in rows if k!=dst]
                new=edges(patched,cut)
                nearest=max(overlap(new,keys[k]) for k in others)
                gained=initial-nearest
                if gained<.06:
                    continue
                penalty=max(0,len(patched[cut:])//3-len(new))-(len(w[cut:])//3-len(keys[dst]))
                score=(gained,int(new_rank-rank),components-new_components,-penalty,-dst,-donor)
                out.append(Plan(dst,donor,start,at,patched,score))
    return sorted(out,key=lambda plan:plan.score,reverse=True)


def certificate(words,cut,start,mask,phase_state):
    """Recheck only the replaced window under the frozen C2 vocabulary and horizon."""
    state=phase_state(mask.g)
    for w in words[:start]:
        state.append(w)
    for i,w in enumerate(words[start:],start):
        if mask.g.stoi[w] not in mask.allowed_ids(state,415-i):
            return None
        state.append(w)
    assert (len(words)-cut)%3==0
    return state
