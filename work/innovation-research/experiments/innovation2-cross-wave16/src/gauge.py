"""Integer per-vertex translations in a periodic quotient graph."""
from collections import Counter
from itertools import product

TRITS='-o+'
WEIGHTS=('plain','low_degree','high_degree','multiedge','rare_endpoints','same_species',
         'distinct_species','early_edges','late_edges','heterogeneous_degree')
ORDERS=('forward','reverse','sparse_first','dense_first','element_interleaved')
POLICIES=tuple(product(WEIGHTS,ORDERS))


def read_edges(slices):
    words=slices.split()
    cut=next(i for i,w in enumerate(words) if w.isdecimal())
    tail=words[cut:]
    assert len(tail)%3==0
    head=words[:cut]
    atoms=tuple(w for w in head if w.isalpha() and len(w)<=2 and w[0].isupper())
    edges=[(int(a),int(b),tuple(TRITS.index(c)-1 for c in label))
           for a,b,label in zip(tail[::3],tail[1::3],tail[2::3],strict=True)]
    assert all(0<=a<len(atoms) and 0<=b<len(atoms) for a,b,_ in edges)
    return head,atoms,edges


def translate(edges,offsets):
    return [(a,b,tuple(w+x-y for w,x,y in zip(image,offsets[a],offsets[b],strict=True)))
            for a,b,image in edges]


def reslice(head,edges):
    assert all(-1<=w<=1 for _,_,image in edges for w in image)
    return ' '.join([*head,*(x for a,b,img in edges for x in (str(a),str(b),''.join(TRITS[w+1] for w in img)))])


def solve(atoms,edges,weight,order):
    n=len(atoms)
    deg=Counter(v for a,b,_ in edges for v in (a,b))
    mult=Counter(tuple(sorted((a,b))) for a,b,_ in edges)
    count=Counter(atoms)
    weighted=[]
    for j,(a,b,z) in enumerate(edges):
        factors={'plain':1,'low_degree':max(deg.values())*2+1-deg[a]-deg[b],
                 'high_degree':deg[a]+deg[b],'multiedge':mult[tuple(sorted((a,b)))],
                 'rare_endpoints':n*2+1-count[atoms[a]]-count[atoms[b]],
                 'same_species':1+2*(atoms[a]==atoms[b]),
                 'distinct_species':1+2*(atoms[a]!=atoms[b]),
                 'early_edges':len(edges)-j,'late_edges':j+1,
                 'heterogeneous_degree':1+abs(deg[a]-deg[b])}
        weighted.append(factors[weight])
    ids=list(range(1,n))
    ids.sort(key={'forward':lambda i:i,'reverse':lambda i:-i,
                 'sparse_first':lambda i:(deg[i],i),'dense_first':lambda i:(-deg[i],i),
                 'element_interleaved':lambda i:(atoms[i],-deg[i],i)}[order])
    incidence=[[] for _ in atoms]
    for i,(a,b,z) in enumerate(edges):
        if a!=b:
            incidence[a].append((i,1))
            incidence[b].append((i,-1))
    offsets=[[0,0,0] for _ in atoms]
    delta=[[list(z)[axis] for _,_,z in edges] for axis in range(3)]
    for axis,values in enumerate(delta):
        for _ in range(3):
            improved=False
            for i in ids:
                local=incidence[i]
                old=sum(weighted[j]*abs(values[j]) for j,_ in local)
                best,step=old,0
                for t in (-1,1):
                    if all(-1<=values[j]+d*t<=1 for j,d in local):
                        new=sum(weighted[j]*abs(values[j]+d*t) for j,d in local)
                        if new<best:
                            best,step=new,t
                if step:
                    for j,d in local:
                        values[j]+=d*step
                    offsets[i][axis]+=step
                    improved=True
            if not improved:
                break
    result=translate(edges,offsets)
    assert all(z==tuple(delta[k][j] for k in range(3)) for j,(_,_,z) in enumerate(result))
    return offsets,result
