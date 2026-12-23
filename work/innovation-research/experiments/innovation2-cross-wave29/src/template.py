"""Mid-decode escape from a graph already completed by a sibling lane."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

EXPS=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(EXPS/'innovation2-cross-wave24/src'))
from graft import front_for_second
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import structure

POINTS=(24,48,72,96)
RATIOS=(.01,.025,.05,.10,.20)
MODES={
 'indexed_middle':((48,72,96),'indexed',.8),
 'indexed_high':((48,72,96),'indexed',.95),
 'indexed_late':((72,96),'indexed',.8),
 'quotient_middle':((48,72,96),'quotient',.8),
 'quotient_high':((48,72,96),'quotient',.95),
 'quotient_late':((72,96),'quotient',.8),
 'pair_middle':((48,72,96),'presence',.8),
 'pair_high':((48,72,96),'presence',.95),
 'early_quotient':((24,48),'quotient',.85),
 'early_indexed':((24,48),'indexed',.85),
}
POLICIES=tuple(product(MODES,RATIOS))


def features(edges,mode):
    if mode=='indexed':
        return Counter(edges)
    if mode=='quotient':
        return Counter((u,v) for u,v,_ in edges)
    return Counter(set((u,v) for u,v,_ in edges))


def closed(words):
    k,c,r=structure(words)
    return k[1] if c==1 and r==3 else None


def choose(fronts,law,labels,projected,completed,mode,ratio):
    _,style,threshold=MODES[mode]
    options=[]
    for i,f in fronts.items():
        if i==0:
            continue
        prefix=features(f.key,style)
        n=prefix.total()
        if not n:
            continue
        old=int(labels[projected[i]])
        used=tuple(sorted((f.source,old)))
        for reference,finished in completed.items():
            possible=features(finished,style)
            common=(prefix&possible).total()/n
            if common<threshold:
                continue
            pairs=set((u,v) for u,v,_ in finished)
            if used not in pairs:
                continue
            p=law[i]
            for j,v in p.items():
                target=int(labels[j])
                if j==projected[i] or target==f.source or tuple(sorted((f.source,target))) in pairs:
                    continue
                if v<p[projected[i]]*ratio:
                    continue
                options.append((common,v/p[projected[i]],-i,j,reference))
    if not options:
        return None
    substantial,relative,lane,j,ref=max(options)
    return dict(receiver=-lane,alternate=j,ratio=relative,anchor=ref,coverage=substantial)
