"""Independent raw-triplet census and lossless integer edge batching."""
import csv
import hashlib
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time

import numpy as np
from pymatgen.core import Element

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS=ROOT.parent
PROJECT=EXPERIMENTS.parent
DXL=PROJECT.parent
P120=EXPERIMENTS/"P120_periodic_geometry_feasibility"
I01=EXPERIMENTS/"P122_20_algorithm_discovery/I01_residual_geometry_transformer"
AMFR=DXL/"experiments/20261120_compute-1_pgcd_amfr_p0/amfr/profiling"
NATIVE=PROJECT/"repositories/SLICES-v4.0.2/src"
sys.path.insert(0,str(P120/"src"))
from geometry_data120 import Graph, composition, digest, emit, equivalent, fold, roster, save

ZERO=(0,0,0)
FOLDS={"calibration":"validation","test":"test","train":"train"}
NUMBERS=frozenset(e.symbol for e in Element)
def records(path):
    with path.open() as f:return list(csv.DictReader(f))

def jsonl(path):
    with path.open() as f:return [json.loads(l) for l in f if l.strip()]

def sha_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for a in iter(lambda:f.read(1024**2),b""):h.update(a)
    return h.hexdigest()

def parse_raw(s):
    tok=s.strip().split()
    first=next(i for i,t in enumerate(tok) if t in NUMBERS)
    last=next(i for i in range(first,len(tok)) if tok[i].isdigit())
    names=tuple(tok[first:last])
    if not names or not all(x in NUMBERS for x in names) or (len(tok)-last)%3:
        raise ValueError("invalid atom block or edge triplets")
    e=[]
    for a,b,t in zip(tok[last::3],tok[last+1::3],tok[last+2::3],strict=True):
        i,j=int(a),int(b)
        if not (0<=i<len(names) and 0<=j<len(names)) or len(t)!=3 or any(k not in "-o+" for k in t):
            raise ValueError(f"bad triplet: {a} {b} {t}")
        e.append((i,j,tuple("-o+".index(k)-1 for k in t)))
    return names,e,"".join(tok[:first])

def reverse(edge):
    i,j,t=edge
    return j,i,tuple(-k for k in t)

def normalized(raw):
    triples=((int(i),int(j),tuple(int(k) for k in t)) for i,j,t in raw)
    return sorted({min(e,reverse(e)) for e in triples})

def native_unique(raw):
    """Native strategy 4 orders endpoints only; self-image sign remains untouched."""
    return sorted(set(e if e[0]<=e[1] else reverse(e) for e in raw))

def effective(raw):
    return [e for e in normalized(raw) if e[:2]!=(e[0],e[0]) or e[2]!=ZERO]

def spect(raw):
    return Counter((i,j) for i,j,t in raw)

def batch(graphs):
    offsets=np.r_[0,np.cumsum([len(sy) for sy,edges in graphs])]
    ee=[]; inverse=[]
    for k,(_,edges) in enumerate(graphs):
        for e in edges:
            i,j,t=e; a,b,t_=reverse(e);z=len(ee)
            ee.extend(((offsets[k]+i,offsets[k]+j,t),(offsets[k]+a,offsets[k]+b,t_)))
            inverse.extend((z+1,z))
    idx=np.asarray([(i,j) for i,j,t in ee],dtype=np.int64).reshape(-1,2).T
    attr=np.asarray([t for i,j,t in ee],dtype=np.int64).reshape(-1,3)
    return idx,attr,offsets,np.asarray(inverse,dtype=np.int64)

def unbatch(b):
    idx,t,offset,rev=b
    assert np.array_equal(rev[rev],np.arange(len(rev)))
    assert np.array_equal(idx[:,rev],idx[::-1])
    assert np.array_equal(t[rev],-t)
    results=[]
    for lo,hi in zip(offset[:-1],offset[1:],strict=True):
        keep=(idx[0]>=lo)&(idx[0]<hi)
        q=idx[:,keep]-lo;q_attr=t[keep]
        assert ((q>=0)&(q<hi-lo)).all()
        results.append(normalized((int(i),int(j),tuple(map(int,n))) for (i,j),n in zip(q.T,q_attr,strict=True)))
    return results

def stats(sy,raw):
    can=normalized(raw)
    canon=effective(raw)
    direct=set(raw)
    normals=spect(canon)
    nonself=Counter({k:v for k,v in normals.items() if k[0]!=k[1]})
    multis=[v for v in normals.values() if v>1]
    nz=lambda a:sum(t!=ZERO for _,_,t in a)
    oriented_count=len(set((i,j) for i,j,t in canon)|set((j,i) for i,j,t in canon))
    with_self=set((i,j) for i,j,t in can)|set((j,i) for i,j,t in can)
    # Directed native self rows may contain t and -t for the same undirected edge.
    return dict(nodes=len(sy),raw_edges=len(raw),raw_distinct_labels=len({e[2] for e in raw}),
        exact_duplicate_excess=len(raw)-len(direct),reverse_duplicate_excess=len(direct)-len(can),
        explicit_reverse_arcs=sum(reverse(e) in direct and reverse(e)!=e for e in direct),
        explicit_reverse_den=sum(reverse(e)!=e for e in direct),
        native_fixed_edges=len(native_unique(raw)),canonical_edges=len(canon),
        native_signed_self_excess=len(native_unique(raw))-len(can),
        raw_nonzero=nz(raw),nonzero=nz(canon),distinct_labels=len({t for _,_,t in canon}),
        pairs=len(normals),nonself_pairs=len(nonself),multi_pairs=len(multis),
        multi_nonself_pairs=sum(v>1 for v in nonself.values()),
        max_mult=max(normals.values(),default=0),edge_count_in_multi=sum(multis),
        self_images=sum(i==j for i,j,t in canon),zero_self_raw=sum(i==j and t==ZERO for i,j,t in raw),
        zero_self_canonical=len(can)-len(canon),B4_directed_rows=2*len(canon),
        B3_populated_pairs=len(with_self),B3_populated_valid_pairs=oriented_count,
        GNN_mask_pairs=len(with_self|{(i,i) for i in range(len(sy))}),
        T_attention_slots=len(sy)**2)

def groups_i01(entries):
    bins=defaultdict(list); membership={}; unknown=[]
    for r in sorted(entries,key=lambda x:x["id"]):
        q=Graph.from_edges(r["symbols"],r["raw_edges"])
        reps=bins[q.bucket]
        chosen=None
        for name,old in reps:
            state=equivalent(old,q,candidate_cap=20000,map_cap=3000)
            if state.verdict=="EQUAL":
                chosen=name;break
            if state.verdict=="UNKNOWN":
                unknown.append({"id":r["id"],"shadow_group":name,"visits":state.node_maps})
                chosen=name;break
        if chosen is None:
            chosen=r["id"];reps.append((chosen,q))
        membership[r["id"]]=chosen
    return membership,unknown

def loaded():
    by_id={r["id"]:r for r in jsonl(AMFR/"cohort.jsonl")}
    admit={r["id"]:r for r in records(I01/"data/admission.csv")}
    pairs={r["id"]:r for r in jsonl(I01/"data/aligned.jsonl")}
    assert set(by_id)==set(admit) and len(admit)==500 and len(pairs)==495
    assert sum(r["fold"]=="test" for r in pairs.values())==105
    old=[]
    for mid,source in by_id.items():
        sy,edge,hdr=parse_raw(source["SLICES"])
        receipt=admit[mid]
        assert receipt["raw_sha"]==digest(source["SLICES"]) and receipt["cif_sha"]==digest(source["ref_cif"])
        assert FOLDS[receipt["fold"]]==FOLDS[fold(composition(Graph.from_edges(sy,edge)))]
        if mid in pairs:
            canon=Graph.from_edges(sy,edge)
            test=Graph.from_edges(pairs[mid]["symbols"],pairs[mid]["edges"])
            assert canon==test
        old.append(dict(id=mid,symbols=sy,raw_edges=edge,header=hdr,system=source["system"],composition=receipt["composition"],
           fold=FOLDS[receipt["fold"]],status=receipt["status"],seen_source="AMFR",raw=source["SLICES"],cif_sha=receipt["cif_sha"]))
    g,unknown=groups_i01(old)
    for r in old:r["group"]=g[r["id"]]
    return old,by_id,pairs,unknown

def full():
    base={ (r["id"],r["raw_sha"]):r for r in records(P120/"data/roster.csv")}
    raw,_=roster()
    assert len(base)==len(raw)==25225
    out=[]
    for r in raw:
        k=(r["id"],digest(r["raw"]))
        old=base.pop(k)
        assert old["label_sha"]==r["label_sha"] and old["comp"]==r["comp"]
        sy,e,hdr=parse_raw(r["raw"])
        expected=Graph.from_edges(*r["graph"])
        assert expected==Graph.from_edges(sy,e)
        out.append(dict(id=r["id"],symbols=sy,raw_edges=e,header=hdr,system=old["system"],composition=old["comp"],
           fold=FOLDS[old["fold"]],status="SOURCE_BOUND",seen_source=old["origin"],raw=r["raw"],cif_sha=old["label_sha"],group=old["e2"]))
    assert not base
    return out

def group_reps(data):
    hist={}
    for r in sorted(data,key=lambda r:r["id"]):
        previous=hist.setdefault(r["group"],r)
        assert previous["fold"]==r["fold"]
    return list(hist.values())

def add(counter,x):
    for k,v in x.items():
        if isinstance(v,int):
            if k=="max_mult":counter[k]=max(counter[k],v)
            else:counter[k]+=v
    counter["graphs"]+=1
    counter["graphs_with_multi"]+=bool(x["multi_pairs"])
    counter["graphs_with_nonself_multi"]+=bool(x["multi_nonself_pairs"])

def finish(cnt):
    r=lambda n,d:cnt[n]/cnt[d] if cnt[d] else None
    return dict(cnt)|dict(multi_edge_ratio=r("multi_pairs","pairs"),
       mean_multiplicity_all=r("canonical_edges","pairs"),mean_multiplicity_multi=r("edge_count_in_multi","multi_pairs"),
       nonzero_translation_ratio=r("nonzero","canonical_edges"),raw_nonzero_ratio=r("raw_nonzero","raw_edges"),
       explicit_reverse_storage_ratio=r("explicit_reverse_arcs","explicit_reverse_den"))

def main():
    start=time.perf_counter()
    from slices.utils_wyckoff import get_space_group_num_from_letter_enc
    table=[];flat=[];tran=Counter();scopes=[]
    i01,_,pairs,unknown=loaded()
    pool=full()
    for nxd in (i01,pool):
        for r in nxd:
            try: sg=get_space_group_num_from_letter_enc(r["header"]) if r["header"] else None
            except (ValueError,KeyError): sg=None
            r["sg"]=sg
            r["count"]=stats(r["symbols"],r["raw_edges"])
    for name,data in (("P120",pool),("I01_requests",i01),("I01_certified",[r for r in i01 if r["id"] in pairs])):
        for tag,chosen in (("raw_rows",data),("E2_representatives",group_reps(data))):
            totals=defaultdict(Counter)
            for r in chosen:
                x=r["count"]; fo=r["fold"]; n=len(r["symbols"])
                for split in ("all",fo):
                    dims=(("overall","all"),("atom_count",n),("composition",r["composition"]),
                          ("crystal_system",r["system"] or "unknown"),("space_group",r["sg"] or "unknown"))
                    for dim,value in dims:add(totals[split,dim,str(value)],x)
                    for edge in r["raw_edges"]:tran[name,tag,split,"raw",edge[2]]+=1
                    for edge in effective(r["raw_edges"]):tran[name,tag,split,"normalized",edge[2]]+=1
                if tag=="raw_rows":
                    flat.append({k:r[k] for k in ("id","group","fold","sg","system","composition","status","seen_source","cif_sha")}|
                            dict(scope=name,raw_sha=digest(r["raw"]))|x)
            for (fo,dim,value),c in totals.items():
                a=dict(scope=name,basis=tag,split=fo,stratum=dim,key=value)|finish(c)
                table.append(a)
                if dim=="overall":scopes.append(a)
    emit(ROOT/"P123_Multi_Edge_Statistics.csv",table)
    emit(ROOT/"P123_Translation_Distribution.csv",[
         dict(scope=q,basis=b,split=s,layer=l,tx=t[0],ty=t[1],tz=t[2],count=n)
         for (q,b,s,l,t),n in sorted(tran.items())])
    emit(ROOT/"data/per_graph.csv",flat)
    examples=[]
    for name,d in (("P120",pool),("I01",i01)):
        for fo in ("train","validation","test"):
            take=[r for r in d if r["fold"]==fo]
            for key in ("high_mult","single","self","duplicates"):
                val={"high_mult":lambda r:r["count"]["max_mult"],
                     "single":lambda r:int(r["count"]["max_mult"]==1),
                     "self":lambda r:r["count"]["self_images"],
                     "duplicates":lambda r:r["count"]["exact_duplicate_excess"]+r["count"]["reverse_duplicate_excess"]}[key]
                best=max(take,key=lambda r:(val(r),r["id"]))
                if val(best)==0:continue
                examples.append(best|dict(scope=name,example=key,normalized_edges=normalized(best["raw_edges"]),
                                        normalized_effective=effective(best["raw_edges"])))
    with (ROOT/"P123_Examples.jsonl").open("x") as f:
        for r in examples:f.write(json.dumps(r,allow_nan=False,ensure_ascii=False)+"\n")
    # Serialize per-graph exact periodic edges for all feasible claims, without duplicating source CIF.
    with (ROOT/"data/i01_index.jsonl").open("x") as f:
        for r in i01:f.write(json.dumps(r,allow_nan=False,ensure_ascii=False)+"\n")
    names=[AMFR/"cohort.jsonl",I01/"data/admission.csv",I01/"data/aligned.jsonl",I01/"data/train_001/metrics.csv",
           P120/"data/roster.csv",NATIVE/"slices/core.py",NATIVE/"slices/tobascco_net.py",I01/"src/model122.py"]
    save(ROOT/"data/census.json",dict(gpu_h=0,wall_s=time.perf_counter()-start,scopes=scopes,
         i01_equivalence_uncertain=unknown,inputs={str(p):sha_file(p) for p in names}))
    print(len(flat),len(table),len(examples),flush=True)
if __name__=="__main__":
    main()
