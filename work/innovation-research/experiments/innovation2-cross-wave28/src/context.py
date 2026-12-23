"""Graph-indexed attention history erasure without modifying C2's token stream."""
from collections import Counter,defaultdict
from itertools import product

MODES={
 'copy48':(48,'edge',False),'copy72':(72,'edge',False),
 'pair48':(48,'pair',False),'pair72':(72,'pair',False),
 'typed48':(48,'typed',False),'typed72':(72,'typed',False),
 'peer_edge48':(48,'edge',True),'peer_pair48':(48,'pair',True),
 'peer_edge72':(72,'edge',True),'peer_pair72':(72,'pair',True),
}
CAPS=(1,2,3,4,6)
POLICIES=tuple(product(MODES,CAPS))


def arc_keys(words,kind):
    cut=next(i for i,w in enumerate(words) if w.isdecimal())
    species=tuple(w for w in words[:cut] if w.isalpha() and w[0].isupper() and len(w)<=2)
    graph=words[cut:]
    graph=graph[:3*(len(graph)//3)]
    result=[]
    for i,(a,b,d) in enumerate(zip(graph[::3],graph[1::3],graph[2::3],strict=True)):
        u,v=int(a),int(b)
        if kind=='edge':
            code=min((u,v,d),(v,u,d.translate(str.maketrans('+-','-+'))))
        elif kind=='pair':
            code=tuple(sorted((u,v)))
        else:
            code=tuple(sorted((species[u],species[v])))
        result.append((code,cut+2+3*i))
    return result


def mask(keys,older,mode,cap):
    _,_,with_peer=MODES[mode]
    if with_peer:
        current=Counter(k for k,_ in keys)
        close=False
        for peer in older:
            ref=Counter(k for k,_ in peer)
            n=(current|ref).total()
            close|=bool(n and (current&ref).total()>=.85*n)
        if not close:
            return []
    group=defaultdict(list)
    for key,position in keys:
        group[key].append(position)
    # Leave each last copy and the three most recent complete edges visible.
    protected={position for _,position in keys[-3:]}
    stale=sorted(position for chain in group.values() for position in chain[:-1] if position not in protected)
    return [j for x in stale[:cap] for j in range(x,x+3)]
