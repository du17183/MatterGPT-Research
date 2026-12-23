"""Small causal condition perturbation using the unchanged C2 sampler."""
from collections import defaultdict
from time import perf_counter
import json
import sys
import numpy as np
import torch
from common256 import *

def run():
    lock()
    start(4)
    old=load(C/"P258_Generation_Targets.json")
    positive=[r for r in old if r["b"]>.2][:2]
    low=[r for r in old if r["b"]<=.2][:2]
    targets=positive+low
    label,_=conditions()
    mean=label["loc"]
    std=label["scale"]
    train=label["y"][label["Train"]]
    dest=D/"response/discovery"
    dest.mkdir(parents=True)
    meta=[]
    calls=0
    with (dest/"raw.jsonl").open("x",buffering=1) as f:
        for arm in ("A0","A1","A5"):
            net=lm(AP/"training",arm)
            for j,t in enumerate(targets):
                p=np.array([t["e"],t["b"]])
                companion=targets[(j+1)%len(targets)]
                rand=train[int(key("marginal target before generate",t["id"])[:12],16)%len(train)]
                perturb={"correct":p,"energy_shift":p+[.25,0.],"gap_shift":p+[0.,.35],"both":p+[.25,.35],
                         "shuffled":np.array([companion["e"],companion["b"]]),"mean":mean,
                         "unrelated_target_marginal":rand}
                for role,cond in perturb.items():
                    policy=arm+"_"+role
                    seq_t=torch.tensor(np.broadcast_to((cond-mean)/std,(2,2)).copy(),dtype=torch.float32)
                    endings=ar.generate(net,seq_t,None,True,"P258 standalone response:"+t["id"])
                    calls+=endings[0]["forward_calls"]
                    meta.append(dict(arm=arm,target=t["id"],variant=role,condition_E=cond[0],
                        condition_B=cond[1],ref_E=t["e"],ref_B=t["b"],forwards=endings[0]["forward_calls"],
                        seconds=endings[0]["wall"]))
                    for i,r in enumerate(endings):
                        rid=f"P258r:{policy}:{t['id']}:{i}"
                        valid=r["c2"] and r["native"]
                        pref=r["atom_labels"]
                        z=dict(row_id=rid,target_id=t["id"],draw_index=i,task="response",arm=policy,
                         step=128,condition=dict(formation_energy_per_atom=t["e"]),reference_gap=t["b"],target_system="UNKNOWN",
                         atom_symbols=pref,composition=",".join(sorted(pref)),slices=r["text"] if valid else "",
                         raw_slices=r["text"],logical_tokens=len(r["tokens"]),tokens=r["tokens"],prompt=[],
                         sampling_seed=int(key("P258 response pairing",t["id"])[:14],16),
                         policy=policy,status="ACCEPTED" if valid else "REJECTED",native_pass=r["native"],c2_pass=r["c2"],
                         reconstruction_seed=int(key("P258 P96 diag",r["text"])[:8],16)%2**31,
                         completion_s=r["wall"]/2,terminal=r["stop"],new_condition=cond.tolist())
                        f.write(json.dumps(z,allow_nan=False)+"\n")
    write_csv(dest/"condition_intervention_design.csv",meta)
    dump(dest/"generation_receipt.json",dict(output_sha=sha(dest/"raw.jsonl"),requests=len(meta)*2,forwards=calls,
         scope="small frozen condition intervention, not the 96 request pilot or a gate"))

def summarize():
    dest=D/"response/discovery"
    pools=load(dest/"pools.json")
    design={(r["arm"],r["variant"],r["target"]):r for r in csv_rows(dest/"condition_intervention_design.csv")}
    groups=defaultdict(dict)
    for p in pools:
        arm,variant=p["policy"].split("_",1)
        groups[arm,variant][p["target_id"]]=p["rows"]
    stats=[]
    for (arm,variant),bytarget in sorted(groups.items()):
        paired=[]
        coverage=0
        n=0
        counted=defaultdict(int)
        for t,rr in sorted(bytarget.items()):
            xx=groups[arm,"correct"][t]
            for r,s in zip(rr,xx,strict=True):
                n+=1
                for c in ("valid","eform_hit","gap_hit","joint"):
                    counted[c]+=bool(r[c])
                if all(a is not None and np.isfinite(a) for a in (r["eform"],r["gap"],s["eform"],s["gap"])):
                    paired.append((r["eform"]-s["eform"],r["gap"]-s["gap"]))
                    coverage+=1
        stats.append(dict(arm=arm,condition_variant=variant,scope="8 requests in 4 paired diagnostic targets",
            n=n,reasonable=counted["valid"],e_hit=counted["eform_hit"],b_hit=counted["gap_hit"],
            joint=counted["joint"],valid_matched_pairs=coverage,
            e_delta_vs_correct=float(np.mean([a[0] for a in paired])) if paired else None,
            b_delta_vs_correct=float(np.mean([a[1] for a in paired])) if paired else None))
    write_csv(C/"P258_Free_Generation_Condition_Response.csv",stats)

if __name__=="__main__":
    {"generate":run,"summarize":summarize}[sys.argv[1]]()
