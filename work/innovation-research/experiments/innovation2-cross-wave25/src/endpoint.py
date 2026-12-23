"""Counterfactual endpoint gain during imminent simultaneous graph collisions."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

EXPS=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(EXPS/'innovation2-cross-wave24/src'))
from graft import front_for_second,similar

POINTS=(24,48,72,96)
RATIOS=(.01,.025,.05,.10,.20)
MODES={
 'edge_24':((24,),'edge',.9,False),
 'edge_48':((48,),'edge',.9,False),
 'edge_mid':((48,72,96),'edge',.9,False),
 'edge_wide':((48,72,96),'edge',.75,False),
 'edge_rescue':((48,72,96),'edge',.9,True),
 'quotient_24':((24,),'quotient',.9,False),
 'quotient_48':((48,),'quotient',.9,False),
 'quotient_mid':((48,72,96),'quotient',.9,False),
 'quotient_wide':((48,72,96),'quotient',.75,False),
 'quotient_rescue':((48,72,96),'quotient',.9,True),
}
POLICIES=tuple(product(MODES,RATIOS))


def choose(fronts,law,labels,projected,mode,ratio):
    _,metric,threshold,rescue=MODES[mode]
    paths={}
    for i,f in fronts.items():
        paths[i]=tuple(sorted((f.source,int(labels[projected[i]]))))
    options=[]
    for i,f in fronts.items():
        if i==0:
            continue
        peers=[j for j,k in paths.items() if j<i and paths[i]==k and similar(fronts[j],f,metric)>=threshold]
        if not peers:
            continue
        existing={(a,b) for a,b,_ in f.key}
        peer_next={paths[j] for j in paths if j!=i}
        frequency=Counter(x for u,v,_ in f.key for x in (u,v))
        p=law[i]
        for j,prob in p.items():
            if j==projected[i] or prob<p[projected[i]]*ratio:
                continue
            endpoint=int(labels[j])
            pair=tuple(sorted((f.source,endpoint)))
            if pair in existing or pair in peer_next or endpoint==f.source:
                continue
            old_degree=frequency[int(labels[projected[i]])]
            delta=old_degree-frequency[endpoint]
            if rescue and delta<0:
                continue
            options.append((int(delta>0),prob/p[projected[i]],-i,j,peers))
    if not options:
        return None
    _,relative,after,alt,peers=max(options)
    return dict(receiver=-after,alternate=alt,ratio=relative,anchors=peers)
