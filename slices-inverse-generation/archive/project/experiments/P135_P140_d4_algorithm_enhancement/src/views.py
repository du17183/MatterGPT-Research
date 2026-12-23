"""Common periodic-edge descriptors, a pair-metric fit, and D405 selectors."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import combinations
import math
import re
from time import perf_counter

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from shared import DATA,load_gzip,dump,arm,csv_write,emit_gzip,textsha
from static import operational,features,compare,quality,worthwhile,immutable_discovery
from shared import take

ELEMENT=re.compile(r"^[A-Z][a-z]?$")
TAG=re.compile(r"^[o+-]{3}$")


@lru_cache(maxsize=16000)
def graph(s):
    t=s.split()
    if not t:return (),()
    a=next((i for i,x in enumerate(t) if ELEMENT.fullmatch(x)),None)
    if a is None:return (),()
    k=a
    while k<len(t) and ELEMENT.fullmatch(t[k]):k+=1
    z=tuple(t[a:k])
    tail=t[k:]
    if not tail or len(tail)%3:return (),()
    out=[]
    for i,j,d in zip(tail[::3],tail[1::3],tail[2::3],strict=True):
        if not (i.isdigit() and j.isdigit() and TAG.fullmatch(d) and max(int(i),int(j))<len(z)):return (),()
        out.append((int(i),int(j),tuple({"o":0,"+":1,"-":-1}[v] for v in d)))
    return z,tuple(out)


def motifs(z,edges):
    """Center-star and unordered triangle voltage descriptors, with gauge invariants."""
    n=len(z)
    if not n:return Counter()
    routes=defaultdict(list)
    deg=np.zeros(n,dtype=int)
    graph=defaultdict(set)
    found=Counter()
    for i,j,t in edges:
        if i!=j:
            graph[i].add(j)
            graph[j].add(i)
        deg[i]+=1;deg[j]+=1
        routes[i,j].append(t)
        routes[j,i].append(tuple(-x for x in t))
        found["bond",tuple(sorted((z[i],z[j]))),int(i==j)]+=1
        if i==j:
            found["image",z[i],math.gcd(*t)]+=1
    for i in range(n):
        found["star",z[i],int(deg[i]),tuple(sorted(z[j] for j in graph[i]))]+=1
    for i in range(n):
        for j in sorted(x for x in graph[i] if x>i):
            for k in sorted(x for x in graph[i]&graph[j] if x>j):
                for a in routes[i,j]:
                    for b in routes[j,k]:
                        for c in routes[k,i]:
                            shift=[a[m]+b[m]+c[m] for m in range(3)]
                            found["triangle",tuple(sorted((z[i],z[j],z[k]))),math.gcd(*shift)]+=1
    for i,j in routes:
        if i>=j:continue
        for a,b in combinations(routes[i,j],2):
            found["parallel",tuple(sorted((z[i],z[j]))),math.gcd(*(x-y for x,y in zip(a,b,strict=True)))]+=1
    return found


def jaccard(a,b):
    z=sum((a|b).values())
    return sum((a&b).values())/z if z else 0.


@lru_cache(maxsize=16000)
def representation(s):
    z,e=graph(s)
    return motifs(z,e)


def topology(p):
    r=[representation(x["slices"]) if x["valid"] else Counter() for x in p["rows"]]
    out=np.zeros((8,8))
    for i,j in combinations(range(8),2):
        if r[i] and r[j]:out[i,j]=out[j,i]=1-jaccard(r[i],r[j])
    return out


def pair_features(p,t):
    z=np.asarray(p["distance"])
    errors=np.array([x["P0_error"] if x["P0_error"] is not None else 2. for x in p["rows"]])
    return np.stack((z,t,z*t,np.abs(errors[:,None]-errors[None,:])),axis=-1)


def flattened(p,t):
    x=pair_features(p,t)
    I,J=np.triu_indices(8,1)
    eligible=[i for i,a in enumerate(p["rows"]) if a["valid"] and a["fingerprint"] and a["e3"] is not None]
    ids=set(eligible)
    return [(x[i,j],float(p["rows"][i]["e3"]!=p["rows"][j]["e3"])) for i,j in zip(I,J,strict=True) if i in ids and j in ids]


def logistic(a,y):
    mu=a.mean(0)
    std=a.std(0).clip(.01)
    z=np.c_[(a-mu)/std,np.ones(len(a))]
    f=(y.mean(),1-y.mean())
    w=np.where(y==1,.5/f[0],.5/f[1])
    def loss(theta):
        log=z@theta
        v=w*(np.logaddexp(0,log)-y*log)
        pen=theta*np.r_[np.ones(z.shape[1]-1),0]
        return v.mean()+.04*np.dot(pen,pen),(z.T@(w*(expit(log)-y)))/len(y)+.08*pen
    m=minimize(loss,np.zeros(z.shape[1]),jac=True,method="L-BFGS-B")
    if not m.success:raise ValueError(m.message)
    return m.x,mu,std


def AUC(score,y):
    from scipy.stats import rankdata
    s=rankdata(score)
    a=int(y.sum())
    b=len(y)-a
    return float((s[y==1].sum()-a*(a+1)/2)/(a*b)) if a and b else None


def main():
    start=perf_counter()
    pools=load_gzip(DATA/"authenticated_pools.jsonl.gz")
    train=[]
    coverage=Counter()
    for p in pools:
        if p["fold"] not in ("train","calibration","discovery"):continue
        for a in p["rows"]:
            if a["valid"]:
                coverage["valid"]+=1
                coverage["graph"]+=bool(graph(a["slices"])[0])
        if p["fold"]=="train":
            train.extend(flattened(p,topology(p)))
    tx=np.stack([x for x,y in train]);ty=np.array([y for x,y in train])
    beta,mu,std=logistic(tx,ty)
    all_=[]
    val=defaultdict(list)
    for p in pools:
        if p["fold"] not in ("calibration","discovery"):continue
        if p["fold"]=="discovery" and p["decode"]!="C2":continue
        top=topology(p)
        f=features(p)
        ds=f["d"]
        x=pair_features(p,top)
        learned=expit(((x-mu)/std)@beta[:-1]+beta[-1])
        if p["fold"]=="discovery":
            y=flattened(p,top)
            for xx,zz in y:
                val["label"].append(zz)
                val["geom"].append(xx[0])
                val["topology"].append(xx[1])
                val["fixed"].append((xx[0]+xx[1])/2)
                val["learned"].append(float(expit(((xx-mu)/std)@beta[:-1]+beta[-1])))
            for name,d in (("B01",ds),("Topology",top),("FixedFused",.5*ds+.5*top),("Learned",learned)):
                k,steps=take(p["rows"],d,"D4",3,p["seed"],p["target_id"])
                row=operational(p,name,f,forced=k)
                row["fallback_rate"]=sum(x["reason"]=="quality-fallback" for x in steps)/3
                all_.append(row)
    # Invariance smoke for a real periodic multiedge graph including a loop and triangle.
    z=("Si","O","O")
    e=((0,1,(0,0,1)),(0,1,(1,0,0)),(1,2,(0,0,0)),(0,2,(1,0,0)),(2,2,(0,1,0)))
    p=np.array([1,2,0])
    shift=np.array([[1,2,0],[0,-1,1],[2,0,0]])
    new=[""]*len(z)
    for i,j in enumerate(p):new[j]=z[i]
    changed=[(int(p[j]),int(p[i]),tuple(-(np.array(t)+shift[i]-shift[j]))) for i,j,t in reversed(e)]
    assert motifs(z,e)==motifs(tuple(new),changed)
    y=np.asarray(val.pop("label"))
    stats={k:AUC(v,y) for k,v in val.items()}
    results=[compare(all_,"Learned",b) for b in ("FixedFused","B01","Topology")]
    g1=worthwhile(results[0]);g2=worthwhile(results[1]) and quality(results[1])
    emit_gzip(arm(405)/"pool_results.jsonl.gz",all_)
    dump(arm(405)/"distance_parameters.json",dict(beta=beta.tolist(),mean=mu.tolist(),std=std.tolist(),input="D4 geometry, topology and P0 error gap"))
    dump(arm(405)/"result.json",dict(direction=405,status="GO" if g1 and g2 else "CONDITIONAL GO" if g1 else "STOP",
       gate1=g1,gate2=g2,n=384,train_pairs=len(ty),test_pairs=len(y),equivalent_pairs=int((y==0).sum()),
       discrimination_auc=stats,coverage=coverage,permutation_reversal_gauge_pass=True,comparisons=results,
       wall_s=perf_counter()-start,training="CPU class-balanced ridge logistic"))
    print("multi-view",stats,g1,g2,flush=True)


if __name__=="__main__":
    main()
