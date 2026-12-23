"""Independent replay parser, boundary-directed tests, certificates and risk filter."""
from collections import Counter, defaultdict
from itertools import product
from math import ceil
from random import Random
from statistics import median
from time import perf_counter, perf_counter_ns
import hashlib
import struct

import numpy as np
from scipy.stats import beta
from lab268 import *
from infra_pilots import row_walk,pack_int

def reverse_label(t):
    return "".join({"-":"+","+":"-","o":"o"}[c] for c in t)

def parse_words(words):
    """Parse without calling the incremental C2 transition or its allowed routine."""
    header=[]
    n=0
    stage="header"
    endpoints=[]
    nodes=set()
    edges=[]
    for w in words:
        if w=="<":
            if stage!="edge" or len(nodes)!=n: raise ValueError("premature EOS")
            stage="ended"
            continue
        if stage=="ended": raise ValueError("token after EOS")
        if stage=="header":
            prefix="".join(header)
            if w in C2.elements and prefix in C2.headers:
                n=1;stage="atoms"
            elif w in C2.header_children[prefix]:
                header.append(w)
            else: raise ValueError("bad header")
        elif stage=="atoms" and w in C2.elements:
            n+=1
        elif stage=="image":
            if w not in C2.labels: raise ValueError("bad translation")
            u,v=endpoints
            edges.append((u,v,w) if u<=v else (v,u,reverse_label(w)))
            nodes.update(endpoints)
            endpoints.clear();stage="edge"
        else:
            if w not in C2.indices or not 0<=C2.indices[w]<n: raise ValueError("bad endpoint")
            endpoints.append(C2.indices[w])
            stage="second" if len(endpoints)==1 else "image"
    if n>len(C2.indices):raise ValueError("endpoint vocabulary exceeded")
    return stage,"".join(header),n,nodes,tuple(endpoints),edges

def lower(m):
    return 3*ceil(max(m,0)/2)

def reference_mask(parsed,b):
    phase,h,n,covered,waiting,_=parsed
    if phase=="ended":return {EOS}
    ids=C2.indices
    missing=n-len(covered)
    allowed=set()
    def push(words): allowed.update(C2.stoi[t] for t in words)
    if phase=="header":
        if h in C2.headers and b>=4:push(C2.elements)
        push(w for w in C2.header_children[h] if b>=5+C2.header_distance[h+w])
    elif phase in ("atoms","edge"):
        if phase=="atoms" and n<len(ids) and b>=1+lower(missing+1):push(C2.elements)
        if phase=="edge" and not missing:allowed.add(EOS)
        push(w for w,u in ids.items() if u<n and b>=3+lower(missing-int(u not in covered)-1))
    elif phase=="second":
        push(w for w,v in ids.items() if v<n and b>=2+lower(missing-len(set((*waiting,v))-covered)))
    elif phase=="image":
        if b>=1+lower(missing-len(set(waiting)-covered)):push(C2.labels)
    else:raise ValueError(phase)
    return allowed

def check_spec(rr):
    result=[]
    m=new_mask()
    causes=Counter()
    for r,i,s,t in row_walk(rr):
        z=parse_words(s.words)
        x=tuple([s.u] if s.phase=="second" else [s.u,s.v] if s.phase=="image" else [])
        assert z[0]==s.phase and z[1]==s.header and z[2]==s.n and z[3]==s.covered and z[4]==x
        assert set(z[5])==s.keys and len(z[5])-len(s.keys)==s.duplicates
        b=WINDOW-i
        assert reference_mask(z,b)==set(m.allowed_ids(s,b)) and t in reference_mask(z,b)
        causes[s.phase]+=1
    result.append(dict(kind="real frozen prefix",checks=sum(causes.values()),false_accept=0,false_reject=0,domain=str(dict(causes))))
    # Bounded independent relational check includes all states in the chosen token universe.
    toy=[C2.stoi[t] for t in ("C","O","0","1","2","+oo","o+o","ooo","<")]
    stack=[((),6)]
    checked=0
    while stack:
        seq,b=stack.pop()
        s=state_at(seq)
        z=parse_words([TOKENS[t] for t in seq])
        assert set(m.allowed_ids(s,b))==reference_mask(z,b)
        checked+=1
        if b and z[0]!="ended":
            for t in set(toy)&reference_mask(z,b):
                nxt=state_at((*seq,t))
                if nxt.n<=3:
                    stack.append(((*seq,t),b-1))
    result.append(dict(kind="exhaustive subalphabet",checks=checked,false_accept=0,false_reject=0,
                       domain="n≤3/length≤6; bounded evidence, not a Lean proof or native geometry proof"))
    table(STAGES[285]/"pilot.csv",result)
    return result

def faultsets(parsed,b,original):
    phase,head,n,c,waiting,edges=parsed
    u=waiting[0] if waiting else None
    prefix=set(original)
    altered={}
    def add(key,x,yes):
        if yes:altered[key]=prefix|{x}
    def remove(key,words):
        words=set(words)&prefix
        if words:altered[key]=prefix-words
    add("premature_eos",EOS,phase=="edge" and len(c)<n)
    add("one_past_end",C2.stoi[str(n)] if n<len(C2.indices) else EOS,
        phase in ("second","edge") and n<len(C2.indices))
    if phase=="second":remove("no_self_reference",{C2.stoi[str(u)]})
    if phase=="image" and waiting[0]==waiting[1]:
        remove("no_nonzero_self_image",[C2.stoi[x] for x in C2.labels if x!="ooo"])
    if phase!="header":
        low=reference_mask(parsed,b-1)
        if low!=prefix:altered["remaining_off_by_one"]=low
    if phase=="image" and len(edges)>=1 and any(e[:2]==tuple(sorted(waiting)) for e in edges):
        remove("multi_edge_rejected",[C2.stoi[x] for x in C2.labels])
    if phase=="edge" and len(c)==n and len(edges)>1:
        remove("late_eos_overrestriction",{EOS})
    return {k:(bool(v-prefix),bool(prefix-v)) for k,v in altered.items() if v!=prefix}

def seed_pool(rr):
    corpus=[]
    m=new_mask()
    for r,i,s,t in row_walk(rr):
        if i%2:continue
        z=parse_words(s.words)
        b=WINDOW-i
        if i%10==0 and s.phase!="header":
            # Stress both far and boundary budgets using only the public budget inequality.
            for min_budget in (1,2,3,4):
                corpus.append(dict(row_id=r["row_id"],target=r["target"],seq=tuple(s.words),parsed=z,
                                   b=min_budget,sig=(s.phase,min_budget,len(s.covered)==s.n,
                                       z[4][0]==z[4][1] if len(z[4])==2 else False)))
        corpus.append(dict(row_id=r["row_id"],target=r["target"],seq=tuple(s.words),parsed=z,
                           b=b,sig=(s.phase,99,len(s.covered)==s.n,
                               z[4][0]==z[4][1] if len(z[4])==2 else False)))
    return corpus

def fuzz(rr,stage,scope):
    t0=perf_counter()
    corpus=seed_pool(rr)
    c=defaultdict(list)
    for z in corpus:c[z["sig"]].append(z)
    cases=[]
    witnesses={}
    for seed in range(8):
        rng=Random(SEED+seed)
        samples_random=rng.sample(corpus,192)
        labels=list(sorted(c))
        rng.shuffle(labels)
        # Strong template control stratifies by grammar phase and tight/loose budget only.
        plain=defaultdict(list)
        for z in corpus:plain[z["sig"][:2]].append(z)
        sorted_plain=sorted(plain)
        template=[rng.choice(plain[sorted_plain[j%len(sorted_plain)]]) for j in range(192)]
        # Additional crossed relation states (coverage × self-image × tight budget).
        enriched=[rng.choice(c[labels[j%len(labels)]]) for j in range(192)]
        for name,tests in (("random",samples_random),("template",template),("topology",enriched)):
            found={}
            start=perf_counter_ns()
            for i,z in enumerate(tests):
                m=reference_mask(z["parsed"],z["b"])
                result=faultsets(z["parsed"],z["b"],m)
                for f,pair in result.items():
                    if f in found:continue
                    found[f]=i+1
                    witnesses.setdefault(f,dict(first_scope=scope,seed=seed,method=name,index=i+1,b=z["b"],
                         sample=z["row_id"],prefix=list(z["seq"]),false_accept=pair[0],false_reject=pair[1]))
            cases.append(dict(scope=scope,seed=seed,method=name,requests=192,states=len({z["sig"] for z in tests}),
                            found16=sum(i<=16 for i in found.values()),found48=sum(i<=48 for i in found.values()),
                            found192=len(found),work_ns=perf_counter_ns()-start))
    for f,w in witnesses.items():
        seq=w["prefix"]
        whether=True
        while whether:
            whether=False
            h,head,n,_,_,e=parse_words(seq)
            # Only remove a previously completed periodic event.
            start_i=next((i for i,x in enumerate(seq) if x in C2.elements),len(seq))+n
            for i in range(start_i,start_i+len(e)*3,3):
                z=seq[:i]+seq[i+3:]
                try:
                    p=parse_words(z)
                    if f not in faultsets(p,w["b"],reference_mask(p,w["b"])):continue
                except ValueError:continue
                seq=z;whether=True;break
        w["reduced_prefix"]=seq
    table(stage/("pilot.csv" if scope=="discovery" else "I18_independent_mutants.csv"),cases)
    save(stage/("mutant_witnesses.json" if scope=="discovery" else "I18_independent_mutant_witnesses.json"),witnesses)
    return dict(seconds=perf_counter()-t0,tests=len(cases)*192,mutants=len(witnesses),scope=scope)

def cert_encode(s,b,t,a):
    phases={"header":0,"atoms":1,"edge":2,"second":3,"image":4,"ended":5}
    args=(phases[s.phase],s.n,s.coverage_bits,-1 if s.phase not in ("second","image") else s.u,
                       -1 if s.phase!="image" else s.v,b,t)
    header=struct.pack("=BBIbbHH",*args)
    # Hash the past prefix as binding, verify contents independently below.
    pos=hashlib.blake2s(" ".join(s.words).encode(),digest_size=12).digest()
    return header+pos+pack_int(a).to_bytes(ceil(len(TOKENS)/8),"little")

def cert_check(z,words,b,t):
    header=struct.calcsize("=BBIbbHH")
    if len(z)!=header+12+ceil(len(TOKENS)/8):return False
    a=parse_words(words)
    p,h,n,cover,wait,e=a
    ph={"header":0,"atoms":1,"edge":2,"second":3,"image":4,"ended":5}
    wanted=(ph[p],n,sum(1<<x for x in cover),wait[0] if wait else -1,wait[1] if len(wait)>1 else -1,b,t)
    if struct.unpack("=BBIbbHH",z[:header])!=wanted:return False
    if hashlib.blake2s(" ".join(words).encode(),digest_size=12).digest()!=z[header:header+12]:return False
    a=reference_mask(a,b)
    return t in a and int.from_bytes(z[header+12:],"little")==pack_int(a)

def certify(rr):
    out=[]
    m=new_mask()
    for r,i,s,t in row_walk(rr):
        if i%17:continue
        b=WINDOW-i
        t0=perf_counter_ns()
        a=m.allowed_ids(s,b)
        cost=perf_counter_ns()-t0
        t0=perf_counter_ns()
        packet=cert_encode(s,b,t,a)
        encoded=perf_counter_ns()-t0
        t0=perf_counter_ns()
        ok=cert_check(packet,s.words,b,t)
        verify=perf_counter_ns()-t0
        h=bytearray(packet)
        for k in (0,6,len(packet)-1):
            h[k]^=1
            assert not cert_check(bytes(h),s.words,b,t)
            h[k]^=1
        t0=perf_counter_ns()
        expected=reference_mask(parse_words(s.words),b)
        full=perf_counter_ns()-t0
        assert ok and expected==set(a)
        out.append(dict(target=r["target"],row_id=r["row_id"],position=i,bytes=len(packet),full_parse_ns=full,
                 native_mask_ns=cost,generate_ns=encoded,verify_ns=verify,mutation_rejected=3))
    table(STAGES[287]/"pilot.csv",out)
    return len(out)

def simple_features(r):
    z=parse_words([TOKENS[t] for t in r["tokens"]])
    p,h,n,c,wait,edges=z
    nc=max(n,1)
    return np.array([1.,n,len(edges)/nc,(len(edges)-len(set(edges)))/nc,
           sum(u==v for u,v,t in edges)/nc,len(c)/nc,float(r["c2"])])

def interval(k,n):
    if n<=0:return 1.
    return 1. if k==n else float(beta.ppf(.95,k+1,n-k))

def hierarchy(dev,val,disc):
    # Existing native+C2 selection is the compulsory comparator, candidate sees only admitted rows.
    dev=[r for r in dev if r["native"] and r["c2"]]
    a=np.vstack([simple_features(r) for r in dev])
    y=np.array([1.-r["qualified"] for r in dev])
    m=np.r_[0.,a[:,1:].mean(axis=0)]
    std=np.r_[1.,a[:,1:].std(axis=0)+1e-6]
    a=(a-m)/std
    coef=np.zeros(a.shape[1])
    for _ in range(72):
        coef-=.07*(a.T@(1/(1+np.exp(-a@coef))-y)/len(y)+.1*coef)
    def score(r):
        return float(((simple_features(r)-m)/std)@coef)
    locked={}
    for key,selector in (("cheap_geometry_proxy",score),("short_length",lambda r:-len(r["tokens"]))):
        v=np.array([selector(r) for r in val if r["native"] and r["c2"]])
        locked[key]=[float(np.quantile(v,q)) for q in (.95,.90,.80,.70)]
    save(STAGES[288]/"policy_lock.json",locked)
    out=[]
    selections=[]
    for phase,rr in (("val",val),("disc",disc)):
        group=[r for r in rr if r["native"] and r["c2"]]
        for key,selector in (("cheap_geometry_proxy",score),("short_length",lambda r:-len(r["tokens"])),
                            ("all",lambda r:-np.inf)):
            for slot,lim in enumerate(locked.get(key,[0])):
                rr0=[r for r in group if selector(r)>lim]
                misses=[r for r in rr0 if r["qualified"]]
                event_targets=len({r["target"] for r in misses})
                k=len({r["target"] for r in rr})
                e3_valid={(r["target"],r["e3"]) for r in group if r["qualified"]}
                rr0_ids={r["row_id"] for r in rr0}
                e3_ret={(r["target"],r["e3"]) for r in group if r["qualified"] and r["row_id"] not in rr0_ids}
                setup=[]
                lost_jobs=set((r["text"],r["reconstruction_seed"]) for r in rr0)-set(
                    (r["text"],r["reconstruction_seed"]) for r in group if r["row_id"] not in rr0_ids)
                uniq_jobs={}
                for r in rr0:
                    j=(r["text"],r["reconstruction_seed"])
                    if j in lost_jobs: uniq_jobs[j]=float(r["wall_s"] or 0)
                    selections.append(dict(cohort=phase,method=key,threshold=slot,row_id=r["row_id"],
                         target=r["target"],previous_qualified=r["qualified"],cache_job_dropped=j in lost_jobs))
                out.append(dict(cohort=phase,method=key,threshold=slot,targets=k,baseline_requests=len(group),
                    rejected=len(rr0),unique_jobs_avoided=len(lost_jobs),seconds_avoided=sum(uniq_jobs.values()),
                    qualified_dropped=len(misses),unique_qualified_lost=len(e3_valid-e3_ret),false_reject_targets=event_targets,
                    cp95_upper=interval(event_targets,k),qualifying_gate=(interval(event_targets,k)<=.1 and len(lost_jobs)>=.1*len(group))))
    table(STAGES[288]/"pilot.csv",out)
    table(STAGES[288]/"rejected_requests.csv",selections)
    return out

if __name__=="__main__":
    frozen()
    t=perf_counter()
    d,_=dataset("dev");v,_=dataset("val");z,_=dataset("disc")
    q=check_spec(d+v+z)
    f=fuzz(z,STAGES[286],"discovery")
    c=certify(z)
    h=hierarchy(d,v,z)
    save(ROOT/"logs/reliability_receipt.json",dict(cpu_s=perf_counter()-t,check_spec=q,fuzz=f,certificates=c,risk_comparisons=len(h)))
    print("I17–I20 complete",flush=True)
