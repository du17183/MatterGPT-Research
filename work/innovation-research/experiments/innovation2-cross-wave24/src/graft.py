"""Transfer an unfinished, viable branch state and separate its next supported action."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

EXPS=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(EXPS/'innovation2-cross-wave21/src'))
from middle import frontier as edge_frontier

CHECKPOINTS=(48,72,96)

def front_for_second(words,n):
    return edge_frontier([*words,words[-1]],n)

RATIOS=(.05,.10,.20,.35,.50)
MODES={
 'duplicates48':((48,),'edge',.90,False),
 'duplicates_mid':((48,72,96),'edge',.90,False),
 'duplicates_late':((72,96),'edge',.90,False),
 'near_mid':((48,72,96),'edge',.75,False),
 'quotient_mid':((48,72,96),'quotient',.90,False),
 'quotient_late':((72,96),'quotient',.90,False),
 'stall48':((48,),'edge',.85,True),
 'stall_mid':((48,72,96),'edge',.85,True),
 'stall_late':((72,96),'edge',.85,True),
 'stall_quotient':((48,72,96),'quotient',.90,True),
}
POLICIES=tuple(product(MODES,RATIOS))


def similar(a,b,feature):
    if feature=='edge':
        a,b=(Counter(x.key) for x in (a,b))
    else:
        a,b=(Counter((u,v) for u,v,_ in x.key) for x in (a,b))
    d=(a|b).total()
    return (a&b).total()/d if d else 0.


def score(f):
    return min(len(f.ranks[2]),len(f.ranks[3]))


def choose(fronts,p,labels,draws,mode,ratio):
    _,feature,cut,rescue=MODES[mode]
    similarities={(i,j):similar(a,b,feature) for i,a in fronts.items() for j,b in fronts.items()}
    records=[]
    for i,a in fronts.items():
        if i==0:
            continue
        siblings=[j for j in fronts if j<i and similarities[i,j]>=cut]
        low=rescue and score(a)<2
        if not siblings and not low:
            continue
        for j,b in fronts.items():
            if j==i or score(b)<2 or (low and score(b)<=score(a)):
                continue
            if siblings and max(similarities[j,k] for k in siblings)>.74:
                continue
            if similarities[j,i]>.74:
                continue
            current=draws[j]
            viable=[]
            old={(u,v) for u,v,_ in b.key}
            for alt,weight in p[j].items():
                if alt==current or weight<p[j][current]*ratio:
                    continue
                target=int(labels[alt])
                if tuple(sorted((b.source,target))) in old:
                    continue
                viable.append((weight,alt))
            if viable:
                mass,alt=max(viable)
                records.append((int(bool(siblings)),score(b),-similarities[i,j],mass/p[j][current],-i,-j,alt))
    if not records:
        return None
    duplicate,rank,negative_similarity,probability,ri,rj,alt=max(records)
    return dict(receiver=-ri,donor=-rj,alternate=alt,donor_rank=rank,similarity=-negative_similarity,
                donor_alt_ratio=probability,duplicate=bool(duplicate))
