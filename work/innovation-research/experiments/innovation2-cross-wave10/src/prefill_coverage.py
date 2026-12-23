"""Compare original vs declaration permutations using only first-action distributions."""
from collections import defaultdict
from itertools import combinations, product
from math import log, prod

FEATURES=('typed_coverage','physical_coverage','element_coverage','loop_reduction',
          'typed_pair_gain','physical_pair_gain','element_pair_gain',
          'typed_js','physical_js','element_js')
THRESHOLDS=('positive','upper_quartile','upper_half','lower_half','middle_half')
POLICIES=tuple(product(FEATURES,THRESHOLDS))


def edge_distribution(probability,order,species,kind):
    first=order[0]
    mass=defaultdict(float)
    for p,slot in zip(probability,order,strict=True):
        if kind=='element':
            key=species[slot]
        elif kind=='typed':
            key=tuple(sorted((species[first],species[slot])))+(first==slot,)
        else:
            key=tuple(sorted((first,slot)))
        mass[key]+=p
    return mass


def coverage(masses):
    return sum(1-prod(1-m.get(k,0) for m in masses) for k in set().union(*masses))


def duplicate_pairs(masses):
    return sum(sum(p*b.get(k,0) for k,p in a.items()) for a,b in combinations(masses,2))


def js(a,b):
    value=0
    for k in a.keys()|b.keys():
        x,y=a.get(k,0),b.get(k,0)
        if x:
            value+=x*log(2*x/(x+y))
        if y:
            value+=y*log(2*y/(x+y))
    return value/2


def features(probabilities,orders,species):
    alternatives=len(orders)-1
    index=[0]*(6-alternatives)+list(range(1,1+alternatives))
    scores={}
    for kind in ('typed','physical','element'):
        alternatives_mass=[edge_distribution(p,o,species,kind)
                           for p,o in zip(probabilities,orders,strict=True)]
        mix=[alternatives_mass[i] for i in index]
        base=[alternatives_mass[0]]*6
        scores[kind+'_coverage']=coverage(mix)-coverage(base)
        scores[kind+'_pair_gain']=duplicate_pairs(base)-duplicate_pairs(mix)
        scores[kind+'_js']=sum(js(base[0],m) for m in alternatives_mass[1:])/max(alternatives,1)
    scores['loop_reduction']=probabilities[0][0]-sum(probabilities[i][0] for i in index)/6
    return scores


def active(value,limits,name):
    low,mid,high=limits
    if name=='positive':
        return value>1e-7
    if name=='upper_quartile':
        return value>high
    if name=='upper_half':
        return value>mid
    if name=='lower_half':
        return value<mid
    if name=='middle_half':
        return low<value<high
    raise ValueError(name)
