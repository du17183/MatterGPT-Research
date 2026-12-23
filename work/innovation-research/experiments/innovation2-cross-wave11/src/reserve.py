"""Reserve at most one slot for a rank-valid alternate, protecting original slot five."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

EXPS=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import choose,structure

VIEWS=('indexed_support','indexed_multiset','element_multiset','degree_multiset',
       'degree_element','voltage_class','element_voltage','edge_endpoint',
       'loops_voltage','endpoint_element')
MARGINS=(0.,.05,.10,.20,.30)
POLICIES=tuple(product(VIEWS,MARGINS))


def attributes(words):
    key,_,_=structure(words)
    first=next(i for i,w in enumerate(words) if w.isdecimal())
    species=tuple(w for w in words[:first] if w.isalpha() and w[0].isupper() and len(w)<=2)
    indexed=Counter(key[1])
    degrees=Counter(v for a,b,_ in key[1] for v in (a,b))
    typed=[(tuple(sorted((species[a],species[b]))),tuple(sorted(abs(x) for x in image)),a==b)
           for a,b,image in key[1]]
    return {'indexed_support':Counter(set(indexed)),
            'indexed_multiset':indexed,
            'element_multiset':Counter(t[0] for t in typed),
            'degree_multiset':Counter(degrees.values()),
            'degree_element':Counter((species[v],degrees[v]) for v in range(len(species))),
            'voltage_class':Counter(v for _,v,_ in typed),
            'element_voltage':Counter((el,v) for el,v,_ in typed),
            'edge_endpoint':Counter((a,b) for a,b,_ in key[1]),
            'loops_voltage':Counter((loop,v) for _,v,loop in typed),
            'endpoint_element':Counter((el,loop) for el,_,loop in typed)}


def distance(a,b):
    union=(a|b).total()
    return 1-(a&b).total()/union if union else 0.


def observations(rows):
    order=sorted(range(len(rows)),key=lambda i:(bool(rows[i].get('site_order')),i))
    ordered,selected,_=choose([rows[i] for i in order],3,True,True)
    checked=[ordered[order.index(i)] for i in range(len(rows))]
    selected=[order[i] for i in selected]
    admitted=[j for j in selected if rows[j].get('site_order')]
    if len(admitted)>1:
        available=[j for j in order if j not in selected and not rows[j].get('site_order')]
        assert available
        substitute=max(available,key=lambda j:(checked[j]['eligible'],checked[j]['native_parse'],-j))
        selected[selected.index(admitted[-1])]=substitute
    options=[i for i,row in enumerate(checked) if row.get('site_order') and row['eligible'] and i not in selected]
    if not options or any(rows[i].get('site_order') for i in selected):
        return selected,{},None
    replace=selected[-1]
    if replace==4:
        return selected,{},None
    anchors=[i for i in selected if i!=replace]
    if not all(checked[i]['eligible'] for i in anchors):
        return selected,{},None
    cached={i:attributes(rows[i]['slices'].split()) for i in {*anchors,*options}
            | ({replace} if checked[replace]['eligible'] else set())}
    scores={}
    for name in VIEWS:
        incumbent=min(distance(cached[replace][name],cached[i][name]) for i in anchors) if replace in cached else -1
        scores[name]=[(min(distance(cached[j][name],cached[i][name]) for i in anchors)-incumbent,j)
                      for j in options]
    return selected,scores,replace


def select(state,view,margin):
    old,deltas,replace=state
    if replace is None:
        return old
    gain,chosen=max(deltas[view],key=lambda x:(x[0],-x[1]))
    return [chosen if i==replace else i for i in old] if gain>margin else old
