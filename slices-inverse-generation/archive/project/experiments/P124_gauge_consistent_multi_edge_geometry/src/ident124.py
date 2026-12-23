"""Fixed-cell observability and anchored joint crystal-distance rigidity."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import warnings

import networkx as nx
from scipy.linalg import qr
from pymatgen.core import Lattice
from common124 import *
from gauge124 import tree_build, TOL

ARMS=("R0_endpoint","R1_count_weighted","R2_mean_vector","R2_upper_pairmean","R3_full")

def design(a):
    x,y,z=a.T
    return np.column_stack((x*x,y*y,z*z,2*x*y,2*x*z,2*y*z))

def metric_vec(M):
    return np.array([M[0,0],M[1,1],M[2,2],M[0,1],M[0,2],M[1,2]])

def unvec(x):
    a,b,c,y,z,v=x
    return np.array([[a,y,z],[y,b,v],[z,v,c]])

def groups(e):
    out=defaultdict(list)
    for k,(i,j) in enumerate(e):out[i,j].append(k)
    ei=np.asarray(list(out),dtype=int).reshape(-1,2)
    return ei,list(out.values())

def nearest(f,h,ij):
    lattice=Lattice(h)
    result=[]
    for i,j in ij:
        _,t=lattice.get_distance_and_image(f[i],f[j])
        result.append(f[j]-f[i]+t)
    return np.asarray(result,dtype=float).reshape(-1,3)

def joint_jac(e,v,G,n):
    d=2*(v@G)
    out=np.zeros((len(e),3*n+6))
    out[:,-6:]=design(v)
    for k,(i,j) in enumerate(e):
        out[k,i*3:i*3+3]-=d[k]
        out[k,j*3:j*3+3]+=d[k]
    return out

def matrix_receipt(x):
    u,s,vt=np.linalg.svd(x,full_matrices=True)
    level=s[0]*1e-8 if len(s) and s[0]>0 else 1e-8
    n=int((s>level).sum())
    q,rr,p=qr(x,pivoting=True,mode="economic")
    r=int((abs(np.diag(rr))>level).sum())
    null=vt[n:,:]
    residual=float(np.max(abs(x@null.T),initial=0.))
    return dict(rows=x.shape[0],variables=x.shape[1],rank=n,qr_rank=r,nullity=x.shape[1]-n,
       leading_sv=float(s[0]) if len(s) else None,min_nonzero_sv=float(s[n-1]) if n else None,
       condition_nonzero=float(s[0]/s[n-1]) if n else None,null_residual=residual),s

def batches(f,h,e,t):
    G=spd(h)
    v=geom(f,e,t)
    ij,b=groups(e);mv=np.array([v[g].mean(0) for g in b])
    vv=nearest(f,h,ij)
    n=len(f)
    A=design(v);J=joint_jac(e,v,G,n)
    A0=design(vv);J0=joint_jac(ij,vv,G,n)
    counts=np.array([len(g) for g in b],float)[:,None]**.5
    hierarchy={"R0_endpoint":(A0,J0),"R1_count_weighted":(A0*counts,J0*counts),
       "R2_mean_vector":(design(mv),joint_jac(ij,mv,G,n)),
       "R2_upper_pairmean":(np.array([A[g].mean(0) for g in b]),np.array([J[g].mean(0) for g in b])),
       "R3_full":(A,J)}
    components=nx.connected_components(tree_build(e,n,range(len(e))))
    anchor=sorted(min(c) for c in components)
    free=[j for j in range(3*n+6) if j//3 not in anchor]
    gauge=sorted(set(range(3*n+6))-set(free))
    transverse=np.zeros((3*n+6,3))
    for i in range(n):transverse[i*3:i*3+3]=np.eye(3)
    err=float(np.max(abs(J@transverse),initial=0.))
    for k,(a,j) in hierarchy.items():hierarchy[k]=(a,j[:,free])
    return hierarchy, err, anchor, v

def category(x,bounds,labels):
    for lim,tag in zip(bounds,labels,strict=True):
        if x<=lim:return tag
    raise ValueError(x)

def handle(job):
    s,i,r,g=job
    mid=r["id"];e,t=split_edges([(a,b,tuple(n)) for a,b,n in s["normalized"]])
    q=Graph.from_edges(r["symbols"],s["normalized"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fy,hy,_=reference_chart(i,r,q)
    p123=g["count"]; sy=len(r["symbols"])
    whole=dict(id=mid,fold=r["fold"],e2=s["group"],nodes=sy,n_edges=len(e),
          parallel_ratio=p123["multi_pairs"]/p123["pairs"],wind_rank=s["wind_rank"],cycle_dim=s["cycle_dim"],
          node_bin=category(sy,(4,8,12,20),("1–4","5–8","9–12","13–20")),
          edge_bin=category(len(e),(20,40,200),("≤20","21–40",">40")),
          cycle_bin=category(s["cycle_dim"],(10,30,200),("≤10","11–30",">30")),
          multi_bin=category(p123["multi_pairs"]/p123["pairs"],(0,.25,.5,1),("0","(0,.25]","(.25,.5]",">.5")))
    results=[];singular=[]
    for src,f,h in (("stage1",np.asarray(s["Fraw"]),np.array(r["H0"])),("oracle_ref",fy,hy)):
        a,dis,anch,v=batches(f,h,e,t)
        rng=np.random.default_rng(int(digest(mid+src)[:8],16))
        df=rng.normal(size=f.shape)*.1;dg=rng.normal(size=6)*.1
        eps=1e-6;G=spd(h)
        def energy(o):
            dx=geom(f+o*eps*df,e,t)
            return np.einsum("ni,ij,nj->n",dx,G+o*eps*unvec(dg),dx)
        diff=(energy(1)-energy(-1))/(2*eps)
        jv=joint_jac(e,v,G,sy) @ np.r_[df.ravel(),dg]
        fd=float(np.linalg.norm(jv-diff)/max(1.,np.linalg.norm(diff)))
        if fd>1e-6 or dis>1e-10:
            raise ValueError(f"joint Jacobian CPU equality failed: {mid}: {fd} {dis}")
        meta=whole|dict(coord_source=src,root_nodes=anch,fixed_translation_DOF=3*len(anch),
                     translation_null_max=dis,Jacobian_fd_relative=fd)
        for rep,(fixed,joint) in a.items():
            for name,x in (("fixed_cell",fixed),("joint",joint)):
                rec,spec=matrix_receipt(x)
                row=meta|dict(representation=rep,system=name)|rec
                results.append(row)
                singular.append({k:row[k] for k in ("id","fold","coord_source","representation","system","rank","qr_rank",
                     "n_edges","nodes","wind_rank","cycle_dim")}|dict(singular_values=spec.tolist(),
                     truncated_threshold=float(spec[0]*1e-8) if len(spec) else None))
    return results,singular

def grouped_ci(yy,stats):
    groups=defaultdict(list)
    for row,flag in zip(yy,stats,strict=True):groups[row["e2"]].append(int(flag))
    if len(groups)<8:return None
    sums=np.array([sum(v) for v in groups.values()]); sizes=np.array([len(v) for v in groups.values()])
    rng=np.random.default_rng(12403)
    xx=rng.integers(len(groups),size=(4000,len(groups)))
    return np.quantile(sums[xx].sum(axis=1)/sizes[xx].sum(axis=1),[.025,.975]).tolist()

def main():
    start=time.perf_counter()
    assert load(ROOT/"data/A_receipt.json")["pass_gate"]
    x={r["id"]:r for r in journal(ROOT/"data/R3_495_edges.jsonl.gz")}
    raw={r["id"]:r for r in journal(AMFR/"cohort.jsonl")}
    ports={r["id"]:r for r in journal(P123/"data/i01_index.jsonl")}
    rows=journal(I01/"data/aligned.jsonl")
    tasks=[(x[r["id"]],raw[r["id"]],r,ports[r["id"]]) for r in rows]
    results=[];spec=[]
    with ProcessPoolExecutor(max_workers=6) as exec:
        for p,q in exec.map(handle,tasks,chunksize=3):results.extend(p);spec.extend(q)
    emit(ROOT/"P124_Jacobian_Rank_Analysis.csv",results)
    emit(ROOT/"P124_Singular_Value_Analysis.csv",spec)
    mykey=lambda r:(r["id"],r["coord_source"],r["system"],r["representation"])
    index={mykey(r):r for r in results}
    summary=[]
    for src in ("stage1","oracle_ref"):
        for sy in ("fixed_cell","joint"):
            for split in ("all","test"):
                for field in ("all","node_bin","edge_bin","multi_bin","wind_rank","cycle_bin"):
                    cells=defaultdict(list)
                    for r in results:
                        if r["representation"]=="R3_full" and r["coord_source"]==src and r["system"]==sy and (
                           split=="all" or r["fold"]==split):
                            cells[str(r[field]) if field!="all" else "all"].append(r)
                    for stratum,rr in sorted(cells.items()):
                        for rep in ARMS[:-1]:
                            base=[index[(r["id"],src,sy,rep)] for r in rr]
                            x=[r["rank"]>b["rank"] for r,b in zip(rr,base,strict=True)]
                            summary.append(dict(coord_source=src,system=sy,fold=split,level=field,stratum=stratum,
                               baseline=rep,n=len(rr),gain=sum(x),equal=sum(r["rank"]==b["rank"] for r,b in zip(rr,base,strict=True)),
                               lower=sum(r["rank"]<b["rank"] for r,b in zip(rr,base,strict=True)),
                               rank_full_mean=float(np.mean([r["rank"] for r in rr])),
                               rank_base_mean=float(np.mean([b["rank"] for b in base])),ci=grouped_ci(rr,x)))
    emit(ROOT/"data/identifiability_strata.csv",summary)
    target=[r for r in summary if r["coord_source"]=="stage1" and r["system"]=="fixed_cell" and r["fold"]=="test"
            and r["level"]=="all" and r["baseline"]=="R2_upper_pairmean"][0]
    assert target["gain"]==57 and target["n"]==105
    save(ROOT/"data/C_receipt.json",dict(n=len(rows),ranks=len(results),target_replication=target,
          qr_disagree=sum(r["rank"]!=r["qr_rank"] for r in results),max_fd=max(r["Jacobian_fd_relative"] for r in results),
          max_translation_null=max(r["translation_null_max"] for r in results),wall_s=time.perf_counter()-start,gpu_h=0))
    print("P124 C",target,flush=True)
if __name__=="__main__":main()
