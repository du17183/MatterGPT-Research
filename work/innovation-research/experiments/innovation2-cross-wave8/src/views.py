"""Choose a matched prefix view per lane while retaining every protected original class."""
from itertools import combinations
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave7/src'))
from prefix_policy import SIGNATURES, PROBE, signatures
from orbit_kernel import transport

GUARDS=('ordered','periodic','quotient_wl','indexed_edges','type_voltage')


def candidates(original,alternate,guards,metric):
    lanes=sorted(alternate)
    protected={name:{x[name] for x in original} for name in guards}
    initial=len({x[metric] for x in original})
    best=(initial,0,())
    selected=()
    for size in range(1,1+len(lanes)):
        for choice in combinations(lanes,size):
            chosen=set(choice)
            new=[alternate[j] if j in chosen else r for j,r in enumerate(original)]
            if any(not protected[name].issubset({x[name] for x in new}) for name in guards):
                continue
            value=(len({x[metric] for x in new}),-size,tuple(-j for j in choice))
            if value>best:
                best=value
                selected=choice
    return selected,best[0]-initial


def transformed(raw,order,grammar):
    # A partial view already includes the first complete edge after 32 free tokens
    # unless it terminates before any edge, in which case the class is not admissible.
    cut=next(i for i,w in enumerate(raw) if w.isdecimal())
    end=cut+3*((len(raw)-cut)//3)
    if end==cut:
        return None
    return transport(raw[:end],grammar,order,unpermute=True)


def rough_class(keys):
    return len({item['periodic'] for item in keys})
