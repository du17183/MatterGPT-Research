"""R0/R1 graph collisions, frozen R2 pack, and audited finite-label recovery."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import combinations,product
from math import comb
import hashlib
import warnings

import networkx as nx
import numpy as np
from scipy.spatial.distance import pdist
from pymatgen.core import Structure
from common124 import *
from gauge124 import wind_info

sys.path.insert(0,str(I01/"src"))
from model122 import pack


def adjacency(sy,edges,multi):
    g=nx.Graph()
    g.add_nodes_from((i,dict(element=s)) for i,s in enumerate(sy))
    pairs=Counter((i,j) for i,j,t in edges)
    g.add_edges_from((i,j,dict(count=str(n) if multi else "1")) for (i,j),n in pairs.items())
    return g

def signature(m,fields):
    h=hashlib.sha256()
    for k in fields:
        x=m[k]
        h.update(str(x.shape).encode());h.update(str(x.dtype).encode())
        h.update(x.tobytes())
    return h.hexdigest()


@lru_cache(maxsize=None)
def alphabet(loop):
    all_labels=tuple(product((-1,0,1),repeat=3))
    if not loop:return all_labels
    return tuple(t for t in all_labels if t<tuple(-k for k in t))

@lru_cache(maxsize=None)
def options(loop,m):
    candidates=alphabet(loop)
    if comb(len(candidates),m)>100000:return None
    idx=np.array(list(combinations(range(len(candidates)),m)),dtype=np.int16)
    ts=np.asarray(candidates,dtype=np.int8)[idx]
    if loop:return {None:ts}
    group=defaultdict(list)
    for i,row in enumerate(ts.sum(axis=1)):group[tuple(row)].append(i)
    return {k:ts[v] for k,v in group.items()}


def recover(i,j,m,observed,f,h,gauge):
    """Conservative uniqueness under the exact SLICES alphabet and declared FP32 tolerances."""
    loop=i==j
    map_=options(loop,m)
    if map_ is None:return 0,None,"CAPPED"
    fd=(f[j]-f.mean(axis=0))-(f[i]-f.mean(axis=0))
    k=gauge[i]-gauge[j]
    if loop:
        choices=map_[None]
    else:
        target=m*(np.asarray(observed[1:4],dtype=float)-fd-k)
        group=np.rint(target).astype(int)
        if np.max(abs(group-target))>3e-5:
            return 0,None,"INCONSISTENT_INTEGER_SUM"
        choices=map_.get(tuple(group),np.empty((0,m,3),dtype=np.int8))
    if not len(choices):return 0,None,"NO_CANDIDATE"
    corrected=choices+k
    v=corrected+fd
    le=np.linalg.norm(v@h,axis=-1)/4
    uu=np.stack((le.mean(axis=1),(le*le).mean(axis=1),
                 np.linalg.norm(corrected,axis=-1).mean(axis=1)/2),axis=1)
    same=np.all(np.isclose(uu,observed[4:7],rtol=2e-6,atol=2e-7),axis=1)
    found=np.flatnonzero(same)
    candidate=choices[found]
    if not len(candidate):return 0,None,"NO_CANDIDATE"
    full_sets={tuple(sorted(tuple(map(int,t)) for t in option)) for option in candidate}
    if len(full_sets)==1:return 1,next(iter(full_sets)),"UNIQUE"
    fixed=set.intersection(*(set(ss) for ss in full_sets))
    return len(full_sets),tuple(sorted(fixed)),"AMBIGUOUS"


def geometry_diff(a,b):
    h1=np.asarray(a["HY"]);h2=np.asarray(b["HY"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        aa=Structure(h1,a["symbols"],a["Y"]);bb=Structure(h2,b["symbols"],b["Y"])
        from structure121 import make_matcher,pair
        match,asym=pair(aa,bb,make_matcher(False))
        vol=abs(np.log((aa.volume/len(aa))/(bb.volume/len(bb))))
        d=abs(np.sort(pdist(aa.cart_coords))-np.sort(pdist(bb.cart_coords))) if len(aa)==len(bb) else np.array([])
    return dict(CIF_geom_equivalent=match,CIF_asymmetric=asym,absolute_log_Vatom_delta=float(vol),
                raw_unwrapped_distance_spectrum_l2=float(np.linalg.norm(d)) if len(d) else None)


def counterexample():
    toy=load(P123/"P123_Toy_Graph_Results.json")[-1]
    s=["Na","Cl","O"]
    f=np.array(toy["F"]);h=np.array(toy["initial_H"]);h2=np.array(toy["strained_H"])
    aa=normalized(toy["raw_edges_A"]);bb=normalized(toy["raw_edges_B"])
    def v(r,x):
        return dict(symbols=s,edges=r,F0=f.tolist(),H0=x.tolist(),Y=f.tolist(),HY=x.tolist())
    attrs=("z","mask","f","cell","pair")
    a=pack(v(aa,h));b=pack(v(bb,h))
    calc=lambda e,h:geom(f,*split_edges([r for r in e if r[:2]==(0,1)]))@h
    d0=calc(aa,h);e0=calc(bb,h);d=calc(aa,h2);e=calc(bb,h2)
    gap=float(max(abs(np.linalg.norm(d,axis=1)-np.linalg.norm(e,axis=1))))
    eq=equivalent(Graph.from_edges(s,aa),Graph.from_edges(s,bb))
    ra,rt=split_edges(aa);rb,ru=split_edges(bb)
    k=np.array([[3,2,1],[2,-1,3],[-1,1,1]])
    af,at=sw(f,ra,rt,k);bf,bt=sw(f,rb,ru,k)
    affine=bool(np.allclose(geom(af,ra,at)@h,geom(f,ra,rt)@h) and
                 np.allclose(geom(bf,rb,bt)@h,geom(f,rb,ru)@h))
    out=dict(all_actual_inputs_equal={x:bool(np.array_equal(a[x],b[x])) for x in attrs},
          symbols=s,input_H=h.tolist(),strained_H=h2.tolist(),F=f.tolist(),raw_edges=[aa,bb],R0_equal=True,
          R1_equal=Counter((i,j) for i,j,t in aa)==Counter((i,j) for i,j,t in bb),
          r3_result=eq.verdict,gauge_consistent=affine,vectors_before=[d0.tolist(),e0.tolist()],
          vectors_after=[d.tolist(),e.tolist()],max_length_gap_A=gap)
    assert all(out["all_actual_inputs_equal"].values()) and out["R1_equal"] and eq.verdict=="DIFFERENT" and abs(gap-1.9387572771829014)<1e-12
    return out


def main():
    start=time.perf_counter()
    a=load(ROOT/"data/A_receipt.json")
    assert a["pass_gate"]
    raw={r["id"]:r for r in journal(P123/"data/i01_index.jsonl")}
    roster=journal(I01/"data/aligned.jsonl")
    gauge=load(P123/"data/native_tree_gauges.json")
    verified={r["id"]:r["native_k"] for r in journal(ROOT/"data/gauge_records.jsonl.gz")}
    assert all(verified.get(mid,k)==k for mid,k in gauge.items())
    charts=[];which={};sets={k:defaultdict(list) for k in ("R0","R1","R2_pair_legacy","R2_actual_legacy","R2_pair_gauge","R2_actual_gauge","R3")}
    found=[];e2stats={}
    with gzip.open(ROOT/"data/R3_495_edges.jsonl.gz","wt") as out:
        for row in roster:
            rid=row["id"]; rr=raw[rid]
            sy=row["symbols"]; normal=effective(rr["raw_edges"]); gg=Graph.from_edges(sy,normal)
            c,h,r,snf=wind_info(*split_edges(normal),len(sy))
            e2stats[rid]=dict(wind_rank=r,winding_SNF=snf,cycle_dim=len(c),HNF=h)
            g0=adjacency(sy,normal,False);g1=adjacency(sy,normal,True)
            for arm,g in (("R0",g0),("R1",g1)):
                sets[arm][nx.weisfeiler_lehman_graph_hash(g,node_attr="element",edge_attr="count",iterations=3)].append((rid,g))
            sets["R3"][gg.bucket].append((rid,gg))
            offsets=np.asarray(gauge[rid],int);e,t=split_edges(normal); f=np.asarray(row["F0"]);h0=np.asarray(row["H0"])
            fraw=f-offsets
            tt=t+offsets[e[:,0]]-offsets[e[:,1]]
            q=[[int(i),int(j),list(map(int,k))] for (i,j),k in zip(e,tt,strict=True)]
            modelrow=dict(row);modelrow["edges"]=q
            legacy=pack(row);correct=pack(modelrow)
            assert np.allclose(geom(f,e,tt),geom(fraw,e,t),atol=1e-12,rtol=0)
            for arm,b in (("legacy",legacy),("gauge",correct)):
                sets["R2_pair_"+arm][signature(b,("pair","mask"))].append((rid,None))
                sets["R2_actual_"+arm][signature(b,("z","mask","f","cell","pair"))].append((rid,None))
            bundles=defaultdict(list)
            for i,j,t in normal:bundles[i,j].append(t)
            for (i,j),digits in bundles.items():
                for name,info,k in (("legacy",legacy,np.zeros_like(offsets)),("gauge",correct,offsets)):
                    k1=np.asarray(k)
                    ct,partial,status=recover(i,j,len(digits),info["pair"][i,j],f,h0,k1)
                    if status in ("UNIQUE","AMBIGUOUS"):
                        assert set(partial).issubset(digits),(rid,i,j,status,partial,digits)
                    found.append(dict(id=rid,fold=row["fold"],i=i,j=j,chart=name,degree=len(digits),e2=rr["group"],
                            status=status,candidates=ct,recovered=len(partial or []),recovered_t=partial if partial is not None else []))
            orig=[dict(original_eid=j,source=int(i),target=int(k),translation=t,declared_direction="as_in_text") for j,(i,k,t) in enumerate(rr["raw_edges"])]
            out.write(json.dumps(dict(id=rid,group=rr["group"],fold=row["fold"],original_edges=orig,
                normalized=normal,native_tree=q,tree_offset=offsets.tolist(),Fraw=fraw.tolist(),**e2stats[rid]),separators=(",",":"))+"\n")
            which[rid]=(row,gg)
    collisions=[];cells=[]
    for arm,buckets in sets.items():
        unique=set();match_pairs=0;different=0;unknown=0
        for matches in buckets.values():
            if len(matches)<2:continue
            for (i,c),(j,d) in combinations(matches,2):
                if arm in ("R0","R1"):
                    if not nx.is_isomorphic(c,d,node_match=lambda a,b:a["element"]==b["element"],
                                                    edge_match=lambda a,b:a["count"]==b["count"]):continue
                if arm=="R3" and equivalent(c,d).verdict=="DIFFERENT":continue
                a,x=which[i];b,y=which[j]
                p=equivalent(x,y)
                match_pairs+=1
                unique.update([i,j])
                different+=p.verdict=="DIFFERENT"
                unknown+=p.verdict=="UNKNOWN"
                collisions.append(dict(representation=arm,record_type="collision",a=i,b=j,
                    raw_graph_verdict=p.verdict,winding_a=e2stats[i]["winding_SNF"],winding_b=e2stats[j]["winding_SNF"],
                    cycle_dim_a=e2stats[i]["cycle_dim"],cycle_dim_b=e2stats[j]["cycle_dim"],
                    **geometry_diff(a,b)))
        cells.append(dict(representation=arm,record_type="summary",graphs=len(roster),matching_pairs=match_pairs,
                          non_equivalent_collision_pairs=different,unresolved_pairs=unknown,graphs_in_equal_rep=len(unique)))
    emit(ROOT/"P124_Representation_Collision_Results.csv",cells+collisions)
    emit(ROOT/"data/R2_bundle_recovery.csv",found)
    recovery={}
    for key in ("legacy","gauge"):
        x=[r for r in found if r["chart"]==key]
        recovery[key]=dict(bundles=len(x),edges=sum(r["degree"] for r in x),
            statuses=dict(Counter(r["status"] for r in x)),certified_edges=sum(r["recovered"] for r in x))
    toy=counterexample()
    save(ROOT/"data/B_counterexample.json",toy)
    save(ROOT/"data/B_receipt.json",dict(stats=cells,recovery=recovery,elapsed=time.perf_counter()-start,
        full_labeled_edges=recovery["gauge"]["edges"],gpu_h=0))
    print("P124 B done",recovery,flush=True)
if __name__=="__main__":main()
