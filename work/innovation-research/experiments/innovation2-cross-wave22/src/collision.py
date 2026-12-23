"""Midstream representative classes and one optional C2-legal spare action."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import sys

EXPS=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(EXPS/'innovation2-cross-wave21/src'))
from middle import edge,frontier,image,minus

CHECKPOINTS=(40,64,88,112)
RATIOS=(.005,.01,.02,.05,.10)
MODES={
 'exact40':((40,),'exact'),
 'exactmiddle':((40,64,88),'exact'),
 'exactlate':((64,88,112),'exact'),
 'gauge40':((40,),'gauge'),
 'gaugemiddle':((40,64,88),'gauge'),
 'gaugemiddle_sparse':((40,88),'gauge'),
 'gaugelate':((64,88,112),'gauge'),
 'quotient40':((40,),'quotient'),
 'quotientmiddle':((40,64,88),'quotient'),
 'quotientlate':((64,88,112),'quotient'),
}
POLICIES=tuple(product(MODES,RATIOS))


def representation(f,kind):
    if kind=='exact':
        return f.key,(0,0,0)
    quotient=tuple((u,v) for u,v,_ in f.key)
    # A gauge transformation adds an equal shift to all parallel edges.
    # Consequently lexicographic selection of the tree edge is gauge-stable.
    neighbours=defaultdict(dict)
    for a,b,z in f.key:
        if a!=b and b not in neighbours[a]:
            neighbours[a][b]=z
            neighbours[b][a]=tuple(-v for v in z)
    shifts={}
    for node in sorted(neighbours):
        if node in shifts:
            continue
        shifts[node]=(0,0,0)
        queue=[node]
        for u in queue:
            for v,z in sorted(neighbours[u].items()):
                if v not in shifts:
                    shifts[v]=tuple(a+b for a,b in zip(shifts[u],z,strict=True))
                    queue.append(v)
    key=quotient if kind=='quotient' else tuple(sorted(
        edge(u,v,minus(z,minus(shifts.get(v,(0,0,0)),shifts.get(u,(0,0,0))))) for u,v,z in f.key))
    origin=minus(shifts.get(f.target,(0,0,0)),shifts.get(f.source,(0,0,0)))
    return key,origin


def canonical_extension(f,label,origin):
    v=minus(image(label),origin)
    return edge(f.source,f.target,v)


def choose(fronts,raw,labels,baseline,mode,ratio):
    kind=MODES[mode][1]
    buckets=defaultdict(list)
    origins={}
    for lane,f in fronts.items():
        if kind!='exact' and f.displacement is None:
            continue
        prior,origins[lane]=representation(f,kind)
        k=prior,tuple(sorted((f.source,f.target)))
        buckets[k].append(lane)
    records=[]
    for siblings in buckets.values():
        if len(siblings)<2:
            continue
        keys={j:canonical_extension(fronts[j],labels[baseline[j]],origins[j]) for j in siblings}
        repeats=Counter(keys.values())
        seen=set()
        for lane in siblings:
            target=keys[lane]
            duplicate=target in seen
            seen.add(target)
            if not duplicate or repeats[target]<2:
                continue
            f=fronts[lane]
            label=labels[baseline[lane]]
            initial=f.increase(label,(2,3))
            supports=raw[lane]
            variants=[]
            existing=set(f.key)
            for alt,p in supports.items():
                if p<supports[baseline[lane]]*ratio or alt==baseline[lane]:
                    continue
                image_alt=labels[alt]
                if f.source==f.target and image_alt=='ooo':
                    continue
                if f.edge(image_alt) in existing or canonical_extension(f,image_alt,origins[lane]) in repeats:
                    continue
                new_value=f.increase(image_alt,(2,3))
                if new_value<initial:
                    continue
                variants.append((p,alt,new_value-initial))
            if variants:
                p,alt,gain=max(variants)
                records.append((p/supports[baseline[lane]],-lane,alt,gain,len(siblings)))
    if not records:
        return {}
    _,reverse,alt,gain,size=max(records)
    return {-reverse:(alt,gain,size)}
