"""Atom occurrence permutations and exact oriented periodic edge transport."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPS = ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave1/src'))
from edit_kernel import edges_only, structure


def choose_permutations(species, count=3):
    n=len(species)
    standard=tuple(range(n))
    fixed=tuple(species)
    choices={}
    for base in (standard,standard[::-1]):
        for i in range(n):
            proposal=base[i:]+base[:i]
            signature=tuple(species[k] for k in proposal)
            if signature!=fixed:
                choices.setdefault(signature,proposal)
    chosen=[]
    signatures=[fixed]
    while choices and len(chosen)<count:
        def priority(candidate):
            return (min(sum(a!=b for a,b in zip(candidate,other,strict=True)) for other in signatures),
                    candidate[0]!=fixed[0], candidate)
        signature=max(choices,key=priority)
        chosen.append(choices.pop(signature))
        signatures.append(signature)
    return chosen


def site_block(head, grammar):
    first=next(i for i,x in enumerate(head) if x in grammar.elements)
    assert all(x in grammar.elements for x in head[first:])
    return tuple(head[:first]),tuple(head[first:])


def transport(words, grammar, order, unpermute=False):
    head, old_edges=edges_only(words)
    label, species=site_block(head,grammar)
    n=len(species)
    assert sorted(order)==list(range(n))
    inverse=[None]*n
    for new,old in enumerate(order):
        inverse[old]=new
    if unpermute:
        mapping=order
        new_species=[species[inverse[i]] for i in range(n)]
    else:
        mapping=inverse
        new_species=[species[i] for i in order]
    edges=[(mapping[a],mapping[b],s) for a,b,s in old_edges]
    return list(label)+new_species+[str(token) for entry in edges for token in entry]


def normalize_opening(words, grammar):
    head, edges=edges_only(words)
    # C2's conditioned SLICES uses an opening first endpoint of zero. Reverse one
    # incident edge if zero is used exclusively as a destination in this orientation.
    target=next((i for i,(a,b,_) in enumerate(edges) if a==0),None)
    if target is None:
        target=next(i for i,(_,b,_) in enumerate(edges) if b==0)
        u,v,offset=edges[target]
        edges[target]=(v,u,offset.translate(str.maketrans('-+','+-')))
    first=edges.pop(target)
    return head+[str(w) for edge in (first,*edges) for w in edge]


