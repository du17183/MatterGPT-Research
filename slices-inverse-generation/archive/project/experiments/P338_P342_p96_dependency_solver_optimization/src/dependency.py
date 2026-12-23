"""P339 content-exact dependency reuse with a single-lane reference and guarded data mutations."""
import csv
import gzip
import json
import os
import pickle
import sys
from collections import Counter, OrderedDict
from hashlib import sha256
from pathlib import Path
from resource import RUSAGE_SELF,getrusage
from time import perf_counter,process_time
import numpy as np
from slices import core
from slices.gfnff_helper import _selected_params
from geometry import GeometryObjective
from algebra import OrderedTree,point_args
from gfn_pilots import target_slots
from replay import ROOT

P314=ROOT.parent/"P314_P337_p96_reconstruction_optimization"
OUT=ROOT/"P339_computation_dependency_reuse"

def dump_csv(name,rows):
    fields=list(dict.fromkeys(q for r in rows for q in r))
    with (OUT/name).open("w",newline="") as f:
        wr=csv.DictWriter(f,fields);wr.writeheader();wr.writerows(rows)
def freeze(x):
    return pickle.dumps(x,protocol=5)
def identity(x):
    return sha256(freeze(x)).hexdigest()
def hash_file(p):
    return sha256(Path(p).read_bytes()).hexdigest()
def key_arrays(a):
    return a.shape,a.dtype.str,a.tobytes(order="C")

class Executor:
    """Canonical serialized operands and dependency versions. SHA is only an index."""
    def __init__(self,mode,budget=96<<20):
        self.kind=mode
        self.cache=OrderedDict()
        self.total=0
        self.cursor={}
        self.budget=budget
        self.events=[]
    def run(self,name,fields,output,all_state):
        t=perf_counter()
        key=freeze((name,all_state if self.kind=="whole" else fields))
        signature=sha256(key).digest()
        found=self.cache.get(signature)
        invalid=(name in self.cursor and self.cursor[name]!=signature)
        self.cursor[name]=signature
        reused=bool(found and found[0]==key)
        lookup=perf_counter()-t
        start=perf_counter()
        value=pickle.loads(found[1]) if reused else output()
        cost=perf_counter()-start
        begin=perf_counter()
        evicted=0
        if not reused and self.kind not in ("none",):
            encoded=freeze(value)
            size=len(key)+len(encoded)
            if self.kind=="invalidates":
                stale=[h for h,(_,_,node,_) in self.cache.items() if node==name and h!=signature]
                for h in stale:
                    self.total-=self.cache.pop(h)[-1];evicted+=1
            if size<=self.budget:
                if signature in self.cache:self.total-=self.cache.pop(signature)[-1]
                while self.total+size>self.budget:
                    self.total-=self.cache.popitem(last=False)[1][-1];evicted+=1
                self.cache[signature]=(key,encoded,name,size)
                self.total+=size
        serial=perf_counter()-begin
        self.events.append(dict(node=name,reused=reused,invalidated=invalid,lookup_s=lookup,execute_or_read_s=cost,
             serialize_s=serial,evicted=evicted,cache_bytes=self.total,identity_sha256=signature.hex()))
        return value

def stages(pair,engine,op,mode):
    record,tape=pair
    t=point_args(tape)
    ar=np.array(tape["obj_probes"][0]["x"])
    if op in ("cocycle","cell","parameter"):
        ar=ar.copy()
        ar[-1 if op=="cocycle" else 0]*=1.000001
        if op=="cocycle":ar[-1]+=1e-6
    s=core.SLICES(relax_model="none")
    nbf=tape["nbf"]
    center=tape["center_bonds"]
    raw=record["input_sha"]
    code,parameter=_selected_params()
    ffi=(code,hash_file(parameter) if parameter else "",os.getenv("SLICES_VENDOR_GFNFF_RAB_MODE",""),
         hash_file(Path(core.__file__).parent/"_vendor/gfnff/libgfnff.so.0.1.1"),hash_file(core.__file__))
    # The mode carrying a fake version is used only to test forced invalidation; the actual calculation stays on the same binary.
    nonce="test_identity_change" if op=="parameter" else ""
    graph=identity((t[8],t[9],key_arrays(t[6]),key_arrays(t[5])))
    context=identity((ffi,raw,graph,nonce))
    all_state=(context,key_arrays(ar))
    topology=engine.run("vendor", (ffi,nonce,nbf),lambda:core.run_gfnff_helper(nbf),all_state)
    target=engine.run("central_target",(context,identity(topology),center),
                     lambda:target_slots(tape|{"gfnff":topology},"hash"),all_state)
    metric,z=s.convert_params(ar,t[0],t[7]-1,t[19],t[20])
    arc=t[6]@np.vstack((t[5],z))
    def project():
        if mode=="D01":return OrderedTree(t[7],t[8],t[9]).lift(arc)
        if mode=="P6":return GeometryObjective(t).s@arc
        return s.get_coordinates(arc,t[7],t[8],t[9])
    coord=engine.run("coordinate",(mode,graph,key_arrays(arc)),project,all_state)
    cells=engine.run("metric",(t[19],key_arrays(t[20]),key_arrays(ar[:len(ar)-3*(t[7]-1)])),lambda:metric,all_state)
    positions=engine.run("cell_coordinate",(identity(coord),identity(cells)),lambda:coord@np.linalg.cholesky(cells),all_state)
    return dict(target=target,metric=cells,coordinates=coord,positions=positions)

def compare(a,b,key):
    x=a[key];y=b[key]
    if key=="target":
        return np.array_equal(x[0],y[0]) and x[1:]==y[1:],float(np.abs(x[0]-y[0]).max(initial=0))
    return np.array_equal(x.view(np.uint64),y.view(np.uint64)),float(np.abs(x-y).max(initial=0))

def main():
    ds=json.loads((P314/"manifests/discovery.json").read_text())
    eligible=[]
    for r in ds:
        p=P314/"P314_p96_source_and_runtime_audit/profile/cases"/r["case_id"]/"inputs.json.gz"
        if not p.exists():continue
        t=json.loads(gzip.open(p,"rt").read())
        if not all(k in t for k in ("gfnff","nbf","objective_args")):continue
        eligible.append((r,t))
    chosen=[]
    for split in ("fast","slow","failure"):
        e=[p for p in eligible if p[0]["stratum"]==split]
        e.sort(key=lambda x:x[0]["history_wall"])
        chosen.extend(e[:2])
    rows=[];verification=[];detail=[]
    for rr in chosen:
        case=rr[0]["case_id"]
        # Historical actual state and exact duplicate; fixed isolated perturbations with provenance.
        schedule=["observed","exact_repeat","cocycle","cell","parameter","exact_repeat"]
        baseline={}
        tasks=[("B0","none","native"),("B1","none","D01"),("B2","none","P6"),("B3","whole","native"),
               ("B4","dag","native"),("B5","invalidates","native")]
        for a_type,typ,path in tasks:
            ex=Executor(typ)
            for i,phase in enumerate(schedule):
                w,c=perf_counter(),process_time()
                start=len(ex.events)
                actual=stages(rr,ex,phase,path)
                wall,cpu=perf_counter()-w,process_time()-c
                e=ex.events[start:]
                if a_type=="B0":baseline[i]=actual
                for key in actual:
                    passed,err=compare(actual,baseline[i],key)
                    verification.append(dict(case_id=case,arm=a_type,phase=phase,slot=i,field=key,exact=passed,max_abs=err,
                      condition="P6 FP reorder" if a_type=="B2" else "native contract"))
                    if not passed and a_type in ("B3","B4","B5"):raise RuntimeError(f"Incorrect reuse {case} {phase} {key}")
                rows.append(dict(case_id=case,stratum=rr[0]["stratum"],arm=a_type,phase=phase,slot=i,wall_s=wall,cpu_s=cpu,
                    gfn_hit=e[0]["reused"],hits=sum(v["reused"] for v in e),nodes=len(e),invalidations=sum(v["invalidated"] for v in e),
                    additions=sum(not v["reused"] for v in e),lookup_s=sum(v["lookup_s"] for v in e),
                    store_s=sum(v["serialize_s"] for v in e),peak_kib=getrusage(RUSAGE_SELF).ru_maxrss,
                    max_cache_bytes=max(v["cache_bytes"] for v in e),full_p96=False))
                detail.extend(dict(case_id=case,arm=a_type,phase=phase,slot=i,**v) for v in e)
        print(case,"321",[i for i in rows[-6:]],flush=True)
    dump_csv("P339_Shared_Computation_Results.csv",rows)
    dump_csv("P339_Correctness_Results.csv",verification)
    dump_csv("P339_Reusable_Computation.csv",detail)

if __name__=="__main__":main()
