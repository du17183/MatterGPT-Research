"""Native GFN-FF and independent structured Python prototypes D09-D15."""
from collections import Counter,defaultdict,deque
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns
import csv,math,os,sys
import numpy as np

from audit_stage import R,A,profiled,csv_write
from p315_intervention import tape_for
from experiment_utils import run,compare_values
from slices.core import SLICES,OFFSET,ElementBase,Element
import slices.core as core
from slices.gfnff_helper import parse_nbf_text,_selected_params,_env_default
from slices._vendor import gfnff

def nbf_table(t,mode):
    ids=np.asarray(t["atom_types"],dtype=int); m=len(ids)
    edges=np.asarray(t["edges"],dtype=int); shifts=np.asarray(t["images"],dtype=int)
    grid=np.asarray(OFFSET,dtype=int); ox={tuple(v):k for k,v in enumerate(grid)}
    pos=grid[:,None,:]+shifts
    keep=(abs(pos)<=1).all(-1)
    wraps=np.where(pos==2,-1,np.where(pos==-2,1,pos))
    ids_flat=(wraps+1)@np.array([9,3,1])
    lut=np.empty(27,dtype=int)
    for x,i in ox.items(): lut[np.array(x)@np.array([9,3,1])+13]=i
    index_a=edges[None,:,0]+np.arange(27)[:,None]*m
    index_b=edges[None,:,1]+lut[ids_flat]*m
    active=np.stack((index_a[keep],index_b[keep]),axis=1)
    # Original remap counts removed atoms before each id, including inactive endpoints
    # of the center pair table, which is used by the exact target assembler.
    present=np.zeros(m*27,dtype=bool)
    present[active]=True
    rank= np.arange(len(present))-np.cumsum(~present)+~present
    pairs=rank[active]
    cent=np.stack((rank[index_a[13]],rank[index_b[13]]),axis=1)+1
    z=np.tile(ids,27)[present]
    nb=np.zeros((20,len(z)),dtype=np.int32)
    if mode=="stable_csr":
        cols=pairs.reshape(-1)
        nbr=pairs[:,::-1].reshape(-1)
        order=np.argsort(cols,kind="stable")
        col=cols[order]
        unique,starts,counts=np.unique(col,return_index=True,return_counts=True)
        k=np.arange(len(col))-np.repeat(starts,counts)
        take=k<19
        nb[k[take],col[take]]=nbr[order[take]]+1
        nb[19,unique]=np.minimum(counts,19)
    elif mode=="streaming":
        for u,v in pairs:
            for a,b in ((u,v),(v,u)):
                pos=nb[19,a]
                if pos<19:nb[pos,a]=b+1;nb[19,a]+=1
    else:
        for k in range(len(z)):
            i,j=np.where(pairs==k)
            i,j=i[:19],j[:19]
            nb[:len(i),k]=pairs[i,1-j]+1
            nb[19,k]=len(i)
    nbfs=str(len(z))+"\n"+" ".join(str(ElementBase.from_Z(int(v))) for v in z)+"\n"
    nbfs+="\n".join(" ".join(map(str,v)) for v in nb.tolist())+"\n"
    return nbfs,cent

def eq_tuple(a,b):
    return a[0]==b[0] and np.array_equal(a[1],b[1]),None

def arrays(t):return parse_nbf_text(t["nbf"])
def parse_fast(t):
    lines=t["nbf"].splitlines()
    z=np.array([Element(s).Z for s in lines[1].split()],dtype=np.int32)
    return z,np.fromstring(" ".join(lines[2:]),dtype=np.int32,sep=" ").reshape(20,len(z))
def abi(z,nb):
    mode,params=_selected_params()
    with _env_default("SLICES_VENDOR_GFNFF_RAB_MODE",mode):
        out=gfnff.GFNFFTopology.from_nbf(z,nb,printlevel=0,parametrisation=params).to_legacy_lists()
    out.setdefault("metadata", {}).update(param_mode=mode)
    return out

def target_slots(t,algorithm):
    data=t["gfnff"];center=np.asarray(t["center_bonds"]);rev=center[:,::-1]
    sup=np.asarray(data["blist"],dtype=int)
    lookup={}
    hits={}
    if algorithm in ("hash","sorted"):
        for k,key in enumerate(map(tuple,center)):lookup.setdefault(key,k)
        for k,key in enumerate(map(tuple,sup)):hits.setdefault(key,k)
    if algorithm=="sorted":
        from bisect import bisect_left
        keys=sorted(lookup);keys2=sorted(hits)
        def get(key,indices):
            keys0=keys if indices is lookup else keys2
            i=bisect_left(keys0,key)
            return indices[key] if i<len(keys0) and keys0[i]==key else None
    else:
        def get(key,indices):return indices.get(key)
    def locate(key,where,flip,idx):
        if algorithm in ("hash","sorted"):
            a=get(tuple(key),idx)
            if a is not None:return a,1.
            a=get(tuple(key[::-1]),idx)
            return a,-1.
        a=np.where((where==key).all(1))[0]
        if len(a):return a[0],1.
        a=np.where((flip==key).all(1))[0]
        return (a[0] if len(a) else None),-1.
    y=np.zeros((len(center),len(center)));bond=[]
    for i,pair in enumerate(center):
        ix,_=locate(pair,sup,sup[:,::-1],hits)
        if ix is None:continue
        vb=data["vbond"][ix]
        w=abs(vb[2]) if np.isfinite(vb[2]) else 1
        bond.append(w)
        y[i,i]=round((vb[3]*.529177*1.05*1.05)**2,5)
    ij=[[],[]];w=[]
    for a,val in zip(data["alist"],data["vangl"],strict=True):
        i,left=locate(np.array(a)[[0,1]],center,rev,lookup)
        j,right=locate(np.array(a)[[0,2]],center,rev,lookup)
        if i is not None and j is not None:
            y[i,j]=left*right*math.sqrt(y[i,i])*math.sqrt(y[j,j])*math.cos(val[0])
            ij[0].append(int(i));ij[1].append(int(j));w.append(abs(val[1]))
    if w:
        scale=max(w)
        w=[round(x/scale,2) for x in w]
    if bond:
        fac=max(bond)
        for i,x in enumerate(bond):
            ij[0].append(i);ij[1].append(i);w.append(round(x/fac,2))
    return y,ij,w

def eq_target(a,b):
    if a is None or b is None:return a is b,None
    return bool(np.array_equal(a[0],b[0]) and a[1:]==b[1:]),float(np.max(abs(a[0]-b[0]),initial=0.))

def alive_component(nb,seeds):
    neighbors=[set() for _ in range(nb.shape[1])]
    for k in range(len(neighbors)):
        count=nb[19,k]
        for j in nb[:count,k]-1:neighbors[k].add(int(j));neighbors[j].add(k)
    frontier=list(seeds)
    seen=set(frontier)
    while frontier:
        for n in neighbors[frontier.pop()]-seen:
            seen.add(n);frontier.append(n)
    return np.array(sorted(seen),dtype=int)

def native_offsets(r,t):
    z,nb=arrays(t)
    a=np.asarray(t["center_bonds"],dtype=int)
    remove=alive_component(nb,a.flatten()-1)
    return len(z),len(remove)

def try_component(r,t):
    z,nb=arrays(t)
    a=np.asarray(t["center_bonds"],dtype=int)
    keep=alive_component(nb,a.flatten()-1)
    if len(keep)==len(z):return None
    trim=nb[:,keep].copy()
    remap=np.full(len(z)+1,-1,dtype=int)
    remap[keep+1]=np.arange(1,len(keep)+1)
    remap[0]=0
    trim[:19]=remap[trim[:19]]
    assert (trim>=0).all()
    begin=perf_counter_ns()
    full=abi(z,nb)
    a0=perf_counter_ns()-begin
    begin=perf_counter_ns()
    cropped=abi(z[keep],trim)
    elapsed=perf_counter_ns()-begin
    cent1=remap[a]
    f=target_slots(t|{"gfnff":full},"hash")
    d=target_slots({"center_bonds":cent1,"gfnff":cropped},"hash")
    eq,err=eq_target(f,d)
    return dict(case_id=r["case_id"],total=len(z),kept=len(keep),full_ns=a0,cropped_ns=elapsed,exact=eq,error=err)

def periodic(r,t):
    from slices.gfnff_helper import _selected_params
    _,p=_selected_params()
    xyz=np.asarray(t["atom_types"],dtype=np.int32)
    edges=np.asarray(t["edges"],dtype=np.int32)
    im=np.asarray(t["images"],dtype=np.int32)
    begin=perf_counter_ns()
    out=gfnff.GFNFFTopology.from_periodic_edges(xyz,edges[:,0]+1,edges[:,1]+1,im,parametrisation=p)
    elapsed=perf_counter_ns()-begin
    out=out.to_legacy_lists()
    # Match both identity and orientation, including periodic duplicate slots.
    ref=t["gfnff"];center=t["center_bonds"]
    known={}
    for k,v in enumerate(ref["blist"]):known.setdefault(tuple(v),ref["vbond"][k][3])
    lookup={}
    for k,(e,tr) in enumerate(zip(out["blist"],out.get("blist_shift",[]))):
        lookup.setdefault((*e,*tr),out["vbond"][k][3])
    diff=[]
    for (u,v),tr,ee in zip(edges,im,center,strict=True):
        x=known.get(tuple(ee),known.get(tuple(ee[::-1])))
        key=(u+1,v+1,*tr)
        y=lookup.get(key,lookup.get((v+1,u+1,*(-tr))))
        if x is not None and y is not None:diff.append(abs(x-y))
    return dict(case_id=r["case_id"],native_vendor_bonds=len(ref["blist"]),direct_bonds=len(out["blist"]),
          expected=len(edges),matched=len(diff),max_diff=max(diff,default=None),wall_ns=elapsed,certified=False)

def main():
    measurements=[];features=[];errors=[];eligibility=[];dp=[]
    wanted=sys.argv[1] if len(sys.argv)>1 else "standard"
    for r,result,d in profiled():
        t=tape_for(d)
        if "gfnff" not in t:continue
        if wanted=="periodic":
            if len(dp)<6 and r["stratum"] in ("fast","slow"):
                try:
                    row=periodic(r,t);dp.append(row)
                    print("periodic",row,flush=True)
                except Exception as error:errors.append(dict(case_id=r["case_id"],error=repr(error)))
            if len(dp)+len(errors)>=6:break
            continue
        parser=SLICES(relax_model="none")
        try:
            parser.from_SLICES(r["raw"],strategy=4,fix_duplicate_edge=True)
            run(measurements,"D09",r,{"native":parser.get_nbf_blist,
               "vector_scan":lambda:nbf_table(t,"scan"),"streaming":lambda:nbf_table(t,"streaming"),
               "stable_csr":lambda:nbf_table(t,"stable_csr")},eq_tuple,loops=1,repeats=5)
            pre=arrays(t)
            run(measurements,"D10",r,{"text_native":lambda:arrays(t),"fromstring":lambda:parse_fast(t),
               "array_copy":lambda:tuple(v.copy() for v in pre),"typed_arrays":lambda:pre},
                lambda a,b:(all(np.array_equal(x,y) for x,y in zip(a,b,strict=True)),None))
            if len(eligibility)<3:
                z, nb = pre
                full=core.run_gfnff_helper(t["nbf"]); alt=abi(z,nb)
                eligibility.append(dict(case_id=r["case_id"],typed_vendor_equal=full==alt))
            def actual():
                orig=core.run_gfnff_helper
                orig2=parser.get_nbf_blist
                core.run_gfnff_helper=lambda _:deepcopy(t["gfnff"])
                parser.get_nbf_blist=lambda:(t["nbf"],np.asarray(t["center_bonds"],dtype=int))
                try:return parser.get_inner_p_target()
                finally:core.run_gfnff_helper=orig;parser.get_nbf_blist=orig2
            if actual() is not None:
                run(measurements,"D11",r,{"native_fixture":actual,
                    "independent_scan":lambda:target_slots(t,"scan"),
                    "sorted_join":lambda:target_slots(t,"sorted"),"hash_join":lambda:target_slots(t,"hash")},
                    eq_target,loops=2,repeats=5)
            full,cut=native_offsets(r,t)
            central={tuple(b) for b in t["center_bonds"]}
            lookup={*central,*[p[::-1] for p in central]}
            export=sum(tuple(q) in lookup for q in t["gfnff"]["blist"])
            features.append(dict(case_id=r["case_id"],raw=r["input_sha"],graph=r["graph_sha"],
                nbf=sha256(t["nbf"].encode()).hexdigest(),n=full,component_keep=cut,bonds=len(t["gfnff"]["blist"]),
                center_bonds_in_payload=export,angles=len(t["gfnff"]["alist"])))
            if cut<full and len(dp)<6:
                z=try_component(r,t)
                if z:dp.append(z)
        except Exception as error:
            errors.append(dict(case_id=r["case_id"],error=repr(error)))
    out=R/"manifests"
    if wanted=="periodic":
        if dp:csv_write(out/"direct_periodic.csv",dp)
        if errors:csv_write(out/"direct_periodic_failures.csv",errors)
        return
    csv_write(out/"gfn_pilots.csv",measurements)
    csv_write(out/"gfn_support.csv",features)
    csv_write(out/"typed_vendor_identity.csv",eligibility)
    if dp:csv_write(out/"gfn_component_effects.csv",dp)
    if errors:csv_write(out/"gfn_pilot_failures.csv",errors)
    print("GFN",len(measurements),len(features),"trim pilot",len(dp),"errors",errors,flush=True)
if __name__=="__main__":main()
