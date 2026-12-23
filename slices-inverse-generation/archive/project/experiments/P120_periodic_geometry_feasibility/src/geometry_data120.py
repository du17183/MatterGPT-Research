"""Recover existing source-bound periodic graphs and census geometric repeats."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import sys
import time

import networkx as nx
import numpy as np
from pymatgen.analysis.structure_matcher import ElementComparator,StructureMatcher
from pymatgen.core import Structure

H=Path(__file__).resolve().parents[1]
P=H.parent.parent
DXL=P.parent
OLD=DXL/"slices_baseline_diagnostic_20261120"
EX=DXL/"experiments"
sys.path.insert(0,str(EX/"20261121_compute-1_mattergpt_p10/src"))
from voltage_graph import Graph,equivalent

TAG=re.compile(r"^[+o-]{3}$")
EL=re.compile(r"^[A-Z][a-z]?$")
PHASE=P/"experiments"
MAN=PHASE/"P81_supervised_data_scaling/manifests/P81_supervised_data_manifest.csv"
RAW=PHASE/"P102_periodic_graph_identifiability_transformer/data/D20000.jsonl"
ORBIT=OLD/"p19_20261120/results/p19/orbit_dataset.jsonl.gz"
V4=OLD/"p20_20261120/results/p20/source_cifs.jsonl.gz"

def digest(b):
    return hashlib.sha256(b.encode() if isinstance(b,str) else b).hexdigest()

def load(p):
    return json.loads(Path(p).read_text())

def rows(p):
    with p.open() as f:return list(csv.DictReader(f))

def emit(p,rows_):
    rows_=list(rows_)
    with p.open("w",newline="") as f:
        c=csv.DictWriter(f,sorted({k for r in rows_ for k in r}),lineterminator="\n")
        c.writeheader()
        for r in rows_:c.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,tuple,dict)) else v for k,v in r.items()})

def save(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n")

def parse(raw):
    ts=raw.strip().split()
    i=next(i for i,x in enumerate(ts) if EL.fullmatch(x))
    j=i
    while j<len(ts) and EL.fullmatch(ts[j]):j+=1
    assert j<len(ts) and (len(ts)-j)%3==0,raw[:100]
    assert all(TAG.fullmatch(t) and u.isdecimal() and v.isdecimal()
               for u,v,t in zip(ts[j::3],ts[j+1::3],ts[j+2::3],strict=True))
    return Graph.from_edges(ts[i:j],((int(u),int(v),tuple(" -o+".index(c)-2 for c in t))
                    for u,v,t in zip(ts[j::3],ts[j+1::3],ts[j+2::3],strict=True)))

def graph_blob(g):
    return [g.symbols,g.edges]

def composition(g):
    c=Counter(g.symbols)
    q=math.gcd(*c.values())
    return "|".join(f"{e}:{n//q}" for e,n in sorted(c.items()))

def fold(key):
    v=int(digest("P120_geometry_v1|"+key)[:8],16)/2**32
    return "train" if v<.65 else "calibration" if v<.80 else "test"

def sgroup_label(text,raw):
    # The frozen SLICES text encodes exact space group in the header; retained literally for no-source cases.
    first=next(i for i,t in enumerate(raw.split()) if EL.fullmatch(t))
    return " ".join(raw.split()[:first])

def roster():
    sources={}
    by_identity=defaultdict(list)
    for r in rows(MAN):
        by_identity[r["structure_identity"]].append(r)
    with gzip.open(V4,"rt") as f:
        v4={x["source_sha"]:x["original_CIF"] for line in f if (x:=json.loads(line))["original_CIF"]}
    for p in sorted({r["original_cif_path"] for v in by_identity.values() for r in v if r["original_cif_path"]}):
        q=P/p
        if q.is_file() and q.suffix==".csv":
            for r in rows(q):
                cif=r.get("cif") or r.get("CIF")
                if cif:
                    sources[digest(cif)]=cif
    original={}
    with gzip.open(ORBIT,"rt") as f:
        for line in f:
            r=json.loads(line)
            if r.get("status")!="PASS":continue
            original[r["cif_sha256"]]=r
    out={}
    with RAW.open() as f:
        for line in f:
            q=json.loads(line)
            h=q["cif_sha256"]
            cif=v4.get(h) or sources.get(h)
            old=by_identity[q["sample_id"]]
            source_sha=next((r["original_cif_sha256"] for r in old if r["slices_sha256"]==q["raw_sha256"]
                 and r["original_cif_sha256"] in sources and (r["serialized_structure_sha256"]==h or (
                   not h and r["serialized_structure_sha256"]==r["original_cif_sha256"] and
                   r["sequence_cif_path"]==r["original_cif_path"] and
                   r["sequence_cif_row_0based"]==r["original_cif_row_0based"]))),None)
            if cif is None and source_sha:
                cif=sources[source_sha]
                h=h or source_sha
            g=parse(q["raw"])
            assert len(g.symbols)==q["n"],q["sample_id"]
            out[(h,q["raw_sha256"])]=dict(id="P81:"+q["sample_id"],origin="D20000",prior_split="train",
                cif_sha=h,label_sha=digest(cif) if cif else None,label_status="SHA_BOUND_CIF" if cif else "NO_BOUND_CIF",
                cif=cif,raw=q["raw"],raw_sha=q["raw_sha256"],graph=graph_blob(g),comp=composition(g),
                system=old[0]["crystal_system"] if old else "",header=sgroup_label(cif,q["raw"]),
                bound_v4_aligned=h in original)
    for i,r in enumerate(t for v in by_identity.values() for t in v):
        h=r["serialized_structure_sha256"]
        raw=r["slices"].strip()
        if not raw or not h or not r["slices_sha256"] or digest(raw)!=r["slices_sha256"]:continue
        if (h,digest(raw)) in out:continue
        if r["sequence_cif_path"]==r["original_cif_path"] and r["original_cif_row_0based"]==r["sequence_cif_row_0based"]:
            cif=sources.get(h) if h==r["original_cif_sha256"] else None
        else:
            cif=v4.get(h)
        if not cif:continue
        try:g=parse(raw)
        except (ValueError,AssertionError,StopIteration):continue
        out[h,digest(raw)]=dict(id=f"P81_EXTRA:{i}",origin="P81_bound_extra",prior_split=r["source_split"],
            cif_sha=h,label_sha=digest(cif),label_status="SHA_BOUND_CIF",cif=cif,raw=raw,raw_sha=digest(raw),
            graph=graph_blob(g),comp=composition(g),system=r["crystal_system"],header=sgroup_label(cif,raw),
            bound_v4_aligned=h in original)
    for h,r in original.items():
        raw=r["text"].strip()
        g=parse(raw)
        if (h,digest(raw)) in out:
            out[h,digest(raw)]["legacy_v4_split"]=r["split"]
            continue
        cif=v4.get(h)
        out[h,digest(raw)]=dict(id="V4:"+r["structure_id"],origin="V4",prior_split=r["split"],cif_sha=h,label_sha=digest(cif) if cif else None,
            label_status="SHA_BOUND_CIF" if cif else "NO_BOUND_CIF",cif=cif,raw=raw,raw_sha=digest(raw),graph=graph_blob(g),comp=composition(g),
            system=r["crystal_system"],header=sgroup_label(cif,raw),bound_v4_aligned=True,legacy_v4_split=r["split"])
    # Keep the external E2/E3 files separate: generated endpoints are not labels.
    return list(out.values()),original

def make_matcher(scale):
    return StructureMatcher(ltol=.05,stol=.10,angle_tol=2,primitive_cell=True,scale=scale,
                            attempt_supercell=False,comparator=ElementComparator())

def pair(a,b,m):
    one=bool(m.fit(a,b))
    other=bool(m.fit(b,a))
    return (one and other,one!=other)

def graph_groups(x):
    key,group=x
    reps=[]
    results={}
    unknown=[]
    for r in group:
        gr=Graph.from_edges(*r["graph"])
        near=None
        for lead,g2 in reps:
            res=equivalent(g2,gr,candidate_cap=20000,map_cap=3000)
            if res.verdict=="EQUAL":
                near=lead
                break
            if res.verdict=="UNKNOWN":
                unknown.append((r["id"],lead,res.candidates,res.node_maps))
        if near is None:
            near=r["id"]
            reps.append((near,gr))
        results[r["id"]]=near
    return results,unknown

def census(x):
    comp,group=x
    absolute,scaled=make_matcher(False),make_matcher(True)
    no_sha={}
    refused=[]
    for r in group:
        h=r["label_sha"]
        if not h or h in no_sha:continue
        try:
            s=Structure.from_str(r["cif"],fmt="cif")
            if not s.is_ordered or s.volume<=0 or not np.isfinite(s.cart_coords).all():
                raise ValueError("disorder or malformed geometry")
            no_sha[h]=s
        except (ValueError,RuntimeError,IndexError,TypeError) as exc:
            refused.append((r["id"],repr(exc)))
    pool=defaultdict(list)
    for r in group:pool[r["e2"]].append(r)
    geom_rows=[]
    pair_rows=[]
    for c,rs in pool.items():
        ordered={r["label_sha"]:r for r in sorted(rs,key=lambda r:r["id"]) if r["label_sha"] in no_sha}
        labs=sorted(ordered)
        clusters=[]
        non_scale=0
        only_scale=0
        uncertain=0
        table={}
        for i,h in enumerate(labs):
            for k in labs[:i]:
                if len(table)>=3000:
                    uncertain+=1
                    continue
                a,b=no_sha[h],no_sha[k]
                actual,asym=pair(a,b,absolute)
                same_shape,scale_asym=(True,False) if actual else pair(a,b,scaled)
                uncertain+=int(asym or scale_asym)
                # One-way tolerance disagreements stay UNKNOWN.
                verdict="SAME" if actual else "UNKNOWN" if asym or scale_asym else "SCALE" if same_shape else "SHAPE_OR_SITES"
                table[frozenset((h,k))]=verdict
                non_scale+=verdict=="SHAPE_OR_SITES"
                only_scale+=verdict=="SCALE"
                nfit=None
                if verdict!="UNKNOWN":
                    try:
                        ans=scaled.get_rms_dist(a,b)
                        nfit=float(ans[0]) if ans else None
                    except (ValueError,RuntimeError,TypeError):pass
                p,q=ordered[h],ordered[k]
                pair_rows.append(dict(e2=c,a=p["id"],b=q["id"],a_label=h,b_label=k,kind=verdict,
                    same_header=p["header"]==q["header"],same_crystal_system=p["system"]==q["system"],
                    volume_per_atom_a=a.volume/len(a),volume_per_atom_b=b.volume/len(b),rms_scaled_normalized=nfit))
            for cl in clusters:
                if all(table.get(frozenset((h,k)))=="SAME" for k in cl):
                    cl.append(h);break
            else:clusters.append([h])
        geom_rows.append(dict(e2=c,cifs=len(rs),known_distinct_cif_bytes=len(labs),geometry_clusters=len(clusters),non_scale=non_scale,
                          scale_only=only_scale,uncertain_pairs=uncertain,composition=comp,fold=fold(comp),
                          unlabeled=sum(r["label_sha"] not in no_sha for r in rs)))
    # Additional structure-wide dedup on the reduced composition, excluding comparisons after the cap.
    # Same-graph E3 complete-link above is independent of this representative count.
    reps=[]
    unscanned=0
    comparisons=0
    for h,s in no_sha.items():
        if comparisons>=350:
            unscanned+=1
            continue
        vol=s.volume/len(s)
        for k,v in reps:
            if not (.70<=vol/v<=1.43):continue
            comparisons+=1
            same,_=pair(s,no_sha[k],absolute)
            if same:break
            if comparisons>=350:
                unscanned+=1
                break
        else:reps.append((h,vol))
    return geom_rows,pair_rows,dict(composition=comp,distinct_hashes=len(no_sha),representatives=len(reps),
            unresolved=unscanned,comparisons=comparisons,fold=fold(comp)),refused

def main():
    t=time.perf_counter()
    rr,orig=roster()
    buckets=defaultdict(list)
    for r in rr:
        g=Graph.from_edges(*r["graph"])
        buckets[g.bucket].append({k:v for k,v in r.items() if k!="cif"})
    print("ROSTER",len(rr),"matching buckets",len(buckets),"max occupied",max(map(len,buckets.values())),flush=True)
    known={}
    unknown=[]
    with ProcessPoolExecutor(max_workers=10) as ex:
        for j,(d,uq) in enumerate(ex.map(graph_groups,buckets.items(),chunksize=24),1):
            known.update(d);unknown.extend(uq)
            if j%5000==0:print("E2",j,len(buckets),flush=True)
    assert len(known)==len(rr)
    by=defaultdict(list)
    for r in rr:
        r["e2"]=known[r["id"]]
        r["fold"]=fold(r["comp"])
        by[r["comp"]].append(r)
    print("E2 DONE",len(set(known.values())),"unknown",len(unknown),flush=True)
    a=[];b=[];d=[];errors=[]
    with ProcessPoolExecutor(max_workers=10) as ex:
        for i,(j,k,l,m) in enumerate(ex.map(census,by.items(),chunksize=12),1):
            a+=j;b+=k;d.append(l);errors+=m
            if i%5000==0:print("GEOM",i,len(by),flush=True)
    emit(H/"data/roster.csv",({k:v for k,v in r.items() if k not in ("cif","raw","graph")} for r in rr))
    emit(H/"data/e2_geometry_groups.csv",a)
    if b:emit(H/"data/e2_geometry_pairs.csv",b)
    if unknown:emit(H/"data/e2_unknown.csv",[dict(a=u[0],b=u[1],map_tries=u[3],candidate_tries=u[2]) for u in unknown])
    if errors:emit(H/"data/cif_errors.csv",[dict(id=i,error=e) for i,e in errors])
    emit(H/"data/geometry_representatives.csv",d)
    labelled=[]
    for h,q in sorted(orig.items()):
        if not q.get("encoding_cell") or not q.get("edges"):continue
        g=Graph.from_edges(q["symbols"],q["edges"])
        s=Structure.from_dict(q["encoding_cell"])
        if tuple(x.specie.symbol for x in s)!=g.symbols:
            continue
        c=composition(g)
        labelled.append(dict(id=q["structure_id"],cif_sha=h,composition=c,fold=fold(c),legacy=q["split"],symbols=g.symbols,
                 edges=g.edges,H=s.lattice.matrix.tolist(),F=s.frac_coords.tolist(),sg=q["sg"]))
    with gzip.open(H/"data/aligned_v4.jsonl.gz","wt") as f:
        for r in labelled:f.write(json.dumps(r,ensure_ascii=False)+"\n")
    grouped_known={r["e2"]:r for r in rr}
    gkeys={(r["e2"],r["header"]) for r in rr}
    qraw=Counter(r["origin"] for r in rr)
    old_cross=defaultdict(set)
    cs=defaultdict(set)
    for r in rr:
        old_cross[r["e2"]].update(z for z in (r["prior_split"],r.get("legacy_v4_split")) if z)
        cs[r["label_sha"]].update(z for z in (r["prior_split"],r.get("legacy_v4_split")) if z and r["label_sha"])
    results=dict(rows=len(rr),origin=qraw,elements=sorted({e for r in rr for e in r["graph"][0]}),
        node_min=min(len(r["graph"][0]) for r in rr),node_max=max(len(r["graph"][0]) for r in rr),
        missing_bound=sum(r["label_status"]=="NO_BOUND_CIF" for r in rr),distinct_label_sha=len({r["label_sha"] for r in rr if r["label_sha"]}),
        label_parse_errors=len(errors),observed_e2_classes=len(grouped_known),unknown_e2_comparisons=len(unknown),
        raw_exact_unique=len({r["raw_sha"] for r in rr}),e2_plus_header=len(gkeys),
        groups_multiple_cif=sum(r["known_distinct_cif_bytes"]>1 for r in a),groups_geometry_repeat=sum(r["geometry_clusters"]>1 for r in a),
        shape_sites_groups=len({r["e2"] for r in b if r["kind"]=="SHAPE_OR_SITES"}),
        shape_sites_same_header_groups=len({r["e2"] for r in b if r["kind"]=="SHAPE_OR_SITES" and r["same_header"]}),
        shape_sites_same_header_test_groups=len({r["e2"] for r in b if r["kind"]=="SHAPE_OR_SITES" and r["same_header"] and grouped_known[r["e2"]]["fold"]=="test"}),
        different_geom_pairs=dict(Counter(r["kind"] for r in b)),
        structure_representatives_lower=sum(r["representatives"] for r in d),
        structure_representatives_unresolved=sum(r["unresolved"] for r in d),
        legacy_E2_cross_split=sum(len(x)>1 for x in old_cross.values()),legacy_same_bytes_cross_split=sum(len(x)>1 for x in cs.values()),
        new_folds=dict(Counter(r["fold"] for r in rr)), aligned_folds=dict(Counter(r["fold"] for r in labelled)),
        wall_s=time.perf_counter()-t,gpu_h=0)
    save(H/"data/census.json",results)
    print(results,flush=True)

if __name__=="__main__":
    main()
