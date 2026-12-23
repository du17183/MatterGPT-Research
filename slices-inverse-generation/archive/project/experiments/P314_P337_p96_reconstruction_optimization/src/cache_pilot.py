"""D14: empirical cache opportunity and strict typed-input validation."""
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns,process_time_ns
import csv
import json
import pickle
import numpy as np
from audit_stage import R,csv_write
from gfn_pilots import nbf_table,arrays,abi
from gfn_pilots import core

HISTORY=R.parent/"P96_component_aware_backend_repair/data/P96_historical_8100_results.csv"
P95=R.parent/"P95_reconstruction_property_bottleneck_attribution/manifests/history_rows.json"
def stable(s):return sha256(s.encode()).hexdigest()
def key(z,nb):
    return (z.shape,z.dtype.str,z.tobytes(),nb.shape,nb.dtype.str,nb.tobytes(order="F"))
def main():
    old=list(csv.DictReader(HISTORY.open()))
    raw={r["id"]:r["raw"] for r in json.loads(P95.read_text())}
    selection=json.loads((R/"manifests/discovery.json").read_text())+json.loads((R/"manifests/heldout_roster.json").read_text())
    excluded={x["graph_sha"] for x in selection}
    collected=defaultdict(list)
    for item in old:
        g=item["graph_sha"]
        if g and g not in excluded:
            collected[g].append(item)
    groups=[(k,g) for k,g in collected.items() if len(g)>1]
    groups=sorted(groups,key=lambda x:stable("D14"+x[0]))[:128]
    hist={q:dict(keys=len(c),eligible=sum(c.values()),repeat=sum(v-1 for v in c.values()),max_count=max(c.values()))
          for q in ["input_sha256","graph_sha","cif_sha256"]
          for c in [Counter(r[q] for r in old if r[q])]}
    (R/"manifests/d14_population.json").write_text(json.dumps(hist,indent=2)+"\n")
    res=[];pairs=[];rawseen={};signseen={};different=[]
    from slices.core import SLICES
    for g,items in groups:
        for q in items:
            try:
                s=SLICES(relax_model="none")
                s.from_SLICES(raw[q["id"]],strategy=4,fix_duplicate_edge=True)
                t=dict(atom_types=s.atom_types,edges=s.edge_indices,images=s.to_jimages)
                nbf,center=nbf_table(t,"stable_csr")
                z,nb=arrays(dict(nbf=nbf))
                token=key(z,nb)
                rawrep=q["input_sha256"] in rawseen
                signrep=token in signseen
                if signrep and signseen[token][0]!=q["input_sha256"] and not rawrep:
                    different.append((q,signseen[token][1],nbf))
                elif signrep and rawrep:pairs.append((q,signseen[token][1],nbf))
                rawseen[q["input_sha256"]]=True
                signseen.setdefault(token,(q["input_sha256"],q))
                res.append(dict(request=q["id"],group=g,raw_repeat=rawrep,typed_repeat=signrep,nbf_sha256=stable(nbf),
                    center_signature=stable(repr(center.tolist())),error=""))
            except Exception as e:res.append(dict(request=q["id"],group=g,error=repr(e)))
    csv_write(R/"manifests/d14_history_groups.csv",res)
    timings=[];keep=[]
    for q,p,nbf in (different+pairs)[:8]:
        z,nb=arrays(dict(nbf=nbf))
        reference=core.run_gfnff_helper(nbf)
        ref_hash=sha256(pickle.dumps(reference)).hexdigest()
        def raw_cache():return deepcopy(reference)
        signature={key(z,nb):reference}
        def typed_cache():return deepcopy(signature[key(z,nb)])
        def exact_hit():return core.run_gfnff_helper(nbf)==reference
        replay_equal=exact_hit()
        keep.append(dict(case_id=q["id"],source=p["id"],same_raw=q["input_sha256"]==p["input_sha256"],
            signature=stable(nbf),exact_repeat_vendor=replay_equal,reference_hash=ref_hash))
        for name,f in [("native_twice",lambda:core.run_gfnff_helper(nbf)),("raw_exact_hit",raw_cache),
                       ("typed_exact_hit",typed_cache),("typed_key_only",lambda:key(z,nb))]:
            w,c=perf_counter_ns(),process_time_ns()
            ans=f()
            wall,cpu=perf_counter_ns()-w,process_time_ns()-c
            timings.append(dict(case_id=q["id"],stratum="real_repeat",direction="D14",arm=name,
                 wall_ns=wall,cpu_ns=cpu,correctness=(ans==reference if name!="typed_key_only" else ans==key(z,nb)),
                 numeric_error=0,repeat=0,loops=1,peak_worker_kib=""))
    csv_write(R/"manifests/d14_pilots.csv",timings)
    csv_write(R/"manifests/d14_vendor_identity.csv",keep)
    print("sample",len(res),"groups",len(groups),"errors",sum(bool(r["error"]) for r in res),
          "strict candidate new hits",len(different),"raw hits",len(pairs),"vendor reps",len(keep),flush=True)
if __name__=="__main__":main()
