"""Native B2/C2 with isolated choice hooks and matched request tapes."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace,FunctionType,MethodType
import hashlib
import math
import torch
import numpy as np

from shared import ROOT,DATA,DIRS,arm,read,dump,sha,textsha,csv_write
from views import graph,motifs,TAG
from event_gate import containment
from generate115 import setup
from b2_prompt import ScopedScheduler
from inference.scheduler_interface import Scheduler
from request_state_manager import stream,WINDOW
from benchmark import p16,tensor_inputs,draw as ordinary_draw
import continuous_batching

CFG=DIRS[116]/"manifests/experiment_lock.json"
RUN=DATA/"model_pilot"
N_TARGET=12
PREF_MODES=("C2","Temperature","Nucleus","Token","Event","DBS")


def identity():
    lk=read(CFG)
    path=DIRS[116]/lk["panels"]["test"]["request_path"]
    assert sha(path)==lk["panels"]["test"]["request_sha"]
    api=(DIRS[111].parent/"P30_constrained_curriculum/src/mask30.py")
    assert sha(api)==lk["config"]["service"]["c2_source_sha256"]
    return lk,path


def specs():
    lk,path=identity()
    records=[r for r in read(path) if r["training_seed"]==9301]
    ids=sorted({r["target_id"] for r in records},key=lambda x:textsha("P138.cpu.paired.discover.v1/"+x))[:N_TARGET]
    out=[]
    for r in records:
        if r["target_id"] not in ids:continue
        id=f"P138-Discovery-{r['target_id']}-{r['draw_index']}"
        new=dict(r,request_id=id,rng=int(textsha("P138|paired_stream|"+id)[:15],16),
                 reconstruction_seed=int(textsha("P138|reconstruct|"+id)[:8],16))
        new["tape_sha256"]=hashlib.sha256(stream(new).astype("<f8").tobytes()).hexdigest()
        out.append(new)
    assert len(out)==N_TARGET*8
    assert len({x["rng"] for x in out})==len(out)
    return out


@lru_cache(maxsize=20000)
def describe(s):
    z,e=graph(s)
    return motifs(z,e)


def side_vector(history):
    z=np.zeros(16,np.float32)
    for s in history:
        for key,value in describe(s).items():
            v=int(textsha(repr(key))[:10],16)
            z[v%16]+=value*(1 if (v>>4)&1 else -1)
    return z/np.linalg.norm(z).clip(1.)


class PilotScheduler(ScopedScheduler):
    def __init__(self,model,grammar,cfg,mode,history,*,adapter=None,trace=False):
        super().__init__(model,grammar,cfg,"cpu",trace=trace)
        self.mode=mode
        self.history=history
        self.adapter=adapter
        self.checked=0
        self.local_scores=0
        self.side={k:side_vector(v) for k,v in history.items()}
        function=Scheduler._step
        env=dict(function.__globals__)
        env["continuous_batching"]=SimpleNamespace(claim=continuous_batching.claim,choose=self.capture)
        env["p16"]=SimpleNamespace(p15=SimpleNamespace(filtered=self.adjust))
        env["draw"]=self.pick
        self._step=MethodType(FunctionType(function.__code__,env,function.__name__),self)

    def capture(self,*a):
        self.rows=continuous_batching.choose(*a)
        return self.rows

    def adjust(self,z,k,p):
        assert len(z)==len(self.rows)
        y=z.clone()
        for idx,row in enumerate(self.rows):
            target=row.spec["target_id"]
            h=self.history.get(target,[])
            legal=torch.isfinite(y[idx])
            self.checked+=1
            if self.adapter is not None:
                ctx=self.side.get(target,np.zeros(16,np.float32))
                y[idx]=self.adapter(y[idx][None,:],torch.from_numpy(ctx)[None,:])[0].masked_fill(~legal,-torch.inf)
            if not h:
                continue
            if self.mode=="Token":
                counts=Counter(tok for string in h for tok in string.split())
                if counts:
                    mx=max(counts.values())
                    for j in legal.nonzero().flatten().tolist():
                        y[idx,j]-=.35*counts[self.g.itos[j]]/mx
            if self.mode=="Event" and row.prefix.phase=="image":
                dec=[self.g.itos[ii] for ii in row.generated]
                nodes,old=graph(" ".join(dec[:-2]))
                if not nodes:
                    nodes=tuple(word for word in row.prefix.words if word in self.g.elements)
                    assert len(nodes)==row.prefix.n
                    first_atom=next(i for i,word in enumerate(dec[:-2]) if word in self.g.elements)
                    assert tuple(dec[first_atom:-2])==nodes
                    old=()
                a=motifs(nodes,old)
                observed=[describe(s) for s in h]
                for tok in legal.nonzero().flatten().tolist():
                    word=self.g.itos[tok]
                    if not TAG.fullmatch(word):
                        continue
                    vol=tuple({"o":0,"+":1,"-":-1}[t] for t in word)
                    trial=motifs(nodes,old+((row.prefix.u,row.prefix.v,vol),))
                    new=trial-a
                    penalty=max(containment(new,v) for v in observed)
                    y[idx,tok]-=.35*penalty
                    self.local_scores+=1
        assert torch.equal(torch.isfinite(y),torch.isfinite(z))
        if self.mode=="Temperature":y=y*(.9/1.05)
        if self.mode=="Nucleus":p=.80
        return p16.p15.filtered(y,k,p)

    def pick(self,p,u):
        if self.mode!="DBS":return ordinary_draw(p,u)
        # One beam per group, greedy within each group, cross-group token Hamming cost.
        # All eight groups share the same target and are expanded in fixed group ID order.
        results=torch.empty(len(self.rows),dtype=torch.long)
        for idx,row in sorted(enumerate(self.rows),key=lambda k:k[1].spec["candidate_id"]):
            tokens=Counter()
            for j,r in enumerate(self.rows):
                if r.spec["target_id"]!=row.spec["target_id"] or r.spec["candidate_id"]>=row.spec["candidate_id"]:continue
                if r.position==row.position:tokens[int(results[j])]+=1
                elif len(r.generated)>row.position: tokens[r.generated[row.position]]+=1
            score=p[idx].log()
            for k,v in tokens.items():score[k]-=.4*v
            results[idx]=score.argmax()
        return results


def build(device="cpu"):
    lk,_=identity()
    entry=next(x for x in lk["models"] if x["training_seed"]==9301)
    m,g,cfg=setup(lk,entry,device)
    return m,g,cfg,entry


def part(mode, spec, out, adapter=None):
    torch.set_num_threads(1)
    m,g,cfg,entry=build()
    history=defaultdict(list)
    if adapter is not None:
        adapter.eval()
    count=Counter()
    final=[]
    begin=perf_counter()
    stages=[list(r for r in spec if r["draw_index"]==k) for k in range(8)]
    if mode=="DBS":
        targets=sorted({r["target_id"] for r in spec})
        stages=[[r for r in spec if r["target_id"]==t] for t in targets]
    with torch.inference_mode():
        for batch in stages:
            service=PilotScheduler(m,g,cfg,mode,history,adapter=adapter)
            for x in batch:service.submit_request(x)
            while service.waiting or service.active:service.schedule_iteration()
            z=service.collect_metrics()
            rows=z["records"]
            assert len(rows)==len(batch)
            count["rows"]+=sum(x["physical_rows"] for x in z["iterations"])
            count["forwards_including_batch_steps"]+=len(z["iterations"])
            count["prefill_prompt_tokens"]+=service.cache.prompt_row_tokens
            count["logit_support_checks"]+=service.checked
            count["event_candidate_evaluations"]+=service.local_scores
            for x in rows:
                assert hashlib.sha256(stream(x).astype("<f8").tobytes()).hexdigest()==x["tape_sha256"]
                x.update(record_id=mode+":"+x["request_id"],policy=mode)
                if x["terminal"]=="EOS_FINISHED" and x["readout_status"]=="OK":
                    history[x["target_id"]].append(x["slices"])
                else:x["slices"]=""
            final.extend(rows)
            print(mode,len(final),round(perf_counter()-begin,1),flush=True)
    assert len(final)==len(spec)
    dump(out/(mode+"_outputs.json"),final)
    dump(out/(mode+"_receipt.json"),dict(arm=mode,wall_s=perf_counter()-begin,counts=count,
          tokens=sum(r["logical_tokens"]-len(r["prompt"]) for r in final),requests=len(final),
          checkpoint_sha256=entry["sha256"],terminal=Counter(r["terminal"] for r in final),gpu_h=0))


def job(args):
    return part(*args)


def main():
    ready=read(arm(407)/"causal_gate.json")
    if not ready["passed"]:raise RuntimeError("event screen failed")
    RUN.mkdir(exist_ok=True)
    sp=specs()
    dump(RUN/"Frozen_requests.json",sp)
    (RUN/"Frozen_requests.sha256").write_text(sha(RUN/"Frozen_requests.json")+"  Frozen_requests.json\n")
    # Compare zero-hook and the original scheduler on exactly the same inputs.
    torch.set_num_threads(1)
    m,g,cfg,e=build()
    with torch.inference_mode():
        two=[x for x in sp if x["draw_index"]==0][:2]
        pairs=[]
        for orig in (ScopedScheduler(m,g,cfg,trace=True),PilotScheduler(m,g,cfg,"C2",{},trace=True)):
            for x in two:orig.submit_request(x)
            for _ in range(4):
                if not(orig.active or orig.waiting):break
                orig.schedule_iteration()
            pairs.append(orig.trace)
        assert pairs[0].keys()==pairs[1].keys()
        for k in pairs[0]:
            a,b=pairs[0][k],pairs[1][k]
            assert a[-2:]==b[-2:] and all(np.array_equal(s,t) for s,t in zip(a[:3],b[:3],strict=True))
        dump(RUN/"native_parity.json",dict(rows=len(pairs[0]),same_support=True,same_logits=True,same_token=True))
    del m
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(job,[(mode,sp,RUN,None) for mode in PREF_MODES]))
    print("D407 all CPU arms done",flush=True)


if __name__=="__main__":
    main()
