"""CPU-only real-data correlations and oracle geometric identifiability diagnostics."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import math
import os
import warnings

import numpy as np
from pymatgen.core import Structure
from scipy.linalg import eigvalsh
from scipy.stats import rankdata

from edges123 import *
sys.path.insert(0,str(EXPERIMENTS/"P121_periodic_geometry_pilots/src"))
from f_alignment121 import translation_residual
from structure121 import extract, transfer

COV=("ratio_multi","distinct_labels","self_edge_count","nonself_multi")
OUT=("stage1_rms","stage1_spd","stage2_rms","stage2_spd",
     "I01_rms","I01_spd","I01_minus_noedge_rms")
BUCKETS=("1–4","5–8","9–12","13–20")

def stratum(n):
    return next(name for name,stop in zip(BUCKETS,(4,8,12,20)) if n<=stop)

def spd_distance(h,k):
    return float(np.sqrt(np.mean(np.log(eigvalsh(h@h.T,k@k.T))**2)))

def descriptor(a):
    x,y,z=a.T
    return np.column_stack((x*x,y*y,z*z,2*x*y,2*x*z,2*y*z))

def observed_rank(x):
    s=np.linalg.svd(x,compute_uv=False)
    if not len(s) or s[0]<=0:return 0
    return int((s>s[0]*1e-8).sum())

def grouped_rms(x):
    return float(np.sqrt(np.mean(np.square(x))))

def oracle_diag(job):
    g,r,src,gauge=job
    out=dict(id=r["id"],e2=g["group"],fold=g["fold"])
    try:
        q=Graph.from_edges(g["symbols"],g["raw_edges"])
        valid=effective(g["raw_edges"])
        h0=np.asarray(r["H0"]);f0=np.asarray(r["F0"])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            frozen=Structure.from_str(src["ref_cif"],fmt="cif",primitive=False)
            gref=extract(frozen)
        proof=equivalent(gref,q,candidate_cap=20000,map_cap=3000)
        if proof.verdict!="EQUAL":raise ValueError("P122 label rebind returned "+proof.verdict)
        yr,hr=transfer(frozen.frac_coords,frozen.lattice.matrix,gref,q,proof)
        hy=np.asarray(r["HY"])
        if float(abs(hr@hr.T-hy@hy.T).max())>1e-8:
            raise ValueError("reference chart differs from P122")
        # P122 column Y uses wrapped relative errors. Never apply raw T directly to that stored Y.
        dyy=translation_residual(yr-np.asarray(r["Y"]))
        if abs(dyy).max()>1e-8:raise ValueError("P122 periodic reference coordinates did not rebind")
        fr=f0-np.asarray(gauge,dtype=float)
        disp=lambda f:np.asarray([f[j]-f[i]+np.asarray(t) for i,j,t in valid])
        ref_d=disp(yr);init_d=disp(fr);unswitched=disp(f0)
        lengths=np.linalg.norm(ref_d@hr,axis=1)
        shiftper=np.linalg.norm(unswitched@h0,axis=1)-np.linalg.norm(init_d@h0,axis=1)
        bundles=defaultdict(list)
        for k,(i,j,_) in enumerate(valid):bundles[(i,j)].append(k)
        ii=list(bundles.values())
        singleton=[int(k[0]) for k in ii]
        span=[float(np.ptp(lengths[b])) for b in ii if len(b)>1]
        target=np.square(lengths)
        gram=[hr@hr.T,h0@h0.T]
        vec=lambda g:np.array([g[0,0],g[1,1],g[2,2],g[0,1],g[0,2],g[1,2]])
        for label,dx in (("oracle_ref",ref_d),("stage1",init_d)):
            xx=descriptor(dx)
            yy=np.array([target[b].mean() for b in ii])
            ma={"B2_representative":(xx[singleton],target[singleton]),
                "B3_mean_equation":(np.array([xx[b].mean(0) for b in ii]),yy),
                "B3_centroid_only":(descriptor(np.array([dx[b].mean(0) for b in ii])),yy),
                "B4_all":(xx,target)}
            for tag,(mat,tar) in ma.items():
                rank=observed_rank(mat)
                out[f"{label}_{tag}_rank"]=rank
                # Keep the prior part in the nullspace; avoid interpreting an unstable or indefinite result.
                x0=vec(gram[1]);corr=np.linalg.lstsq(mat,tar-mat@x0,rcond=1e-8)[0]
                x=x0+corr
                G=np.array([[x[0],x[3],x[4]],[x[3],x[1],x[5]],[x[4],x[5],x[2]]])
                lam=eigvalsh(G)
                ok=bool(np.all(lam>1e-8))
                out[f"{label}_{tag}_spd_valid"]=ok
                out[f"{label}_{tag}_spd_error"]=float(np.sqrt(np.mean(np.log(eigvalsh(G,gram[0]))**2))) if ok else None
        out.update(status="OK",n_edges=len(valid),bundle_multi=len(span),
            max_bundle_range_A=max(span,default=None),mean_bundle_range_A=float(np.mean(span)) if span else None,
            bundles_range_gt_005=sum(s>.05 for s in span),bundles_range_positive=sum(s>1e-8 for s in span),
            unswitched_length_delta_max_A=float(abs(shiftper).max()),
            unswitched_length_affected=int((abs(shiftper)>1e-6).sum()))
        return out
    except (ValueError,TypeError,IndexError,RuntimeError,KeyError,ArithmeticError,np.linalg.LinAlgError) as error:
        return out|dict(status="ERROR",reason=repr(error))

def coeff(a,b,group=None):
    a=rankdata(a);b=rankdata(b)
    if group is not None:
        for t in np.unique(group):
            mask=group==t
            a[mask]-=a[mask].mean();b[mask]-=b[mask].mean()
    else:a-=a.mean();b-=b.mean()
    div=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.dot(a,b)/div) if div>0 else None

def analyze(rows,cov,out,adjust=False,boot=2000):
    pool=[r for r in rows if r.get(out) is not None]
    grouped=defaultdict(list)
    for j,r in enumerate(pool):grouped[r["e2"]].append(j)
    n=n_group=len(grouped)
    if n_group<3:
        return dict(n=len(pool),n_E2=n_group,rho=None,CI=None,valid_resamples=0)
    a=np.asarray([r[cov] for r in pool]);b=np.asarray([r[out] for r in pool])
    v=np.asarray([r["stratum"] for r in pool]);groups=list(grouped.values())
    pos=coeff(a,b,v if adjust else None)
    rng=np.random.default_rng(12304)
    ci=[]
    if n>=8 and pos is not None:
        samples=rng.integers(n,size=(boot,n))
        for ind in samples:
            j=np.asarray([k for l in ind for k in groups[l]],dtype=int)
            m=coeff(a[j],b[j],v[j] if adjust else None)
            if m is not None:ci.append(m)
    return dict(n=len(pool),n_E2=n_group,rho=pos,CI=np.quantile(ci,[.025,.975]).tolist() if len(ci)>=boot//2 else None,
                valid_resamples=len(ci))

def main():
    start=time.perf_counter()
    chart=json.loads((ROOT/"data/engineering.json").read_text())["p6_chart_check"]
    if chart["success"]!=chart["n"] or chart["max_with_switch"]>1e-8:
        raise SystemExit("native tree chart failed receipt")
    gs={r["id"]:r for r in jsonl(ROOT/"data/i01_index.jsonl")}
    a={r["id"]:r for r in jsonl(AMFR/"cohort.jsonl")}
    aligned=jsonl(I01/"data/aligned.jsonl")
    t=defaultdict(dict)
    gauges=json.loads((ROOT/"data/native_tree_gauges.json").read_text())
    for x in records(I01/"data/train_001/metrics.csv"):
        if x["status"]=="OK":t[x["id"]][x["arm"]]=x
    components=[]
    jobs=[]
    for r in aligned:
        gid=r["id"];src=gs[gid];e=src["count"]
        jobs.append((src,r,a[gid],gauges[gid]))
        base=dict(id=gid,fold=src["fold"],e2=src["group"],crystal_system=src["system"],nodes=e["nodes"],
             stratum=stratum(e["nodes"]),raw_edge_count=e["raw_edges"],max_mult=e["max_mult"],
             ratio_multi=e["multi_pairs"]/e["pairs"],distinct_labels=e["distinct_labels"],
             self_edge_count=e["self_images"],nonself_multi=e["multi_nonself_pairs"])
        for s,k in (("stage1",0),("stage2",1)):
            f=np.asarray(r[f"F{k}"]);h=np.asarray(r[f"H{k}"]);hy=np.asarray(r["HY"])
            base[s+"_rms"]=grouped_rms(translation_residual(f-np.asarray(r["Y"])))
            base[s+"_spd"]=spd_distance(h,hy)
        if gid in t and "T_residual" in t[gid]:
            d=t[gid]
            base["I01_rms"]=float(d["T_residual"]["fractional_rms"])
            base["I01_spd"]=float(d["T_residual"]["cell_metric"])
            base["I01_minus_noedge_rms"]=base["I01_rms"]-float(d["T_residual_no_edge"]["fractional_rms"])
            assert abs(float(d["Native_stage1"]["fractional_rms"])-base["stage1_rms"])<1e-12
        components.append(base)
    emit(ROOT/"data/geometry_error_pairs.csv",components)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("P123_WORKERS","8"))) as ex:
        ranks=list(ex.map(oracle_diag,jobs,chunksize=3))
    emit(ROOT/"data/geometric_information.csv",ranks)
    good=[x for x in ranks if x["status"]=="OK"]
    if not good:
        raise SystemExit("no admitted geometric diagnostics, inspect geometric_information.csv")
    def summary(fo):
        rows=[x for x in good if fo=="all" or x["fold"]==fo]
        normalized=dict(n=len(rows),expected=sum(fo=="all" or r["fold"]==fo for r in components),max_shift_delta=max(x["unswitched_length_delta_max_A"] for x in rows),
             cases_shifted_lengths=sum(x["unswitched_length_affected"]>0 for x in rows),shifted_edges=sum(x["unswitched_length_affected"] for x in rows),
             length_affected_gt005=sum(x["bundles_range_gt_005"] for x in rows),bundles=sum(x["bundle_multi"] for x in rows))
        for k in ("oracle_ref","stage1"):
            each={}
            for a in ("B2_representative","B3_mean_equation","B3_centroid_only","B4_all"):
                rk=k+"_"+a+"_rank";ok=k+"_"+a+"_spd_valid";er=k+"_"+a+"_spd_error"
                vals=[x[er] for x in rows if x[ok]]
                diff=sum(x[k+"_B4_all_rank"]>x[rk] for x in rows)
                each[a]=dict(mean_rank=float(np.mean([x[rk] for x in rows])),full_rank=sum(x[rk]==6 for x in rows),
                     B4_strictly_more_rank=diff,spd_valid=len(vals),median_spd_error=float(np.median(vals)) if vals else None)
            normalized[k]=each
        return normalized
    ss={fo:summary(fo) for fo in ("all","train","validation","test")}
    tables=[]
    # Non-primary folds and individual node bins are diagnostics rather than additional gates.
    for fold_ in ("all","train","validation","test"):
        picked=[r for r in components if fold_=="all" or r["fold"]==fold_]
        for v in COV:
            for o in OUT:
                if o.startswith("I01") and fold_!="test":continue
                for level in ("unadjusted","adjust_nodes"):
                    result=analyze(picked,v,o,adjust=level=="adjust_nodes")
                    tables.append(dict(fold=fold_,covariate=v,outcome=o,level=level,**result))
    for band in BUCKETS:
        picked=[r for r in components if r["stratum"]==band and r["fold"]=="test"]
        for v in ("ratio_multi","distinct_labels"):
            for o in ("stage1_rms","stage1_spd","I01_rms","I01_spd"):
                result=analyze(picked,v,o)
                tables.append(dict(fold="test",covariate=v,outcome=o,level=band,**result))
    emit(ROOT/"data/geometry_association.csv",tables)
    primary=[r for r in tables if r["fold"]=="test" and r["covariate"] in ("ratio_multi","distinct_labels") and r["outcome"] in
        ("I01_rms","I01_spd","I01_minus_noedge_rms") and r["level"] in ("adjust_nodes","unadjusted")]
    significant=[r for r in primary if r["outcome"] in ("I01_rms","I01_spd") and r["level"]=="adjust_nodes" and
            r["CI"] and abs(r["rho"])>=.20 and (r["CI"][0]>0 or r["CI"][1]<0)]
    save(ROOT/"data/geometry_summary.json",dict(gpu_h=0,wall_s=time.perf_counter()-start,rank=ss,primary=primary,
          failure_count=len(ranks)-len(good),association_gate_signals=significant,association_rows=len(tables)))
    print(json.dumps(dict(primary=primary,samples=len(good),possible_signal=significant),ensure_ascii=False),flush=True)
if __name__=="__main__":
    main()
