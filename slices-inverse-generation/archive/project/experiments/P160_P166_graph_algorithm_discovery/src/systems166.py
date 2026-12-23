"""Incremental integer graph invariants and cache bounds against actual baselines."""
from collections import Counter,defaultdict
from time import perf_counter
import os
import platform
import random

from core166 import *
from periodic166 import parse, Graph
from voltage_graph import ZERO, add,sub,neg,independent,centroid_normal_form,choose_anchors
from codecs153 import C2, TOKENS, WINDOW
from mask30 import Masks, Prefix

OUT=next(ROOT.glob("P164_N19_*"))

class Forest:
    def __init__(self,n):
        self.p=list(range(n))
        self.shift=[ZERO]*n
        self.size=[1]*n
        self.components=n
        self.edges=set()
        self.basis=[]
    def find(self,a):
        p=self.p[a]
        if p!=a:
            end,v=self.find(p)
            self.shift[a]=add(self.shift[a],v)
            self.p[a]=end
        return self.p[a],self.shift[a]
    def insert(self,e):
        u,v,t=e
        q=e if u<=v else (v,u,neg(t))
        if q in self.edges:
            return False
        self.edges.add(q)
        a,p=self.find(u);b,z=self.find(v)
        gap=add(t,sub(p,z))
        if a==b:
            if independent(self.basis,gap):
                self.basis.append(gap)
        else:
            if self.size[a]<self.size[b]:
                a,b=b,a;gap=neg(gap)
            self.p[b]=a;self.shift[b]=gap
            self.size[a]+=self.size[b]
            self.components-=1
        return True
    def state(self):
        groups=defaultdict(list)
        for i in range(len(self.p)):
            groups[self.find(i)[0]].append(i)
        return tuple(sorted(tuple(a) for a in groups.values())),len(self.basis)

def full(n,e):
    d=Forest(n)
    for x in e:
        d.insert(x)
    return d.state()

def micro():
    import networkx as nx
    _,va=training_rows()
    t=perf_counter()
    rows=[]
    for r in va[:160]:
        _,sym,e,_=parse([TOKENS[x] for x in r["tokens"]])
        n=len(sym)
        cuts=sorted(set(range(4,len(e)+1,4))|{len(e)})
        expect=[]
        s=perf_counter()
        for z in cuts:
            expect.append(full(n,e[:z]))
        baseline=perf_counter()-s
        s=perf_counter()
        fast=Forest(n)
        delta=[];p=0
        for z in cuts:
            for q in e[p:z]:
                fast.insert(q)
            p=z
            delta.append(fast.state())
        incr=perf_counter()-s
        s=perf_counter()
        all_again=full(n,e)
        final=perf_counter()-s
        assert delta==expect and delta[-1]==all_again
        for k in (cuts[:1]+cuts[-1:] if len(cuts)>1 else cuts):
            g=Graph.from_edges(sym,e[:k])
            z=nx.Graph()
            z.add_nodes_from(range(n));z.add_edges_from((u,v) for u,v,t0 in e[:k])
            oracle=(tuple(sorted(tuple(sorted(x)) for x in nx.connected_components(z))),
                    len(choose_anchors(centroid_normal_form(g))[0]))
            assert delta[cuts.index(k)]==oracle
        # Deletion may change connectivity or invalidate the maintained wind basis. Rebuild.
        check_delete=full(n,e[:-1])
        back=Forest(n)
        for x in e[:-1]:back.insert(x)
        assert back.state()==check_delete
        rows.append(dict(id=r["id"],edges=len(e),prefix_queries=len(cuts),rebuild_s=baseline,increment_s=incr,
            final_only_s=final,roundtrip=True,deletion_policy="rebuild",final_rank=all_again[1]))
    table(OUT/"N19_Incremental_Certificate_Microbenchmark.csv",rows)
    d=csv_rows(checked(PS,"S5_end_to_end_pipeline/P96_Worker_Job_Receipts.csv"))
    d=[r for r in d if r.get("seconds") not in (None,"")]
    costs=[]
    for r in d:
        f=Path(r["source"])
        assert f.is_relative_to(PS)
        f=checked(PS,str(f.relative_to(PS)))
        obj=read(f)
        a=obj.get("diagnostics") or {}
        needed=sum(a.get(k,0.) for k in ("construct_s","solve_s"))
        w=float(r["seconds"])
        costs.append(dict(arm=r["arm"],block=r["block"],key=r["row_id"],status=r["status"],
            wall_s=w,stage19_symbolic_s=needed,solver_timed=all(k in a for k in ("construct_s","solve_s")),source=str(f)))
    table(OUT/"N19_Frozen_P96_Service_Receipt_Times.csv",costs)
    pipeline=[r for r in csv_rows(checked(PS,"P159S_End_to_End_Timing.csv")) if r["mode"]=="cold_independent_batch"]
    actual=sum(float(r["wall"]) for r in pipeline)
    symtime=sum(x["stage19_symbolic_s"] for x in costs)
    worker_wall=sum(x["wall_s"] for x in costs)
    return dict(wall_s=perf_counter()-t,graphs=len(rows),queries=sum(r["prefix_queries"] for r in rows),
        rebuild_seconds=sum(r["rebuild_s"] for r in rows),increment_seconds=sum(r["increment_s"] for r in rows),
        final_only_seconds=sum(r["final_only_s"] for r in rows),same_contract=True,p96_worker_jobs=len(costs),
        p96_symbolic_timed=sum(x["solver_timed"] for x in costs),p96_measured_worker_s=worker_wall,
        p96_construct_and_solve_s=symtime,p96_measured_fraction=symtime/worker_wall,p159s_cold_wall=actual,
        optimistic_removing_all_measured_symtime_from_wall=symtime/actual,
        old_exact_work_reuse=sum(int(r["exact_work_reuse"]) for r in pipeline),cold_runs=len(pipeline),
        cpu_cores=len(os.sched_getaffinity(0)),cpu_machine=platform.node())

def slot_snapshot():
    """CPU bitwise output check of copy-on-write versus independent SlotKV prefill."""
    import torch
    from inference.locked_entrypoint import load_frozen_inputs
    from kv_cache_compaction import SlotKV
    from benchmark import tensor_inputs
    assert not os.environ["CUDA_VISIBLE_DEVICES"]
    torch.set_num_threads(1)
    model,grammar,cfg=load_frozen_inputs()
    raw,_=cohort("P115_C2_MLE")
    by=defaultdict(list)
    for a in raw.values():
        if a["terminal"]=="EOS_FINISHED":
            by[(a["target_id"],a["training_seed"],a["sampling_seed"])].append(a)
    rows=[]
    with torch.inference_mode():
        for k,rr in sorted(by.items())[:10]:
            r=rr[0]
            if len(rr)<2:continue
            # Same recorded conditions, raw BOS/prompt, but distinct branch state.
            a,b=rr[:2]
            assert a["condition"]==b["condition"] and a["prompt"]==b["prompt"]
            origin=a["prompt"][:16]
            prefix=[grammar.stoi[">"],*origin]
            x,y=tensor_inputs([a],grammar,"cpu")
            root_cache=SlotKV(model,1)
            root_cache.prefill([0],x,y)
            max_diff=0.
            for j,u in enumerate(prefix):
                root_out=root_cache.decode([0],[j],torch.tensor([[u]],dtype=torch.long))
            sealed={k:tuple(z[:,:,:len(prefix)+1].clone() for z in v) for k,v in root_cache.storage.items()}
            for i,request in enumerate((a,b)):
                branch=SlotKV(model,1)
                fresh=SlotKV(model,1)
                for q,values in root_cache.storage.items():
                    branch.storage[q]=tuple(z.clone() for z in values)
                fresh.prefill([0],x,y)
                for j,u in enumerate(prefix):
                    z=fresh.decode([0],[j],torch.tensor([[u]],dtype=torch.long))
                assert torch.equal(root_out,z)
                tail=request["token_ids"][len(origin):len(origin)+8-i]
                for off,u in enumerate(tail,len(prefix)):
                    m=torch.tensor([[u]],dtype=torch.long)
                    z=branch.decode([0],[off],m);w=fresh.decode([0],[off],m)
                    max_diff=max(max_diff,float(torch.max(torch.abs(z-w))))
                    assert torch.equal(z,w)
                assert all(torch.equal(k,l[:,:,:len(prefix)+1]) for q, v in sealed.items() for k,l in zip(v,root_cache.storage[q]))
                del branch
            # Changed target conditions give a different conditioning state and cache identity.
            other=(x.clone()+0.125,y.clone())
            unrelated=SlotKV(model,1);unrelated.prefill([0],*other)
            assert any(not torch.equal(v[0][:,:,:1],unrelated.storage[q][0][:,:,:1]) for q,v in root_cache.storage.items())
            rows.append(dict(target=k,branches=2,bits_identical=True,differing_suffix_lengths=True,shared_cow_bytes=
                             sum(z.numel()*z.element_size() for v in sealed.values() for z in v),max_logit_abs=max_diff,
                             changed_condition_separated=True))
    table(OUT/"N20_Frozen_KV_Branch_Parity.csv",rows)
    return dict(groups=len(rows),results="PASS",safety="CPU single-row FP32 equality with copied prefix slabs; no production cache redesign.")

def prefix_counts():
    rows=[]
    report={}
    for name in COHORTS:
        raw,pools=cohort(name)
        totals=Counter()
        for p in pools:
            # Ordinary prefix trie in a fixed model and same condition context.
            seen=set()
            typed={}
            masks=Masks(C2)
            q=Counter()
            for r in p["rows"]:
                a=raw[r["id"]]
                prefix=tuple(a["prompt"])
                seq=tuple(a["token_ids"][:a["logical_tokens"]])
                context=(a.get("checkpoint_sha256") or a["training_seed"],a["target_system"],str(a["condition"]),a["reference_gap"],"FP32")
                assert seq[:len(prefix)]==prefix
                state=Prefix(C2)
                history=()
                for j,token in enumerate(seq):
                    key=(context,history)
                    legal=tuple(sorted(masks.allowed_ids(state,WINDOW-j)))
                    s=(state.phase,state.n,state.coverage_bits,state.u,state.v,tuple(sorted(state.keys)),WINDOW-j)
                    if key in typed:
                        assert typed[key]==(s,legal)
                    else:
                        typed[key]=(s,legal)
                    q["all_model_rows"]+=1
                    q["ordinary_prefix_hits"]+=key in seen
                    q["postprompt_rows"]+=j>=len(prefix)
                    q["postprompt_reuse"]+=j>=len(prefix) and key in seen
                    seen.add(key)
                    state.append(TOKENS[token])
                    history=(*history,token)
                # A separate request tape does not share sampling decisions.
                assert a["tape_sha256"]
            q["unique_full_key_states"]+=len(typed)
            q["extra_transformer_hits_typed_vs_trie"]+=len(seen)-len(typed)
            q["ordinary_typed_mask_hits"]+=masks.hits+masks.saved_intervals
            totals.update(q)
            rows.append(dict(cohort=name,target=p["target_id"],seed=p["seed"],**q))
        report[name]=dict(totals)
    table(OUT/"N20_Exact_Prefix_Replay.csv",rows)
    return report

if __name__=="__main__":
    mode=sys.argv[1]
    get={"incremental":micro,"prefix":prefix_counts,"kv":slot_snapshot}[mode]
    result=get()
    save(DATA/("systems_"+mode+".json"),result)
    print(result,flush=True)
