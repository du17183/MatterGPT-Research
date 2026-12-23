"""Signed periodic records, exact cycle subgroups, and bounded-chart feasibility."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import combinations,product
from math import gcd,ceil
from time import perf_counter
from gzip import GzipFile
from io import TextIOWrapper
import numpy as np
from sympy import Matrix
from sympy.matrices.normalforms import hermite_normal_form,smith_normal_form
from sympy.polys.domains import ZZ
from core179 import *
from periodic166 import parse,Graph,equivalent
from codecs153 import C2,TOKENS,WINDOW
from mask30 import Masks,Prefix

W=PHASE[175]
ZERO=(0,0,0)
RAW_LABELS=tuple(product(range(-1,2),repeat=3))

def add(x,y):
    return tuple(u+v for u,v in zip(x,y,strict=True))

def sub(x,y):
    return tuple(u-v for u,v in zip(x,y,strict=True))

def neg(x):
    return tuple(-v for v in x)

def signed_records(edges):
    # Mirrors of self-loops retain the exact signed native record.
    return tuple(sorted({(u,v,t) if u<=v else (v,u,neg(t)) for u,v,t in edges}))

def switch(edges,phi):
    return tuple((u,v,add(t,sub(phi[u],phi[v]))) for u,v,t in edges)

def forest(n,edges,probe=None):
    links=[[] for _ in range(n)]
    for k,(u,v,t) in enumerate(edges):
        if u==v:
            continue
        links[u].append((v,t,k))
        links[v].append((u,neg(t),k))
    p=[None]*n
    comp=[-1]*n
    chosen=set()
    for j in range(n):
        if p[j] is not None:
            continue
        p[j]=ZERO
        comp[j]=j
        q=[j]
        for u in q:
            for v,t,k in links[u]:
                if p[v] is None:
                    p[v]=add(p[u],t)
                    comp[v]=j
                    chosen.add(k)
                    q.append(v)
    return p,comp,chosen

def forest_form(n,edges):
    p,c,tree=forest(n,edges)
    h=switch(edges,p)
    winds=defaultdict(list)
    for k,(u,v,t) in enumerate(h):
        assert c[u]==c[v]
        if k in tree:
            assert t==ZERO
        else:
            winds[c[u]].append(t)
    return h,c,winds

@lru_cache(maxsize=16000)
def subgroup(v):
    vals=tuple(sorted(set(x for x in v if any(x))))
    if not vals:
        return (),()
    h=hermite_normal_form(Matrix(vals).T)
    cols=tuple(tuple(int(q) for q in h[:,j]) for j in range(h.cols))
    i1=gcd(*(x for a in cols for x in a))
    a2=[]
    for a,b in combinations(cols,2):
        a2.extend(a[i]*b[j]-a[j]*b[i] for i,j in combinations(range(3),2))
    if len(cols)==1:
        return cols,(i1,)
    i2=gcd(*a2)
    if len(cols)==2:
        return cols,(i1,i2//i1)
    a,b,c=cols
    i3=abs(a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0]))
    return cols,(i1,i2//i1,i3//i2)

def formula(atoms):
    c=Counter(atoms)
    den=gcd(*c.values())
    return tuple(sorted((k,v//den) for k,v in c.items()))

def text_label(t):
    if any(k not in (-1,0,1) for k in t):
        raise ValueError("outside native chart")
    return "".join("-o+"[j+1] for j in t)

def as_words(header,s,e):
    return [*header,*s,*[tok for u,v,t in e for tok in (str(u),str(v),text_label(t))]]

def c2(s):
    z=Prefix(C2)
    m=Masks(C2)
    seq=[*s,"<"]
    if len(seq)>WINDOW:
        return False
    for i,w in enumerate(seq):
        if w not in C2.stoi or C2.stoi[w] not in m.allowed_ids(z,WINDOW-i):
            return False
        z.append(w)
    return z.phase=="ended"

def chart(n,edges,h=1):
    """Difference constraints with integer weights in each lattice dimension."""
    dim=[]
    count=0
    for k in range(3):
        d=[0]*n
        for sweep in range(n):
            change=False
            for u,v,t in edges:
                p=d[v]+h-t[k]
                if p<d[u]:
                    d[u]=p
                    change=True
                p=d[u]+h+t[k]
                if p<d[v]:
                    d[v]=p
                    change=True
                count+=2
            if not change:
                break
        else:
            return None,count
        dim.append(d)
    return tuple(zip(*dim)),count

def native_view(s,rows):
    raw=" ".join(as_words((),s,rows))
    C2.parser.from_SLICES(raw,strategy=4,fix_duplicate_edge=True)
    ivp=tuple((int(u),int(v),tuple(map(int,t))) for (u,v),t in zip(C2.parser.edge_indices,C2.parser.to_jimages,strict=True))
    assert ivp==signed_records(rows)
    return ivp

def read_corpus():
    p=prior(147)
    src=checked(p,"data/codec_rows.jsonl.gz")
    with gzip.open(src,"rt") as f:
        rows=[json.loads(line) for line in f]
    assert len(rows)==24324
    return src,rows

def audit():
    src,rows=read_corpus()
    out=[]
    composition=defaultdict(set)
    ck=defaultdict(set)
    native_count=Counter()
    rank=Counter()
    snf=Counter()
    stats=Counter()
    labels=Counter()
    tree_labels=Counter()
    identities=[]
    dst=DATA/"Certified_Gain_Graphs.jsonl.gz"
    with dst.open("xb") as buf, GzipFile(fileobj=buf,mode="wb",mtime=0) as gz, TextIOWrapper(gz,encoding="utf-8") as file:
        for index,row in enumerate(rows):
            h,s,e,_=parse([TOKENS[i] for i in row["tokens"]])
            assert len(e)==row["edges"] and len(s)<=len(C2.indices)
            assert [C2.stoi[x] for x in as_words(h,s,e)+["<"]]==row["tokens"]
            ne=signed_records(e)
            f,cs,wind=forest_form(len(s),ne)
            items=tuple(sorted({x for a in wind.values() for x in a}))
            lattice,invars=subgroup(items)
            comp_lattices=[]
            for i in sorted(set(cs)):
                cols,factors=subgroup(tuple(sorted(set(wind[i]))))
                comp_lattices.append(dict(root=i,rank=len(cols),hnf=cols,snf=factors))
            fr=formula(s)
            comp=tuple(sorted((x.split(":")[0],int(x.split(":")[-1])) for x in row["comp"].split()))
            assert formula([x for z,m in comp for x in [z]*m])==fr
            composition[fr].add(row["split"])
            ck[row["cif_sha"]].add(row["split"])
            if index%128==0:
                assert ne==native_view(s,e)
                native_count["sampled_native"]+=1
            bn=Counter((min(u,v),max(u,v)) for u,v,t in e)
            by=Counter((u,v) for u,v,t in ne)
            pairs=sum(k>1 for k in by.values())
            rpairs=sum(k>1 for k in bn.values())
            ph=Graph.from_edges(s,e)
            loopfold=len(ne)-len(ph.edges)
            assert loopfold==sum((u,u,neg(t)) in set(ne) and t<neg(t) for u,v,t in ne if u==v)
            n=len(s)
            # Native signed self images occupy all 27 labels; no atomic wrapping applied.
            ap=27*n*(n+1)//2
            if index%128==0:
                assert len({(u,v,t) for u,v,t in ne})==len(ne)
            stats["raw_edges"]+=len(e)
            stats["records"]+=len(ne)
            stats["raw_multiedge_cases"]+=bool(rpairs)
            stats["distinct_multi_cases"]+=bool(pairs)
            stats["self_cases"]+=any(u==v for u,v,t in ne)
            stats["exact_duplicate_raw_events"]+=len(e)-len(ne)
            stats["graphs_with_raw_duplicate"]+=len(e)>len(ne)
            stats["opposite_self_pairs"]+=loopfold
            stats["graphs_with_opposite_self_pair"]+=loopfold>0
            stats["zero_self_loops"]+=sum(u==v and t==ZERO for u,v,t in ne)
            stats["tree_chart_OOV_graphs"]+=any(any(abs(x)>1 for x in t) for u,v,t in f)
            stats["tree_chart_OOV_edges"]+=sum(any(abs(x)>1 for x in t) for u,v,t in f)
            stats["connected_graphs"]+=len(set(cs))==1
            labels.update(t for u,v,t in ne)
            tree_labels.update(t for u,v,t in f)
            rank[row["split"],len(lattice),max(z["rank"] for z in comp_lattices)]+=1
            snf[row["split"],invars]+=1
            out.append(dict(id=row["id"],split=row["split"],composition=row["comp"],nodes=n,raw_edges=len(e),
                native_signed_edges=len(ne),multi=rneq(pairs),raw_multi=rneq(rpairs),parallel_pairs=pairs,
                self_images=sum(u==v for u,v,t in ne),opposite_loop_folds=loopfold,cycle_count=len(e)-n+len(set(cs)),
                native_cycle_count=len(ne)-n+len(set(cs)),components=len(set(cs)),rank=len(lattice),
                max_component_rank=max(q["rank"] for q in comp_lattices),snf=";".join(map(str,invars)),
                subgroup=str(lattice),zero_chart_slices_outside=sum(any(abs(x)>1 for x in t) for u,v,t in f),
                pair_tensor_bits=ap,density=len(ne)/ap))
            payload=dict(id=row["id"],material=row["material"],split=row["split"],composition=row["comp"],
                CIF_sha=row["cif_sha"],source_seq_sha=row["seq_sha"],tuple_sha=stable((h,s,e)),header=h,atoms=s,
                raw_edges=e,native_edges=ne,wind_HNF=lattice,SNF=invars,component_lattices=comp_lattices)
            file.write(json.dumps(payload,separators=(",",":"),allow_nan=False)+"\n")
            if index and index%4096==0:
                print(index,stats["tree_chart_OOV_graphs"],flush=True)
    assert len({r["id"] for r in out})==len(out)
    leaks=sum(len(x)>1 for x in composition.values())
    cif_leaks=sum(len(x)>1 for x in ck.values())
    table(W/"P175_Per_Structure_Manifest.csv",out)
    table(W/"P175_Periodic_Rank_Distribution.csv",[dict(split=a,combined_rank=b,max_component_rank=c,count=x)
       for (a,b,c),x in sorted(rank.items())])
    table(W/"P175_SNF_Distribution.csv",[dict(split=a,invariants=str(b),n=x) for (a,b),x in sorted(snf.items())])
    table(W/"P175_Label_Histogram.csv",[dict(label=str(t),native=labels[t],forest=tree_labels[t]) for t in sorted(set(labels)|set(tree_labels))])
    table(W/"P175_Representation_Sizing.csv",[dict(field=k,min=float(min(v)),median=float(np.median(v)),p95=float(np.quantile(v,.95)),max=float(max(v)))
       for k in ("nodes","raw_edges","native_signed_edges","components","native_cycle_count","pair_tensor_bits","density")
       for v in ([r[k] for r in out],)])
    save(DATA/"audit.json",dict(source=str(src),source_sha=sha(src),encoded_sha=sha(dst),rows=len(out),
         composition_count=len(composition),formula_leaks=leaks,cif_sha_leaks=cif_leaks,split_hist=Counter(r["split"] for r in out),
         rank_hist=dict(Counter(r["rank"] for r in out)),component_rank_hist=dict(Counter(r["max_component_rank"] for r in out)),
         counts=stats,raw_labels=len(labels),tree_labels=len(tree_labels),tree_max=max(abs(x) for q in tree_labels for x in q),
         native_parser_samples=native_count["sampled_native"],frozen_composition_coverage="no seen composition cross-fold"))

def rneq(n):
    return int(n>0)

def tests():
    raw=checked(prior(124),"data/gauge_records.jsonl.gz")
    with gzip.open(raw,"rt") as f:
        examples=[json.loads(line) for line in f]
    assert len(examples)==48
    rng=np.random.default_rng(175040)
    mats=(np.array([[1,1,0],[0,1,1],[0,0,1]],int),np.array([[0,1,0],[1,0,0],[0,0,1]],int),
          np.array([[1,0,0],[1,1,0],[-1,1,1]],int))
    srows=[]
    crows=[]
    native_neg=[]
    for r in examples:
        h,s,e,_=parse(r["raw"])
        ne=signed_records(e)
        old=signed_records((u,v,tuple(t)) for u,v,t in r["native_rows"])
        assert ne==old and ne==native_view(s,e)
        base,cs,wind=forest_form(len(s),ne)
        v=tuple(sorted(set(q for arr in wind.values() for q in arr)))
        b,snf=subgroup(v)
        hh=r["cycle_lattice_HNF"]
        assert b==tuple(tuple(a) for a in zip(*hh))
        ng=np.asarray(r["native_cycle_basis"], dtype=int)
        t=np.array([e[2] for e in ne])
        assert (ng@t).tolist()==r["native_winding"]
        for k in range(4):
            phi=rng.integers(-3,4,size=(len(s),3))
            p=tuple(map(tuple,phi.tolist()))
            transformed=switch(ne,p)
            assert native_orientation_inverse(transformed)==switch(native_orientation_inverse(ne),p)
            assert forest_form(len(s),transformed)[0]==base
            assert (EMAIL_REDACTED([e[2] for e in transformed])).tolist()==r["native_winding"]
            ff=np.array(r["F_raw_chart"])
            H=np.array(r["H"])
            cart0=np.asarray([(ff[j]+t0-ff[i])@H for i,j,t0 in ne])
            cart1=np.asarray([(ff[j]+phi[j]+t0-ff[i]-phi[i])@H for i,j,t0 in transformed])
            maxe=float(np.max(np.abs(cart0-cart1)))
            assert maxe<1e-8
            u=mats[k%3]
            changed=tuple((i,j,tuple(map(int,np.array(a)@u))) for i,j,a in ne)
            _,_,cw=forest_form(len(s),changed)
            _,bs=subgroup(tuple(sorted(set(w for x in cw.values() for w in x))))
            assert bs==snf and abs(round(np.linalg.det(u)))==1
            srows.append(dict(id=r["id"],transform=k,gauge_same_cartesian=maxe,tree_orbit_equal=True,
                       raw_out_of_vocabulary=sum(t not in RAW_LABELS for i,j,t in transformed),GL_preserves_snf=True))
        M=Matrix(b).T
        sm=smith_normal_form(M,domain=ZZ)
        assert tuple(abs(int(sm[i,i])) for i in range(len(b)))==snf
        crows.append(dict(id=r["id"],cycle_rows=len(ng),rank=len(b),snf=str(snf),matches_P124_HNF=True,
                          matches_native_cycle_matrix=True,components=len(set(cs))))
    table(W/"P175_Gauge_Transformation_Results.csv",srows)
    table(W/"P175_Cycle_Gain_Invariants.csv",crows)
    for n,e,want in [(1,[(0,0,(2,0,0))],True),(1,[(0,0,(1,0,0))],False),
         (2,[(0,1,(0,0,0)),(0,1,(3,0,0))],True)]:
        p,ops=chart(n,e)
        assert (p is None)==want
    save(DATA/"gauge_tests.json",dict(cases=len(examples),gauge_trials=len(srows),cycle_cases=len(crows),
        max_cart=max(z["gauge_same_cartesian"] for z in srows),
        total_out_of_vocab=sum(x["raw_out_of_vocabulary"] for x in srows),
        max_rank=max(r["rank"] for r in crows)))

def native_orientation_inverse(edges):
    return tuple((j,i,neg(t)) for i,j,t in edges)

def projection():
    corpus=read_corpus()[1]
    val=sorted((r for r in corpus if r["split"]=="Validation"),key=lambda a:stable(("P176 terminal char lift",a["id"])))[:256]
    sources=[(r["id"],parse([TOKENS[i] for i in r["tokens"]]),"Val256") for r in val]
    pa=checked(prior(124),"data/gauge_records.jsonl.gz")
    with gzip.open(pa,"rt") as f:
        sources.extend((z["id"],parse(z["raw"]),"P124_48") for z in map(json.loads,f))
    results=[]
    for key,(h,s,e,_),cohort in sources:
        old=signed_records(e)
        gx,cs,winds=forest_form(len(s),old)
        t=perf_counter()
        p,cost=chart(len(s),gx)
        sec=perf_counter()-t
        assert p is not None
        new=switch(gx,p)
        assert all(v in RAW_LABELS for _,_,v in new)
        assert forest_form(len(s),new)[0]==gx and len(set(new))==len(old)
        assert native_view(s,new)==signed_records(new)
        aa=as_words(h,s,new)
        n=c2(aa)
        assert n
        a=C2.native(" ".join(as_words(h,s,e)))
        b=C2.native(" ".join(aa))
        results.append(dict(id=key,cohort=cohort,atoms=len(s),edges=len(new),vars=3*len(s),
                    inequalities=6*len(new),relaxations=cost,elapsed_s=sec,trivial_feature_bounded=all(t in RAW_LABELS for i,j,t in gx),
                    original_native=a,projected_native=b,C2=n,gauge_equivalence_exact=True,
                    change_signed_labels=sum(a[2]!=b[2] for a,b in zip(old,new,strict=True)),integer_chart_gap=0,timeout=False))
    table(PHASE[176]/"P176_Bounded_Chart_Projection.csv",results)
    save(DATA/"chart.json",dict(rows=len(results),elapsed_s=sum(q["elapsed_s"] for q in results),
        median_ms=float(np.median([q["elapsed_s"] for q in results])*1000),
        p95_ms=float(np.quantile([q["elapsed_s"] for q in results],.95)*1000),
        counts={scope:{field:sum(v[field] for v in results if v["cohort"]==scope)
                  for field in ("original_native","projected_native","C2","trivial_feature_bounded")}
                  for scope in ("Val256","P124_48")},chart_dependence=sum(x["original_native"]!=x["projected_native"] for x in results)))
if __name__=="__main__":
    cpu()
    {"audit":audit,"tests":tests,"projection":projection}[sys.argv[1]]()
