"""Cheap information available after token generation and before P96."""
from collections import Counter
import math
import re
from time import perf_counter

ELEMENT = re.compile(r"[A-Z][a-z]?\Z")
IMAGE = re.compile(r"[o+\-]{3}\Z")
NAMES = (
    "atoms", "edges", "tokens", "max_degree", "mean_degree", "components",
    "self_edges", "parallel_edges", "periodic_edges", "covered_fraction", "unique_elements",
    "eligible", "mean_atomic_number", "composition_fraction_max",
)
# An exact locally generated table makes no online dependency on pymatgen.
SYMBOLS = """H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn
Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb
Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm
Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og""".split()
Z = {name:i for i,name in enumerate(SYMBOLS,1)}

def observe(raw, tokens, admitted):
    t = perf_counter()
    words = raw.split()
    offset = next((i for i,w in enumerate(words) if w in Z),len(words))
    end = offset
    while end < len(words) and words[end] in Z:
        end += 1
    elements = words[offset:end]
    tail = words[end:]
    parent = list(range(len(elements)))
    counts = Counter()
    adjacency = Counter()
    degrees = [0]*len(elements)
    edges = []
    def root(node):
        while parent[node]!=node:
            node=parent[node]
        return node
    for i in range(0,len(tail)-2,3):
        u,v,w=tail[i:i+3]
        if not (u.isdigit() and v.isdigit() and IMAGE.fullmatch(w)):
            break
        u,v=int(u),int(v)
        if max(u,v)>=len(elements):
            break
        edges.append((u,v,w))
        degrees[u]+=1
        degrees[v]+=1
        parent[root(u)]=root(v)
        adjacency[min(u,v),max(u,v)]+=1
        names=sorted((elements[u],elements[v]))
        counts["edge:"+"/".join(names)]+=1
        counts["image:"+str(sum(c!="o" for c in w))]+=1
    composition=Counter(elements)
    counts.update("species:"+a for a in elements)
    counts.update("degree:"+str(d) for d in degrees)
    n=len(elements)
    features=[n,len(edges),tokens,max(degrees,default=0),sum(degrees)/max(n,1),
              len({root(i) for i in range(n)}),sum(u==v for u,v,w in edges),
              sum(k-1 for k in adjacency.values()),sum(w!="ooo" for u,v,w in edges),
              sum(d>0 for d in degrees)/max(n,1),len(composition),int(admitted),
              sum(Z[a] for a in elements)/max(n,1),max(composition.values(),default=0)/max(n,1)]
    return features,dict(counts),perf_counter()-t

def graph_distance(a,b):
    if not a and not b:
        return 0.
    fields=a.keys() | b.keys()
    return 1-sum(min(a.get(k,0),b.get(k,0)) for k in fields)/sum(max(a.get(k,0),b.get(k,0)) for k in fields)
