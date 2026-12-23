"""CPU operator and registered real-request shadow infrastructure pilots."""
from collections import defaultdict,Counter
from copy import copy
import csv
from math import ceil,isfinite
from random import Random
from statistics import median
from time import perf_counter_ns,perf_counter

import numpy as np
import torch
from lab268 import *

class ProjectedMasks(Masks):
    """Use complete interval closed forms for singleton C2 mask classes."""
    def __init__(self,g,capacity=8192):
        super().__init__(g,capacity)
        self.projected=0
        self.empty=()
        self.index_by_count=tuple(self.index_ids[:k] for k in range(len(self.index_ids)+1))

    def allowed_ids(self,s,remaining):
        if s.phase=="image":
            implicit=((1<<s.u)|(1<<s.v)) & ~s.coverage_bits
            need=s.n-s.coverage_bits.bit_count()-implicit.bit_count()
            self.projected+=1
            return self.edge_ids if remaining>=1+3*((need+1)//2) else self.empty
        if s.phase=="second" and s.coverage_bits==(1<<s.n)-1:
            self.projected+=1
            return self.index_by_count[s.n] if remaining>=2 else self.empty
        return super().allowed_ids(s,remaining)

def row_walk(rr):
    for r in rr:
        ts=r["tokens"]+([EOS] if r["status"]=="EOS" else [])
        state=new_state()
        for i,t in enumerate(ts):
            yield r,i,state,t
            state.append(TOKENS[t])

def pack_int(a):
    return sum(1<<t for t in a)

def padded(a,v):
    b=np.zeros(v,dtype=np.uint8)
    b[list(a)]=1
    return b

def support_phase(dev,val,disc):
    route=[]
    compact=[]
    trace=[]
    transfer=[]
    future=[]
    for rr in (dev,val,disc):
        m=Masks(C2)
        fast=ProjectedMasks(C2)
        top_per_sample=defaultdict(int)
        for r,i,s,t in row_walk(rr):
            # separate Prefix per optimizer so the original per-state memo is not shared.
            clone=copy(s);clone.mask_interval=None
            rem=WINDOW-i
            t0=perf_counter_ns();a=m.allowed_ids(s,rem);spent=perf_counter_ns()-t0
            b=fast.allowed_ids(clone,rem)
            assert a==b and t in a
            sparse=pack_int(a)
            assert all((sparse>>q)&1==(q in a) for q in range(len(TOKENS)))
            phase=s.phase
            z=dict(source=r["source"],target=r["target"],row_id=r["row_id"],position=i,phase=phase,n=s.n,
                   covered=s.coverage_bits.bit_count(),degree_edges=len(s.words),legal=len(a),constraint_ns=spent,
                   eos=EOS in a,remaining=rem)
            trace.append(z)
            compact.append(dict(source=r["source"],target=r["target"],row_id=r["row_id"],phase=phase,
                 position=i,allowed=len(a),dense_bool_bytes=len(TOKENS),packed_uint32_bytes=4*ceil(len(TOKENS)/32),
                 categories_bytes=1 if phase=="image" else 4*ceil(len(TOKENS)/32),format_exact=True))
            transfer.append(dict(source=r["source"],position=i,row_id=r["row_id"],phase=phase,cpu_ns=spent,
                               gpu_ns="",transfer_ns="",policy="CPU until measured GPU crossover"))
            if i%11==0:
                ch=cloned(s);ch.append(TOKENS[t])
                independent=State(C2)
                for w in s.words+[TOKENS[t]]: independent.append(w)
                assert (ch.phase,ch.n,ch.covered,ch.keys,ch.duplicates)==(
                    independent.phase,independent.n,independent.covered,independent.keys,independent.duplicates)
                route.append(dict(source=r["source"],target=r["target"],row_id=r["row_id"],position=i,
                                  token=int(t),reconstructed_exact=True,scope="host encoder parity; kernel not run"))
            if i%19==0 and len(a)>1:
                # Four real legal options selected by fixed order only. Real observed token identity is never used to choose that set.
                choices=a[:4]
                t0=perf_counter_ns()
                scheduled={}
                for v in choices:
                    n=cloned(s);n.append(TOKENS[v])
                    scheduled[v]=m.allowed_ids(n,rem-1) if v!=EOS else ()
                extra=perf_counter_ns()-t0
                n=cloned(s);n.append(TOKENS[t])
                wanted=m.allowed_ids(n,rem-1) if t!=EOS else ()
                hit=t in scheduled
                assert not hit or scheduled[t]==wanted
                future.append(dict(source=r["source"],target=r["target"],row_id=r["row_id"],position=i,
                         selected=int(t),candidates=len(choices),hit=hit,extra_cpu_ns=extra,ordered_parity=True,
                         assumption="top-four ordered supports, not model top-k"))
    table(STAGES[276]/"host_shadow.csv",route)
    table(STAGES[277]/"pilot.csv",compact)
    table(STAGES[278]/"pilot.csv",future)
    table(STAGES[279]/"pilot.csv",transfer)
    table(ROOT/"P268_baseline_audit/P268_per_step_cpu_constraint.csv",trace)
    return trace

@torch.inference_mode()
def sparse_lm_head(rows):
    torch.set_num_threads(4)
    m=ar.load(CP,"cpu").eval()
    props,_=conditions()
    actual=[]
    by=defaultdict(list)
    for r in rows: by[r["target"]].append(r)
    notes=[]
    for target,rr in sorted(by.items()):
        r=min(rr,key=lambda z:z["draw"])
        seq=r["tokens"]
        ys=torch.tensor((np.array(r["condition"])-props["loc"])/props["scale"],dtype=torch.float32).reshape(1,2)
        hid=[]
        h=m.head.register_forward_pre_hook(lambda module,values: hid.append(values[0]))
        try:
            out=m(torch.tensor([[ar.BOS,*seq]]),prop=ys,sym=ys.new_zeros((1,7)))[0][0]
        finally:
            h.remove()
        X=hid[0][0,-len(out):]
        assert X.shape==(len(seq)+1,96),(X.shape,len(seq))
        mask=Masks(C2);s=new_state()
        for pos in range(len(seq)+1):
            a=mask.allowed_ids(s,WINDOW-pos)
            if pos%7==0 and a:
                pred=m.head(X[pos])
                pick=torch.tensor(a,dtype=torch.long)
                want=out[pos].index_select(0,pick)
                wg=m.head.weight.index_select(0,pick)
                got=torch.mv(wg,X[pos])
                err=float((got-want).abs().max())
                logd=float((got.double().log_softmax(-1)-want.double().log_softmax(-1)).abs().max())
                assert err<3e-5 and logd<3e-5,(r["row_id"],pos,err)
                for repeat in range(4):
                    each={0:[("ragged",lambda: torch.mv(m.head.weight.index_select(0,pick),X[pos])),
                             ("dense",lambda:m.head(X[pos]).index_select(0,pick))],
                          1:[("dense",lambda:m.head(X[pos]).index_select(0,pick)),
                             ("ragged",lambda: torch.mv(m.head.weight.index_select(0,pick),X[pos]))]}
                    durations={}
                    for key,f in each[repeat%2]:
                        t=perf_counter_ns()
                        for i in range(4): f()
                        durations[key]=(perf_counter_ns()-t)/4
                    notes.append(dict(target=target,row_id=r["row_id"],position=pos,legal=len(a),V=len(TOKENS),phase=s.phase,
                                   repeat=repeat,dense_ns=durations["dense"],ragged_ns=durations["ragged"],
                                   max_abs=err,max_logprob=logd,scope="CPU framework microbenchmark; H20 not run"))
            if pos<len(seq): s.append(TOKENS[seq[pos]])
    table(STAGES[275]/"pilot.csv",notes)
    return notes

def replay_mask(rr,kind):
    m=(ProjectedMasks if kind=="projected" else Masks)(C2,8192)
    proofs=[]
    start=perf_counter_ns()
    mask_cost=0
    requests_cost=defaultdict(Counter)
    for r,i,s,t in row_walk(rr):
        now=perf_counter_ns()
        masks=m.allowed_ids(s,WINDOW-i)
        passed=perf_counter_ns()-now
        mask_cost+=passed
        requests_cost[r["target"]]["ns"]+=passed
        requests_cost[r["target"]]["steps"]+=1
        if t not in masks:
            raise ValueError((r["row_id"],i,t))
        proofs.append(masks)
    return proofs,dict(total_ns=perf_counter_ns()-start,mask_ns=mask_cost,misses=m.misses,
       hits=m.hits,fast_calls=getattr(m,"projected",0),n=len(proofs)),requests_cost

def evaluate_cache(rr,phase):
    proof=None
    measures=[];each=[]
    for repeat in range(8):
        pair=["native","projected"]
        if Random(SEED+repeat).random()<.5:pair.reverse()
        for kind in pair:
            outputs,m,groups=replay_mask(rr,kind)
            # Same order from the original C2 reference, not just token sets.
            if proof is None: proof=outputs
            elif outputs!=proof: raise ValueError("ordered support mismatch")
            measures.append(dict(phase=phase,method=kind,repeat=repeat,**m))
            each.extend(dict(phase=phase,method=kind,repeat=repeat,target=g,**dict(x)) for g,x in groups.items())
    return measures,each

def runtime_model(trace,dev,val,disc):
    by=defaultdict(list)
    for z in trace: by[z["row_id"]].append(z)
    def profiles(rr):
        a=[]
        for r in rr:
            prefix=by[r["row_id"]]
            limit=min(24,len(prefix))
            if limit<24: continue
            regs=prefix[:limit]
            z0=regs[-1]
            initial=np.array([r["condition"][0],r["condition"][1],z0["n"],z0["covered"],
                              z0["legal"],float(z0["eos"]),np.log1p(sum(z["constraint_ns"] for z in regs))])
            remaining=prefix[limit:]
            a.append(dict(r=r,x=initial,y=float(sum(z["constraint_ns"] for z in remaining)/1e6),
                          initial_ns=int(sum(z["constraint_ns"] for z in regs)),remaining=len(remaining)))
        return a
    dt=profiles(dev);vt=profiles(val);tt=profiles(disc)
    x=np.vstack([r["x"] for r in dt]);mu=x.mean(axis=0);sd=x.std(axis=0)+1e-5
    y=np.log1p(np.array([r["y"] for r in dt])*100.)
    z=np.column_stack([np.ones(len(dt)),(x-mu)/sd])
    coef=np.linalg.solve(z.T@z+5*np.eye(z.shape[1]),z.T@y)
    estimates=[]
    observed_median=float(np.median([r["y"] for r in dt]))
    for split_,group in (("val",vt),("disc",tt)):
        for r in group:
            pred=max(0,float(np.expm1(np.r_[1,(r["x"]-mu)/sd]@coef)/100))
            estimates.append(dict(cohort=split_,row_id=r["r"]["row_id"],target=r["r"]["target"],predict_ms=pred,
                median_baseline_ms=observed_median,observed_cpu_ms=r["y"],prefix=24,n=r["x"][2],past_measured_ns=r["initial_ns"]))
    table(STAGES[281]/"pilot.csv",estimates)
    return tt,estimates

def admission(tt,estimates):
    values={r["row_id"]:r for r in estimates}
    q=[]
    for i,z in enumerate(tt):
        r=z["r"];w=values[r["row_id"]]
        q.append(dict(i=i,target=r["target"],id=r["row_id"],arrival=i//8*.8,
               risk=1+min(7,int(z["x"][2]//3)),pred=w["predict_ms"],service=w["observed_cpu_ms"]+0.01,
               valid=r["qualified"]))
    # Same deterministic offered workload. Risk units are model estimates, not measured bytes.
    out=[]
    for mode in ("fifo_slots","fifo_memory","balanced_memory"):
        pending=q[:]
        active=[]
        time=0.
        done=[]
        cap=16
        while pending or active:
            waiting=[x for x in pending if x["arrival"]<=time+1e-12]
            if mode=="balanced_memory":
                waiting.sort(key=lambda x: x["pred"]-0.50*(time-x["arrival"]))
            for x in waiting:
                if len(active)>=4:break
                used=sum(y["risk"] for _,y,_ in active)
                if mode!="fifo_slots" and used+x["risk"]>cap:continue
                pending.remove(x)
                active.append((time+x["service"],x,time))
            options=[a[0] for a in active]+[x["arrival"] for x in pending if x["arrival"]>time+1e-12]
            if not options: raise RuntimeError("scheduler lost progress")
            time=min(options)
            for a in active[:]:
                until,x,before=a
                if until<=time+1e-12:
                    active.remove(a)
                    done.append(dict(mode=mode,row_id=x["id"],target=x["target"],offered=x["arrival"],start=before,
                         completion=until,wait=before-x["arrival"],risk_units=x["risk"],valid=x["valid"],
                         scope="CPU recorded service; synthetic staged arrivals, ideal concurrent service"))
        assert len(done)==len(q)
        out+=done
    table(STAGES[283]/"pilot.csv",out)

def budget_alloc(dev,disc):
    group=defaultdict(list)
    for r in disc:
        group[r["target"]].append(r)
    for g in group.values():g.sort(key=lambda r:r["draw"])
    keys=sorted(group)
    prior =(sum(r["joint"] for r in dev)+1)/(len(dev)+2)
    bests=[]
    per=[]
    for seed in range(12):
        rng=Random(SEED+seed)
        order=keys.copy();rng.shuffle(order)
        for strategy in ("equal","quota_risk"):
            count=Counter();seen=defaultdict(set);hits=Counter();cost=Counter()
            for i in range(len(keys)*4):
                choices=[k for k in order if count[k]<len(group[k])]
                if i<len(keys) or strategy=="equal":
                    key=min(choices,key=lambda c:(count[c],order.index(c)))
                else:
                    def score(k):
                        # Initial fair floor, then posterior yield per actual past work.
                        n=count[k]
                        reward=(hits[k]+2*prior)/(n+2)
                        price=(cost[k]+2*128)/(n+2)
                        uncertainty=.05/np.sqrt(n+1)
                        return (reward+uncertainty)/price
                    key=max(choices,key=score)
                r=group[key][count[key]]
                uniq=(r["geom"] is not None and r["e3"] not in seen[key])
                reward=bool(r["joint"] and uniq)
                if r["qualified"]:seen[key].add(r["e3"])
                hits[key]+=reward;count[key]+=1;cost[key]+=len(r["tokens"])+int(r["status"]=="EOS")
                per.append(dict(seed=seed,strategy=strategy,slot=i,target=key,row_id=r["row_id"],
                    reward=reward,logical_cost=len(r["tokens"])+int(r["status"]=="EOS"),p96_s=r["wall_s"]))
            bests.append(dict(seed=seed,strategy=strategy,n_requests=sum(count.values()),hits=sum(hits.values()),
                  min_allocated=min(count.values()),max_allocated=max(count.values()),logical_tokens=sum(cost.values()),
                  scope="fixed 48 historical candidates; Token and P96 costs not matched"))
    table(STAGES[284]/"pilot.csv",bests);table(STAGES[284]/"chosen_requests.csv",per)

def old_batch_replay():
    path=EXP/"P107_c2_aware_active_row_scheduling/reports/P107_per_request_latency.csv"
    groups=defaultdict(dict)
    with path.open() as f:
        for r in csv.DictReader(f):
            if r["replicate"]=="smoke" or r["arm"] not in ("B1","B2","B3"):continue
            groups[(r["replicate"],r["request_id"])][r["arm"]]=r
    out=[]
    for (rep,rid),rr in groups.items():
        if set(rr)!={"B1","B2","B3"}:continue
        base=rr["B2"]
        out.append(dict(repeat=rep,request=rid,logical_tokens=int(base["logical_tokens"]),
          B1_latency_s=float(rr["B1"]["completion_s"]),B2_latency_s=float(base["completion_s"]),
          B3_latency_s=float(rr["B3"]["completion_s"]),B3_B2_delta_s=float(rr["B3"]["completion_s"])-float(base["completion_s"]),
          scope="old actual B1/B2/B3 same request, not new rollout or new policy"))
    assert len(out)>=240
    table(STAGES[280]/"historical_batch_replay.csv",out)

if __name__=="__main__":
    frozen()
    started=perf_counter()
    dev,_=dataset("dev");val,_=dataset("val");disc,_=dataset("disc")
    old_batch_replay()
    trace=support_phase(dev,val,disc)
    notes=sparse_lm_head(val)
    rep,per=evaluate_cache(disc,"discovery")
    table(STAGES[282]/"pilot.csv",rep)
    table(STAGES[282]/"per_target.csv",per)
    z,s=runtime_model(trace,dev,val,disc)
    admission(z,s)
    budget_alloc(dev,disc)
    save(ROOT/"logs/infra_receipt.json",dict(seconds=perf_counter()-started,cpu=True,steps=len(trace),
                                     sparse_rows=len(notes),request_cases=sum(len(v) for v in (dev,val,disc))))
    print("I07–I16 CPU pilots complete",flush=True)
