"""P356 GFN-FF pilots using the captured exact native NBF ABI and target assembler."""
from collections import Counter
from contextlib import contextmanager
import ctypes
from itertools import product
import os
from pathlib import Path
from time import perf_counter_ns
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from common353 import D,bench,captured,csvout,hashfile,put
from slices.gfnff_helper import _selected_params,_env_default,parse_nbf_text
from slices._vendor.gfnff.calculator import GFNFFCalculator
from slices._vendor.gfnff._lib import _lib
from slices.core import OFFSET,ElementBase
from gfn_pilots import nbf_table,abi,target_slots,eq_target

def region_lift(t):
    symbols=t["atom_types"]
    n=len(symbols)
    edges=np.asarray(t["edges"],dtype=np.int64)
    shift=np.asarray(t["images"],dtype=np.int64)
    grid={tuple(int(x) for x in t):i for i,t in enumerate(OFFSET)}
    by_slot=[]
    for e,(u,v) in enumerate(edges):
        step=shift[e]
        axes=[range(max(-1,-1-k),min(1,1-k)+1) for k in step]
        for p in product(*axes):
            b=grid[p]; c=grid[tuple(p+step)]
            by_slot.append((b,e,b*n+u,c*n+v))
    by_slot.sort()
    live=np.zeros(n*27,dtype=bool)
    for b,e,u,v in by_slot:
        live[u]=True;live[v]=True
    rank=np.cumsum(live)-1
    nb=np.zeros((20,int(live.sum())),dtype=np.int32)
    for b,e,u,v in by_slot:
        i,j=rank[u],rank[v]
        for x,y in ((i,j),(j,i)):
            slot=nb[19,x]
            if slot<19:
                nb[slot,x]=y+1
                nb[19,x]+=1
    # The historical remap of an absent center ID is count(live before ID).
    legacy_rank=rank+(~live)
    center=np.asarray([(legacy_rank[13*n+u]+1,legacy_rank[grid[tuple(t)]*n+v]+1)
                       for (u,v),t in zip(edges,shift,strict=True)])
    z=np.tile(symbols,27)[live]
    text=str(len(z))+"\n"+" ".join(str(ElementBase.from_Z(int(v))) for v in z)+"\n"
    text+="\n".join(" ".join(map(str,v)) for v in nb.tolist())+"\n"
    return text,center

def partition(nb):
    n=nb.shape[1]
    i,j=np.nonzero(np.arange(19)[:,None]<nb[19,None])
    src=j;dst=nb[i,j]-1
    assert np.all((dst>=0)&(dst<n))
    _,comp=connected_components(coo_matrix((np.ones(len(src)),(src,dst)),shape=(n,n)).tocsr(),directed=False)
    return [np.flatnonzero(comp==k) for k in np.unique(comp)]

def remap_nbf(nb,order):
    inv=np.full(nb.shape[1]+1,-1)
    inv[0]=0
    inv[order+1]=np.arange(len(order))+1
    out=nb[:,order].copy()
    out[:19]=inv[out[:19]]
    if (out[:19]<0).any():raise ValueError("Removed atom has a retained incident edge")
    return out

def canonical_params(g,p=None):
    # Orientation of a bond and exchange of angle endpoints leave the scalar parameter tuple unchanged.
    def nodes(u):
        return [int(p[i-1])+1 for i in u] if p is not None else list(u)
    bond=Counter();angle=Counter()
    for i,params in zip(g["blist"],g["vbond"],strict=True):
        bond[tuple(sorted(nodes(i)))+tuple(params)]+=1
    for i,params in zip(g["alist"],g["vangl"],strict=True):
        a,b,c=nodes(i)
        angle[(a,min(b,c),max(b,c))+tuple(params)]+=1
    return bond,angle

def full_signature(g):
    return tuple(np.asarray(g[k]).tobytes() for k in ("blist","vbond","alist","vangl"))

@contextmanager
def handle(z,nb,params=None):
    mode,file=_selected_params()
    with _env_default("SLICES_VENDOR_GFNFF_RAB_MODE",mode):
        obj=GFNFFCalculator.from_nbf(z,nb,printlevel=0,parametrisation=file if params is None else params)
        try:yield obj
        finally:obj.deallocate()

def arrays(sizes,fill):
    return tuple(np.full((max(sizes[k],1),width),fill,dtype=dt,order="C") for k,width,dt in
        (("nbond_blist",2,np.int32),("nbond_vbond",6,np.float64),("nangl",3,np.int32),("nangl",2,np.float64)))

def export(obj,buf,sizes):
    code=ctypes.c_int(0)
    _lib.c_gfnff_topology_copy(ctypes.byref(obj._handle),*buf,ctypes.byref(code))
    if code.value:raise RuntimeError("copy ABI returned "+str(code.value))
    return tuple(v[:sizes[k]].tobytes() for v,k in zip(buf,("nbond_blist","nbond_vbond","nangl","nangl"),strict=True))

def one_edge_perturb(nb):
    a=nb.copy()
    for v in range(a.shape[1]):
        for u in a[:a[19,v],v]-1:
            if u==v or not np.any(a[:a[19,u],u]==v+1):continue
            for i,j in ((v,u),(u,v)):
                slots=a[:a[19,i],i].tolist()
                slots.remove(j+1)
                if not slots:break
                a[:19,i]=np.pad(slots,(0,19-len(slots)))
                a[19,i]=len(slots)
            else:return a,{int(u)+1,v+1}
            a=nb.copy()
    return None,set()

def readonly_filter(t):
    by_head={}
    for u,v in t["center_bonds"]:
        by_head.setdefault(u,set()).add(v)
        by_head.setdefault(v,set()).add(u)
    g=t["gfnff"]
    keep=[i for i,(a,b,c) in enumerate(g["alist"]) if a in by_head and b in by_head[a] and c in by_head[a]]
    obj={**t,"gfnff":{**g,"alist":[g["alist"][i] for i in keep],"vangl":[g["vangl"][i] for i in keep]}}
    return target_slots(obj,"hash"),len(keep)

def main():
    from threadpoolctl import threadpool_limits,threadpool_info
    os.chdir(D)
    out=[]
    def report(code,c,reference,candidate,ok,**k):
        out.append(dict(id=code,case_id=c["case_id"],stratum=c["stratum"],baseline_ns=reference,candidate_ns=candidate,passed=ok,**k))
        print(code,c["case_id"],ok,flush=True)
        csvout(D/"gfn_probes_partial.csv",out)
    pop=list(captured("gfnff"))
    # Smallest and two interior real cases, plus input-only evidence on the complete GFN cohort.
    probes=sorted(pop,key=lambda c:int(c[1]["nbf"].splitlines()[0]))
    real={probes[i][0]["case_id"] for i in (0,2,5,10)}
    split=sorted(((len(partition(parse_nbf_text(t["nbf"])[1])),c,t) for c,t in pop),key=lambda s:(-s[0],s[1]["n"]))
    split_ids={c["case_id"] for _,c,_ in split[:4]}
    put(D/"gfn_native_threads.json",__import__("json").dumps(threadpool_info(),indent=2))
    for c,t in pop:
        op=c["case_id"]
        try:
            base,bc=bench(nbf_table,t,"stable_csr")
            cand,cc=bench(region_lift,t)
            good=cand[0]==t["nbf"]==base[0] and np.array_equal(cand[1],t["center_bonds"]) and np.array_equal(base[1],cand[1])
            report("Q01",c,bc,cc,good,interpretation="equals native NBF text and center edges",original_box_edges=27*len(t["edges"]))
            ref,bs=bench(target_slots,t,"hash")
            (filtered,kept),fs=bench(readonly_filter,t)
            ok,err=eq_target(ref,filtered)
            native=np.asarray(t["objective_args"][2]) if "objective_args" in t else None
            same_native=bool(np.array_equal(native,ref[0])) if native is not None else None
            report("Q08",c,bs,fs,ok,interpretation="central-incidence filter after ABI; timing includes filter",rejected_angles=len(t["gfnff"]["alist"])-kept,
                target_grid_max_abs=err,native_target_equal=same_native)
            z,nb=parse_nbf_text(t["nbf"])
            parts=partition(nb)
            if op in split_ids:
                orig,ns=bench(abi,z,nb,repeat=1)
                whole=canonical_params(orig)
                started=perf_counter_ns()
                accum=(Counter(),Counter())
                for p in parts:
                    values=canonical_params(abi(z[p],remap_nbf(nb,p)),p)
                    for a,b in zip(accum,values,strict=True):a.update(b)
                diff=sum(sum((a-b).values())+sum((b-a).values()) for a,b in zip(accum,whole,strict=True))
                report("Q03",c,ns,perf_counter_ns()-started,diff==0,n_components=len(parts),term_mismatches=diff,
                    interpretation="structural parameter equality required; complete multiset; global target order remains later gate")
            if op not in real:
                continue
            result,refns=bench(abi,z,nb,repeat=3)
            _,p=_selected_params()
            fd=os.memfd_create("p356_native_params")
            try:
                with os.fdopen(os.dup(fd),"wb") as file:file.write(Path(p).read_bytes())
                pp=f"/proc/self/fd/{fd}"
                identity=hashfile(Path(pp))==hashfile(Path(p))
                def via_memfd():
                    with handle(z,nb,pp) as g:return g.topology_lists()
                v,vt=bench(via_memfd,repeat=3)
                report("Q02",c,refns,vt,identity and full_signature(v)==full_signature(result),
                    interpretation="no algorithm change; OS already warm",params_same_bytes=identity)
            finally:os.close(fd)
            with handle(z,nb) as g:
                sizes=g.topology_sizes()
                scratch=arrays(sizes,991)
                a,ref=bench(lambda:export(g,arrays(sizes,0),sizes),repeat=31)
                b,ns=bench(lambda:export(g,scratch,sizes),repeat=31)
                untouched=any((x==991).any() for x in scratch)
                report("Q04",c,ref,ns,a==b,interpretation="all exported bytes agree; unexported padding stays irrelevant",
                    buffers=4,allocation_B=sum(x.nbytes for x in scratch),sentinel_present_after_export=untouched)
            order=np.arange(len(z)-1,-1,-1)
            inv,rt=bench(lambda:abi(z[order],remap_nbf(nb,order)),repeat=1)
            p1=canonical_params(inv,order);p0=canonical_params(result)
            diff=sum(sum((a-b).values())+sum((b-a).values()) for a,b in zip(p1,p0,strict=True))
            report("Q05",c,refns,rt,diff==0,term_mismatches=diff,interpretation="equal annotated topology under reindexing")
            with threadpool_limits(limits=1):low,lrt=bench(abi,z,nb)
            t0=perf_counter_ns()
            with threadpool_limits(limits=2):high,hrt=bench(abi,z,nb)
            report("Q06",c,lrt,hrt,full_signature(low)==full_signature(high),
                config_overhead_ns=max(0,perf_counter_ns()-t0-3*hrt),interpretation="threadpoolctl setting; vendor reference LAPACK may stay serial")
            b,used=one_edge_perturb(nb)
            if b is not None:
                val,et=bench(abi,z,b,repeat=1)
                q=canonical_params(val)[0]
                orig=canonical_params(result)[0]
                a=Counter({key:n for key,n in q.items() if not set(key[:2])&used})
                r=Counter({key:n for key,n in orig.items() if not set(key[:2])&used})
                delta=sum((a-r).values())+sum((r-a).values())
                report("Q07",c,refns,et,delta==0,nonincident_parameter_row_differences=delta,
                       interpretation="one previously archived reciprocal slot altered; diagnostic does not alter reference")
        except Exception as ex:
            out.append(dict(id="ERROR",case_id=c["case_id"],stratum=c["stratum"],passed=False,error=repr(ex)))
            import traceback
            traceback.print_exc()
    csvout(D/"gfn_probes.csv",out)
if __name__=="__main__":main()
