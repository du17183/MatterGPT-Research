"""Read-only frozen interfaces; all new evidence stays in this run."""
from collections import Counter, defaultdict
from copy import copy
from pathlib import Path
import csv
import gzip
import hashlib
import json
from time import perf_counter_ns

import numpy as np
import torch
from common256 import campaign, ar, C2, TOKENS, WINDOW, CP, conditions, P225, P255
from constraints import State, normalized
from mask30 import Prefix, Masks

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
AUDIT=ROOT/"P268_baseline_audit"
P260=EXP/"P256_P260_apcl_teacher_distillation"
EOS=ar.EOS
STAGES={i:next(ROOT.glob(f"P{i}_*")) for i in range(268,291)}
SOURCE={
 "dev":(P225,"data/discovery",P225/"P246_final_decision/SHA256SUMS"),
 "val":(P255,"data/eaml/discovery",P255/"P255_final_decision/SHA256SUMS"),
 "disc":(P260,"data/apcl/discovery",P260/"P260_final_decision/SHA256SUMS"),
 "held":(P260,"data/teacher/discovery",P260/"P260_final_decision/SHA256SUMS")
}
SEED=268290

def get(p):
    return json.loads(Path(p).read_text())

def save(p,data):
    with Path(p).open("x") as f:
        json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")

def table(p,rows):
    rows=list(rows)
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with Path(p).open("x",newline="") as f:
        w=csv.DictWriter(f,keys)
        w.writeheader()
        w.writerows(rows)

def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def register(source, keys):
    base,rel, lock=SOURCE[source]
    indexed={}
    for line in lock.read_text().splitlines():
        h, p=line.split("  ",1)
        indexed[p.removeprefix("./")]=h
    assets={}
    for key in keys:
        path=base/rel/key
        h=sha(path)
        assert indexed[path.relative_to(base).as_posix()]==h,(path,h)
        assets[str(path)]=h
    return base/rel,assets

def frozen():
    campaign.check_locks()
    lock=get(P225/"P225_shared_audit/frozen_eval_lock.json")
    for p,h in lock.items():
        assert sha(p)==h,(p,h)
    assert sha(ROOT/"manifests/prereg.md")== (ROOT/"manifests/prereg.sha256").read_text().split()[0]

KEYS=("raw.jsonl","generation_receipt.json","evaluation/work/endpoint_records.json",
      "evaluation/work/geometry_receipt.json","evaluation/work/alignn/receipt.json",
      "evaluation/work/p0/receipt.json","metric_receipt.json","pools.json")
def dataset(source, verify=True):
    if verify:
        d,assets=register(source,KEYS)
    else:
        base,rel,_=SOURCE[source];d=base/rel;assets={}
    raw={r["row_id"]:r for r in map(json.loads,(d/"raw.jsonl").open()) if r["arm"]=="B1"}
    ep={r["row_id"]:r["geometry"] for r in get(d/"evaluation/work/endpoint_records.json") if r["arm"]=="B1"}
    q={row["id"]:row for p in get(d/"pools.json") if p["policy"]=="B1" for row in p["rows"]}
    assert len(raw)==len(ep)==len(q)==96 and set(raw)==set(ep)==set(q)
    out=[]
    for i,r in raw.items():
        assert r["checkpoint_sha"]==sha(CP)
        g=ep[i];score=q[i]
        criteria=(float(r["condition"]["formation_energy_per_atom"]),float(r["reference_gap"]))
        out.append(dict(row_id=i,source=source,target=r["target_id"],draw=int(r["draw_index"]),condition=criteria,
            tokens=r["tokens"],text=r["raw_slices"],status=r["terminal"],native=r["native_pass"],c2=r["c2_pass"],
            seed=r["sampling_seed"],reconstruction_seed=r["reconstruction_seed"],checkpoint_sha=r["checkpoint_sha"],
            qualified=score["valid"],joint=score["joint"],e3=score["e3"],geom=score["geom_sha"],
            compound=r["composition"],backend_state=g["status"],wall_s=g.get("wall_s"),cif=g.get("cif"),cif_sha=g.get("cif_sha256"),
            recorded_gen_share_s=r["completion_s"],raw_file=str(d/"raw.jsonl"),reconstruct_group="discovery:B1"))
    return out,assets

def new_mask():
    return Masks(C2)
def new_state():
    return Prefix(C2)

def cloned(s):
    n=copy(s)
    n.words=s.words.copy()
    n.covered=s.covered.copy()
    n.keys=s.keys.copy()
    n.mask_interval=None
    return n

def state_at(tokens,klass=Prefix):
    p=klass(C2)
    for t in tokens:
        p.append(TOKENS[t])
    return p

def ordered(s,remaining,cache=None):
    if cache is None:
        cache=new_mask()
    return cache.allowed_ids(s,remaining)

def position_cost(rows):
    by=defaultdict(list)
    for r in rows:
        by[r["target"]].append(r)
    requests=[min(rr,key=lambda r:r["draw"]) for _,rr in sorted(by.items())][:12]
    props,_=conditions()
    mean,scale=props["loc"],props["scale"]
    m=ar.load(CP,"cpu").eval()
    hist=[]
    for shift in (0,6):
        panel=requests[shift:shift+6]
        y=torch.tensor((np.array([r["condition"] for r in panel])-mean)/scale,dtype=torch.float32)
        p=[new_state() for _ in panel]
        masks=new_mask()
        # Run one warmup with same dtype and CPU model, excluded.
        z=torch.full((len(panel),1),ar.BOS,dtype=torch.long)
        m(z,prop=y,sym=y.new_zeros((len(y),7)))
        for j in range(max(len(r["tokens"]) for r in panel)+1):
            active=[i for i,r in enumerate(panel) if j<len(r["tokens"])+(r["status"]=="EOS")]
            x=torch.tensor([[ar.BOS,*panel[i]["tokens"][:j]] for i in active])
            yp=y[active]
            t=perf_counter_ns()
            zz=m(x,prop=yp,sym=yp.new_zeros((len(yp),7)))[0][:,-1]
            model_ns=perf_counter_ns()-t
            t=perf_counter_ns()
            aa=[masks.allowed_ids(p[i],WINDOW-j) for i in active]
            mask_ns=perf_counter_ns()-t
            t=perf_counter_ns()
            rows0=[]; inds=[]
            for k,w in enumerate(aa):
                rows0.extend([k]*len(w))
                inds.extend(w)
            keep=torch.zeros_like(zz,dtype=torch.bool)
            keep[rows0,inds]=True
            _=zz.masked_fill(~keep,-torch.inf).softmax(-1)
            mask_apply_ns=perf_counter_ns()-t
            t=perf_counter_ns()
            for i in active:
                token=panel[i]["tokens"][j] if j<len(panel[i]["tokens"]) else EOS
                assert token in aa[active.index(i)]
                p[i].append(TOKENS[token])
            transition_ns=perf_counter_ns()-t
            hist.append(dict(scope="CPU frozen prefix replay, no KV/no sampling",block=shift//6,pos=j,rows=len(active),
                         model_ns=model_ns,mask_ns=mask_ns,mask_apply_ns=mask_apply_ns,transition_ns=transition_ns))
    table(AUDIT/"P268_CPU_Layer_Profile.csv",hist)
    return hist

@torch.inference_mode()
def baseline():
    frozen()
    torch.set_num_threads(4)
    assert not torch.cuda.is_initialized()
    t=perf_counter_ns()
    manifest=[]
    receipt={}
    states=defaultdict(Counter)
    errors=[]
    allrows=[]
    by_cohort={}
    for source in ("dev","val","disc"):
        group,assets=dataset(source)
        by_cohort[source]=group
        receipt.update(assets)
        allrows+=group
        m=new_mask()
        for r in group:
            s=new_state()
            legal=[]
            n=len(r["tokens"])
            for j,k in enumerate(r["tokens"]+([EOS] if r["status"]=="EOS" else [])):
                a=m.allowed_ids(s,WINDOW-j)
                cur=states[(source,s.phase)]
                cur["steps"]+=1
                cur["case_max_size"]=max(cur["case_max_size"],len(a))
                cur["allowed_total"]+=len(a)
                cur["le_16"]+=(len(a)<=16)
                cur["eos"]+=(EOS in a)
                cur["gt_half"]+=(len(a)>len(TOKENS)//2)
                legal.append(len(a))
                if k not in a:
                    errors.append(dict(id=r["row_id"],position=j,token=k,allowed=a))
                    break
                s.append(TOKENS[k])
            native=(r["status"]=="EOS" and bool(r["text"]) and C2.native(r["text"]))
            assert native==r["native"],r["row_id"]
            manifest.append({k:v for k,v in r.items() if k not in ("tokens","text")}|dict(logical_tokens=n,mean_legal=sum(legal)/max(1,len(legal)),
                 token_sha=hashlib.sha256(json.dumps(r["tokens"]).encode()).hexdigest(),native_match=True))
    if errors:
        save(AUDIT/"P268_replay_failures.json",errors)
        raise ValueError("frozen replay inadmissible")
    table(AUDIT/"P268_Request_Trace_Manifest.csv",manifest)
    table(AUDIT/"P268_C2_State_Statistics.csv",[dict(cohort=c,phase=p,**dict(s)) for (c,p),s in states.items()])
    scopes=[]
    for group,requests in by_cohort.items():
        d,_=register(group,KEYS)
        g=get(d/"generation_receipt.json")
        p96=get(d/"evaluation/work/geometry_receipt.json")
        proxy=get(d/"evaluation/work/alignn/receipt.json")
        p0=get(d/"evaluation/work/p0/receipt.json")
        arm=next(x for x in g["arms"] if x["arm"]=="B1")
        scopes.append(dict(scope=group,requests=96,gen_b1_s=arm["wall_s"],physical_batch_forwards=arm["forwards"],
            p96_campaign_s=p96["seconds"],p96_campaign_requests=p96["requests"],alignn_campaign_s=proxy["wall_s"],p0_campaign_s=p0["wall_s"],
            p96_b1_incremental_s=p96["arm_wall"]["discovery:B1"]["wall_s"],
            property_time_scope="aggregate all campaign arms, not B1 only",sync_s="unseparated"))
    from select111 import take
    d,_=register("dev",KEYS)
    pools=[p for p in get(d/"pools.json") if p["policy"]=="B1"]
    d4=[]
    for p in pools:
        t0=perf_counter_ns()
        a,_=take(p["rows"],p["distance"],"D4",4,p["seed"],p["target_id"])
        d4.append(dict(target=p["target_id"],slots=len(a),cpu_ns=perf_counter_ns()-t0))
    table(AUDIT/"P268_Generation_Cost_Baseline.csv",scopes)
    table(AUDIT/"P268_D4_Timing.csv",d4)
    prof=position_cost(by_cohort["dev"])
    save(ROOT/"manifests/historical_asset_lock.json",receipt)
    sums={k:sum(v[k] for v in prof) for k in ("model_ns","mask_ns","mask_apply_ns","transition_ns")}
    save(AUDIT/"P268_profile_receipt.json",dict(requests=len(manifest),states=sum(s["steps"] for s in states.values()),
         profile_batches=len(prof),profile_rows=sum(p["rows"] for p in prof),component_ns=sums,
         d4_ns=sum(r["cpu_ns"] for r in d4),baseline_s=(perf_counter_ns()-t)/1e9,gpu_forward_calls=0,
         cohorts={k:len(v) for k,v in by_cohort.items()},P146_Final_opened=False))
    print("P268 verified",len(manifest),"requests",sums,flush=True)

if __name__=="__main__":
    baseline()
