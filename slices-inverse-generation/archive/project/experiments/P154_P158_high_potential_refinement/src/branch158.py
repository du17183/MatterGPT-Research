"""Path intervention at a frozen C2 state using physically cloned KV rows."""
from collections import Counter, defaultdict
from copy import copy
import hashlib
import sys
from time import monotonic

import numpy as np
import torch
from core158 import DATA, MAN, INIT, P, identity, read, save, sha, table
from codecs153 import C2, EOS, TOKENS, WINDOW, INDEX
from extend158 import guard_for
from mask30 import Masks, Prefix
from b2_prompt import PromptCache, ScopedScheduler
from kv_cache_compaction import SlotKV
from request_state_manager import stream


def cut_prefix(r):
    prefix=r["prompt"]
    seq=r["token_ids"]
    if seq[:len(prefix)]!=prefix:
        raise ValueError("Historical prompt mismatch")
    state=Prefix(C2)
    masks=Masks(C2)
    for j, token in enumerate(seq[:min(WINDOW-23,r["logical_tokens"])]):
        if token not in masks.allowed_ids(state,WINDOW-j):
            return None
        if token==EOS:
            return None
        state.append(TOKENS[token])
        n=j+1
        if n>=len(prefix)+48 and state.phase=="edge":
            legal=masks.allowed_ids(state,WINDOW-n)
            if not any(i!=EOS for i in legal):
                continue
            q=seq[:n]
            assert WINDOW-n>=24
            return dict(tokens=q,source=r["record_id"],source_rng=r["rng"],source_request=r["request_id"],
                        n=n,edge_count=(n-len(prefix)+1)//3,nodes=state.n,
                        missing=state.n-state.coverage_bits.bit_count(),eos_allowed=EOS in legal,
                        alternatives=len(legal)-(EOS in legal),state_phase=state.phase,
                        prefix_sha256=identity(" ".join(map(str,q))))
    return None


def plan():
    base=P[116]
    paths=(base/"manifests/test_targets.json",base/"data/test/generated.json")
    rs=read(paths[1])
    panel={p["target_id"]:p for p in read(paths[0])}
    comps=sorted({r["composition"] for r in rs if r["policy"]=="C2"},key=lambda c:identity("N03 hidden|"+c))
    assert len(comps)==128
    held=set(comps[64:])
    groups=defaultdict(list)
    rejections=Counter()
    for r in rs:
        if r["policy"]!="C2" or r["training_seed"]!=9301 or r["composition"] not in held:
            continue
        q=cut_prefix(r)
        if q is not None:
            groups[r["target_id"]].append(q)
        else:
            rejections["no_eligible_stage"]+=1
    candidates=[]
    for target in sorted(panel,key=lambda t:identity("P157|targets|"+t)):
        if target not in groups:continue
        options={}
        for row in sorted(groups[target],key=lambda z:identity("P157|prefix|"+z["source"])):
            options.setdefault(tuple(row["tokens"]),row)
        if len(options)>=2:
            candidates.append(dict(panel[target],prefixes=list(options.values())[:2]))
        else:
            rejections["insufficient_distinct_prefixes"]+=1
    assert len(candidates)>=32 and len({x["composition"] for x in candidates[:32]})==32
    save(MAN/"branch_plan.json",dict(sources={str(p):sha(p) for p in paths},
         source_pool=len(candidates),excluded=dict(rejections),targets=candidates[:32],
         rule="First complete edge after at least 48 post-prompt raw tokens and at least 24 positions left. Two distinct paths selected by SHA only."))
    print(len(candidates),rejections,flush=True)
    return candidates[:32]


class SharedPromptCache(PromptCache):
    def __init__(self,service,share=True):
        super().__init__(service)
        self.share=share
        self.physical_calls=0
        self.clone_bytes=0
        self.clone_rows=0
        self.clone_s=0.0
        self.logit_snapshots=[]

    def prefill(self,slots,prop,sym):
        # SlotKV K/V position 0 is the condition. Position j+1 is B2
        # with token at j-1. The last supplied token awaits the first suffix call.
        jobs=[self.service.jobs[self.service.registry.owners[i]] for i in slots]
        prompts=[r.spec.get("prompt",[]) for r in jobs]
        groups={}
        for j,r in enumerate(jobs):
            key=(tuple(prompts[j]),tuple(r.spec["condition"].items()),r.spec["target_system"])
            if not self.share:
                key=(key,r.identity)
            groups.setdefault(key,[]).append(j)
        representative=[js[0] for js in groups.values()]
        select=torch.as_tensor(representative,device=prop.device,dtype=torch.long)
        SlotKV.prefill(self,[slots[j] for j in representative],prop.index_select(0,select),sym.index_select(0,select))
        self.physical_calls+=1
        for k in range(max(map(len,prompts))):
            rr=[j for j in representative if k<len(prompts[j])]
            vv=torch.tensor([[prompts[j][k-1] if k else self.service.bos] for j in rr],device=prop.device)
            SlotKV.decode(self,[slots[j] for j in rr],[k]*len(rr),vv)
            self.physical_calls+=1
            self.prompt_row_tokens+=len(rr)
        start=monotonic()
        for refs in groups.values():
            j,*sisters=refs
            for sister in sisters:
                n=len(prompts[j])+1
                for k,v in self.storage.values():
                    for buf in (k,v):
                        buf[slots[sister],:,:n].copy_(buf[slots[j],:,:n])
                        self.clone_bytes+=buf[slots[j],:,:n].numel()*buf.element_size()
                self.clone_rows+=1
            # Recreate one C2 state and copy *all* mutable fields per sibling.
            owner=jobs[j]
            for token in prompts[j]:
                if token not in self.service.masks.allowed_ids(owner.prefix,WINDOW-owner.position):
                    raise ValueError("Prompt token violates frozen C2")
                owner.prefix.append(self.service.g.itos[token])
                owner.generated.append(token)
            for sister in sisters:
                other=jobs[sister]
                other.prefix=copy(owner.prefix)
                other.prefix.words=list(owner.prefix.words)
                other.prefix.keys=set(owner.prefix.keys)
                other.prefix.covered=set(owner.prefix.covered)
                other.generated=list(owner.generated)
        if self.service.device.type=="cuda":
            torch.cuda.synchronize(self.service.device)
        self.clone_s+=monotonic()-start


def request_pack(panel,arm):
    from infer146 import request
    for j,t in enumerate(panel):
        q=[]
        for d in range(8):
            r=request(t,"p157_heldout_branch",arm,"center",d,8*j+d)
            r["training_seed"]=9301
            r["initial_prompt_length"]=len(r["prompt"])
            if arm=="S2":
                z=t["prefixes"][d//4]
                r.update(prompt=z["tokens"],branch_source=z["source"],branch_prefix_sha=z["prefix_sha256"],
                         branch_prefix_index=d//4,registered_prefix_sha256=r["prompt_sha256"])
                r["prompt_sha256"]=z["prefix_sha256"]
                assert r["rng"]!=z["source_rng"]
            q.append(r)
        yield q


def run_target(rows,m,g,c,guard,share,trace=False):
    s=ScopedScheduler(m,g,c,"cuda",trace=trace)
    s.cache=SharedPromptCache(s,share)
    for r in rows:
        s.submit_request(r)
    torch.cuda.synchronize()
    start=monotonic()
    while s.waiting or s.active:
        if s.iteration%24==0:guard.check()
        s.schedule_iteration()
    torch.cuda.synchronize()
    timings=s.collect_metrics()
    measured=dict(wall_s=monotonic()-start,physical_prefill_calls=s.cache.physical_calls,
                  prefill_rows=s.cache.prompt_row_tokens,physical_suffix_calls=len(timings["iterations"]),
                  suffix_rows=sum(r["physical_rows"] for r in timings["iterations"]),
                  cache_bytes=s.cache.allocated_bytes,cloned_rows=s.cache.clone_rows,cloned_bytes=s.cache.clone_bytes,
                  clone_wall_s=s.cache.clone_s)
    return s,timings["records"],measured


def gpu(lease):
    from condition141 import setup
    guard=guard_for(lease)
    panel=read(MAN/"branch_plan.json")["targets"]
    m,g,c,ck=setup("cuda","CURRENT_C2",INIT)
    assert ck==read(P[116]/"manifests/experiment_lock.json")["models"][0]["sha256"]
    dest=DATA/"late_branch"
    dest.mkdir()
    test=[]
    for rows in list(request_pack(panel,"S2"))[:3]:
        A,a,_=run_target(rows,m,g,c,guard,True,True)
        B,b,_=run_target(rows,m,g,c,guard,False,True)
        assert A.trace.keys()==B.trace.keys()
        residual=max(float(np.max(abs(A.trace[key][0]-B.trace[key][0]))) for key in A.trace)
        assert residual<=5e-5,(residual,rows[0]["target_id"])
        assert all(A.trace[k][3:]==B.trace[k][3:] for k in A.trace)
        assert all(x["token_ids"]==y["token_ids"] and x["terminal"]==y["terminal"] for x,y in zip(a,b,strict=True))
        assert A.cache.clone_rows==6
        test.append(dict(target=rows[0]["target_id"],tokens=len(A.trace),max_logit_abs=residual,
                         c2_legal_sets_equal=True,output_tokens_equal=True,cloned_rows=A.cache.clone_rows))
    table(dest/"cache_clone_equivalence.csv",test)
    for arm in ("S0","S2"):
        raw=[]
        sums=[]
        for i,rows in enumerate(request_pack(panel,arm)):
            _,outs,p=run_target(rows,m,g,c,guard,share=(arm=="S2"))
            sums.append(dict(arm=arm,target=rows[0]["target_id"],**p))
            for r in outs:
                assert r["tape_sha256"]==hashlib.sha256(stream(r).astype("<f8").tobytes()).hexdigest()
                r.update(record_id=arm+":"+r["request_id"],policy=arm,checkpoint_sha256=ck)
                if r["terminal"]!="EOS_FINISHED" or r["readout_status"]!="OK":
                    r["slices"]=""
                raw.append(r)
            if (i+1)%8==0:
                print(arm,i+1,sum(x["wall_s"] for x in sums),flush=True)
        assert len(raw)==256
        save(dest/(arm+"_outputs.json"),raw)
        save(dest/(arm+"_receipt.json"),dict(arm=arm,weight=ck,requests=len(raw),terminal=Counter(x["terminal"] for x in raw)))
        table(dest/(arm+"_profile.csv"),sums)
    save(MAN/"branch_done.json",dict(status="PASS",requests=512,checkpoint_sha=ck))


if __name__=="__main__":
    if sys.argv[1:]==["plan"]:
        plan()
    else:
        gpu(sys.argv[1])
