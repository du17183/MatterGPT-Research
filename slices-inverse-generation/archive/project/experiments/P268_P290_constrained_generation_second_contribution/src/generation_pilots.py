"""Finite-horizon controls on archived prefixes and frozen MatterGPT distributions."""
from collections import Counter, defaultdict, deque
from itertools import combinations
from math import log
from random import Random
from time import perf_counter
import torch
import numpy as np
from lab268 import *

def ids(s,k,m):
    return m.allowed_ids(s,k)

def append(s,t):
    m=cloned(s)
    m.append(TOKENS[t])
    return m

def terminal(s):
    return s.phase=="edge" and s.n==len(s.covered) and C2.native(" ".join(s.words))

def coverage_floor(s):
    missing=s.n-len(s.covered)
    if s.phase=="header":
        return 1 + 3 + 1 if s.header in C2.headers else 99
    if s.phase in ("unknown","ended"):
        return 99
    if s.phase=="image":
        need=(set([s.u,s.v])-s.covered)
        return 1+3*((max(0,missing-len(need))+1)//2)+1
    if s.phase=="second":
        cover=int(s.u not in s.covered)+int(missing>int(s.u not in s.covered))
        return 2+3*((max(0,missing-cover)+1)//2)+1
    return 3*((missing+1)//2)+1

def reachable(s,steps,method,limit=600):
    pool=deque([(cloned(s),steps)])
    expanded=0
    m=new_mask()
    while pool:
        if expanded>=limit:
            return "UNKNOWN",expanded
        x,t=pool.popleft() if method=="bfs" else pool.pop()
        expanded+=1
        if t<1 or (method=="bounded" and x.phase!="header" and coverage_floor(x)>t):
            continue
        ws=ids(x,t,m)
        if EOS in ws and terminal(x):
            return "YES",expanded
        if t>1:
            for tok in ws:
                if tok!=EOS: pool.append((append(x,tok),t-1))
    return "NO",expanded

def graph_events(ts):
    q=state_at(ts)
    pieces=q.words
    n=q.n
    if q.phase!="edge" or n==0:
        return None
    h=0
    head=""
    for x in pieces:
        if x in C2.elements: break
        h+=1;head+=x
    atoms=tuple(pieces[h:h+n])
    es=pieces[h+n:]
    if len(es)%3: return None
    events=[(int(es[i]),int(es[i+1]),es[i+2]) for i in range(0,len(es),3)]
    return head,atoms,events

def score_symbol_pool(rows):
    by=defaultdict(list)
    for r in rows:
        by[r["target"]].append(r)
    for target, rr in sorted(by.items()):
        # Fixed selection by request id, no endpoint success filter.
        yield target,min(rr,key=lambda r:r["draw"]),sorted(rr,key=lambda r:r["draw"])

def lookup_particle(p,method):
    probs=np.array(p,dtype=float)
    if probs.sum()==0:
        return probs
    p=probs/probs.sum()
    if method=="top_p":
        ix=np.argsort(-p,kind="stable")
        ok=1+np.searchsorted(np.cumsum(p[ix]),.9)
        keep=np.zeros(len(p),dtype=bool);keep[ix[:ok]]=True
        p[~keep]=0.
        p/=p.sum()
    if method=="greedy":
        ix=int(np.argmax(p));p[:]=0.;p[ix]=1.
    return p

def ess(weights):
    ws=np.asarray(weights,dtype=float)
    return float(ws.sum()**2/(ws**2).sum()) if (ws**2).sum() else 0.

def tv(a,b):
    if sum(a)==0 or sum(b)==0: return None
    return float(abs(np.array(a)/sum(a)-np.array(b)/sum(b)).sum()/2)

@torch.inference_mode()
def trailing(rows):
    torch.set_num_threads(4)
    m=ar.load(CP,"cpu").eval()
    prop,_=conditions()
    table0=[]
    full=[]
    for target,r,rr in score_symbol_pool(rows):
        t=perf_counter()
        seq=r["tokens"]
        if len(seq)<4 or state_at(seq[:-1]).phase!="image":
            table0.append(dict(target=target,request=r["row_id"],status="NO_TAIL",model_calls=0))
            continue
        pref=seq[:-1]
        s=state_at(pref)
        y=torch.Tensor((np.array(r["condition"])-prop["loc"])/prop["scale"]).reshape(1,2)
        x=torch.tensor([[ar.BOS,*pref]])
        last=m(x,prop=y,sym=y.new_zeros((1,7)))[0][0,-1,:].double().softmax(-1).numpy()
        acts=list(ordered(s,2))
        # at most 27 image labels, then EOS only
        xx=torch.tensor([[ar.BOS,*pref,u] for u in acts])
        pp=y.repeat(len(acts),1)
        nextp=m(xx,prop=pp,sym=pp.new_zeros((len(acts),7)))[0][:,-1,:].double().softmax(-1).numpy()
        compat=np.array([terminal(append(s,u)) for u in acts],dtype=float)
        oracle=last[acts]*nextp[:,EOS]*compat
        q=lookup_particle(last[acts],"all")
        local_success=float(np.dot(q,compat))
        rng=np.random.default_rng(SEED+int(campaign.key(target)[:8],16))
        empirical_efg=rng.binomial(8,np.clip(nextp[:,EOS]*compat,0,1))/8
        est=last[acts]*empirical_efg
        # Two-step importance sampling over C2 grammar proposal. Count rejections as zero.
        selection=rng.choice(len(acts),size=64,p=q)
        weights=oracle[selection]/q[selection]
        bins=np.bincount(selection,weights=weights,minlength=len(acts))
        h=float(-(q*np.log(np.maximum(q,1e-300))).sum())
        top=lookup_particle(q,"top_p")
        gr=lookup_particle(q,"greedy")
        # Fixed causal policy per prereg extension. Tail must be forced to EOS.
        policy=gr if h<=1.0 else top
        best=float(np.dot(policy,compat))
        knots=dict(target=target,request=r["row_id"],choices=len(acts),viable=int(sum(compat)),status="TWO_STEP_FROZEN",
            local_native_prob=local_success,weighted_true_mass=float(oracle.sum()),mc_Brier=float(np.mean((empirical_efg-nextp[:,EOS]*compat)**2)),
            mc_tv=tv(est,oracle),local_tv=tv(q,oracle),smc_tv=tv(bins,oracle),
            smc_ess=ess(weights),static_greedy=float(np.dot(gr,compat)),static_top_p=float(np.dot(top,compat)),
            dynamic_prob=best,legal_entropy=h,native_reference=bool(r["native"]),model_calls=2,cpu_seconds=perf_counter()-t)
        table0.append(knots)
        full.append(dict(target=target,request=r["row_id"],tokens=acts,base_first=last[acts].tolist(),
            base_full_first=last.tolist(),base_eos_next=nextp[:,EOS].tolist(),native_horizon=compat.tolist(),
            conditioned_oracle_mass=oracle.tolist(),monte_carlo_horizon=empirical_efg.tolist(),
            particle_indices=selection.tolist(),importance_weights=weights.tolist()))
    return table0,full

def main():
    frozen()
    tm=perf_counter()
    dev,_=dataset("dev")
    val,_=dataset("val")
    rows0,trace=trailing(val)
    save(STAGES[270]/"exact_tail_predictions.json",trace)
    for st in (270,271,274):
        table(STAGES[st]/"pilot.csv",rows0)
    c=[]
    draft=[]
    rollback=[]
    for _,r,rr in score_symbol_pool(dev):
        ts=r["tokens"]
        if len(ts)<4: continue
        for offset in (0,1,2,3):
            pref=ts[:len(ts)-offset] if offset else ts
            h=offset+1
            s=state_at(pref)
            t=perf_counter()
            v,ns=reachable(s,h,"bfs")
            vf1,na=reachable(s,h,"bounded")
            assert "UNKNOWN" in {v,vf1} or v==vf1,(r["row_id"],h,v,vf1,s.phase)
            c.append(dict(target=r["target"],request=r["row_id"],state=s.phase,horizon=h,
              oracle=v,success=vf1,bfs_nodes=ns,solver_nodes=na,seconds=perf_counter()-t))
        # Reuse an actually sampled but different draft from the same conditional pool.
        q=graph_events(ts)
        others=[x for x in rr if x["row_id"]!=r["row_id"] and x["c2"]]
        def key_of(parsed):
            if parsed is None: return None
            h,a,e=parsed
            return h,a,sorted(normalized(i,j,t) for i,j,t in e)
        if q is not None:
            hdr,atoms,edges=q
            canonical=[w for w in state_at(ts).words[:len(state_at(ts).words)-3*len(edges)]]
            es=[normalized(i,j,t) if i!=j else (i,j,t) for i,j,t in reversed(edges)]
            for i,j,t in es: canonical+=list(map(str,(i,j,t)))
            encoded=[C2.stoi[w] for w in canonical]
            c1=key_of(graph_events(encoded))==key_of(q)
            native=C2.native(" ".join(canonical)) if c1 else False
            draft.append(dict(target=r["target"],request=r["row_id"],multiedge=len(set(edges))<len(edges),
                self_images=sum(i==j for i,j,t in edges),edge_count=len(edges),graph_roundtrip=c1,
                alternate_native=native,archived_bok_any=any(key_of(graph_events(x["tokens"]))==key_of(q) for x in others),
                status="teacher replay, no new draft-conditioned generation"))
            assert c1
        pool_bad=[x for x in rr if not x["qualified"]]
        for fail in pool_bad:
            def prefix(a,b):
                d=0
                for x,y in zip(a,b):
                    if x!=y:break
                    d+=1
                return d
            ok=[x for x in rr if x["qualified"] and x["geom"]!=fail["geom"]]
            max_common=max((prefix(fail["tokens"],x["tokens"]) for x in ok),default=0)
            rollback.append(dict(target=r["target"],request=fail["row_id"],failure=fail["backend_state"],
              full_tokens=len(fail["tokens"]),matched_successes=len(ok),longest_archived_success_prefix=max_common,
              fixed_last_12_retainable=max_common>=max(1,len(fail["tokens"])-12),
              half_retainable=max_common>=len(fail["tokens"])//2,
              causal_earliest_fault="not identified from terminal output"))
    table(STAGES[269]/"pilot.csv",c)
    table(STAGES[272]/"pilot.csv",rollback)
    table(STAGES[273]/"pilot.csv",draft)
    save(ROOT/"logs/generation_receipt.json",dict((str(st),len(v)) for st,v in
        ((269,c),(270,rows0),(271,rows0),(272,rollback),(273,draft),(274,rows0)))|
        dict(seconds=perf_counter()-tm,cuda=False,scope="actual frozen model short-tail and archived request replay, zero new CIF endpoints"))
    print("I01–I06 complete",flush=True)
if __name__=="__main__":
    main()
