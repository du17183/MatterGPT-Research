from collections import Counter,defaultdict
from itertools import permutations,combinations
from pathlib import Path
from time import perf_counter
import math
import sys

import numpy as np
from scipy.special import logsumexp
from core153 import *
from codecs153 import C2,INDEX,WINDOW,TOKENS,BOS,EOS,valid_append,raw
from mask30 import Masks,Prefix


def n08():
    old=next(EXP.glob("P33_*"))
    p109=next(EXP.glob("P109_*"))
    out=SEC[8]
    stage=read(P146/"data/discovery/evaluation/work/geometry_receipt.json")
    align=read(P146/"data/discovery/evaluation/work/alignn/receipt.json")
    p0=read(P146/"data/discovery/evaluation/work/p0/receipt.json")
    gpu=sum(read(p)["wall_s"] for p in (P146/"manifests").glob("*discovery*_lease_receipt.json"))
    gpu+=read(P146/"manifests/long_diagnostic_lease_receipt.json")["wall_s"]
    def row(name,g,c,components,stage_mode):
        frac=g/(g+c)
        return dict(name=name,decode_s=g,fixed_lower_s=c,decode_fraction_serial=frac,max_serial_cost_reduction=frac,
                    max_serial_throughput_ratio=(g+c)/c,minimum_decode_speed_for_10pct_cost=g/(g-.1*(g+c)) if frac>.1 else None,
                    max_overlap_throughput_ratio=max(g,c)/c,components=components,scope=stage_mode)
    probes=[
        row("P107 B2 frozen historical",20.739,107.856,"B2 decode inclusive software overhead; fixed CPU reconstruct+dedup","240 requests, 3-repeat medians; historical, no exact CUDA attribution"),
        row("P146 complete pilot stages",gpu,stage["seconds"]+max(p0["wall_s"],align["wall_s"]),"inclusive GPU lease vs CPU reconstruct + longer parallel evaluator","4096 requests 8 models, separate stages; excludes fingerprint and D4 and is optimistic"),
        row("P33 B2-like baseline",8.166,174.042/16+.214,"16-worker CPU service floor from CPU service-time sum; excludes hard stragglers","48 requests, one paired end-to-end run"),
    ]
    table(out/"critical_path_bounds.csv",probes)
    table(out/"Strong_Baseline_Comparison.csv",[
        dict(scope="P33 same-engine",policy="non speculative",token_throughput=894.8,real_forward=702,end_to_end_unique_per_min=141.47),
        dict(scope="P33 same-engine",policy="exact best K2",token_throughput=1125.6,real_forward=457,end_to_end_unique_per_min=121.60)])
    p=C2;mask=Masks(p)
    hold=sorted(list(gzip_rows(DATA/"codec_rows.jsonl.gz")),key=lambda u:identity("N08 mask profiling|"+u["id"]))[:128]
    prof=[]
    for x in hold:
        state=Prefix(C2);tm=perf_counter();n=0
        sizes=[];allowed_ns=0
        for j,i in enumerate(x["tokens"]):
            start=perf_counter();a=mask.allowed_ids(state,WINDOW-j);allowed_ns+=perf_counter()-start
            assert i in a;state.append(TOKENS[i])
            sizes.append(len(a))
        prof.append(dict(id=x["id"],positions=len(sizes),seconds=perf_counter()-tm,mask_seconds=allowed_ns,
                         support_p50=np.median(sizes),forced=sum(i==1 for i in sizes),minimum=min(sizes)))
    table(out/"c2_cpu_replay_profile.csv",prof)
    # Enumerate accepted and rejected masses of categorical proposals. Repeat on
    # real one-step C2 support sizes; uses artificial distributions for exact tests.
    u=np.random.default_rng(802)
    tests=[]
    for size in sorted({int(q["support_p50"]) for q in prof}|{1,2,20,27,100,183}):
        for k in range(16):
            p=u.dirichlet(np.ones(size));q=u.dirichlet(np.ones(size))
            if size>=2:
                q[0]=0;q/=q.sum()
            accepted=np.minimum(p,q)
            resid=(p-q).clip(0.)
            rejected=float((q-accepted).sum())
            flow=accepted+rejected*resid/resid.sum() if resid.sum()>1e-16 else accepted
            err=float(abs(flow-p).max())
            assert err<1e-12
            tests.append(dict(support=size,attempt=k,max_mass_error=err,residual=bool(resid.sum()>1e-16)))
    table(out/"spec_categorical_exact_unit_test.csv",tests)
    save(out/"profiler_receipt.json",dict(rows=len(prof),prefix_positions=sum(q["positions"] for q in prof),exact_cases=len(tests),
         max_probability_error=max(r["max_mass_error"] for r in tests),prior_gpu_accuracy="P33 same mask support 314 states; max TV 9.09e-7; full rollback was tested there",
         limitation="Historical production timings + this run CPU microbench; per CUDA kernel/KV copy/host synchronization decomposition not captured",
         previous_source_sha=sha(old/"reports/P33_end_to_end_throughput.md"),no_new_gpu=True))


def n10():
    from model141 import native_dual
    from codecs153 import INDEX
    from voltage_graph import Graph,equivalent
    from itertools import chain
    import torch
    torch.set_num_threads(1)
    rows=list(gzip_rows(DATA/"codec_rows.jsonl.gz"))
    # Fixed genuine header and atomic declaration, followed by small
    # constructible periodic graphs. Holding the node count explicit prevents
    # gauge or relabelled copies from being treated as different terminals.
    en={t:i for i,t in enumerate(TOKENS)}
    src=next(x for x in rows if x["split"]=="Calibration" and len([i for i in x["tokens"][:next(j for j,t in enumerate(x["tokens"]) if t in INDEX)] if TOKENS[i] in C2.elements])==1)
    pidx=next(j for j,i in enumerate(src["tokens"]) if i in INDEX)
    pref=tuple(src["tokens"][:pidx]);sym_name=src["system"];system=SYSTEMS.index(sym_name)
    nn=[TOKENS[i] for i in pref if TOKENS[i] in C2.elements]
    candidates=[((1,0,0),(0,1,0),(0,0,1)),((1,0,0),(0,1,0))]
    g=[Graph.from_edges(nn,[(0,0,t) for t in row]) for row in candidates]
    res=equivalent(*g)
    assert res.verdict=="DIFFERENT",(res,g)
    tok=lambda v:en["".join("o" if t==0 else "+" if t==1 else "-" for t in v)]
    mask=Masks(C2)
    paths=[]
    model=native_dual(INIT,"cpu").eval()
    prop=torch.tensor([src["prop"]],dtype=torch.float32)
    s=torch.eye(7)[[system]]
    for i,vs in enumerate(candidates):
        for perm in permutations(vs):
            body=tuple(z for v in perm for z in (en["0"],en["0"],tok(v)))+(EOS,)
            seq=pref+body
            state=Prefix(C2);logs=[]
            supports=[]
            for j,id0 in enumerate(seq):
                ids=mask.allowed_ids(state,WINDOW-j)
                assert id0 in ids
                supports.append(list(ids))
                state.append(TOKENS[id0])
            assert state.phase=="ended"
            with torch.inference_mode():
                params=model(torch.tensor([[BOS]+list(seq[:-1])]),prop=prop,sym=s)[0][0].numpy()
            log=sum(float(params[j,seq[j]]-logsumexp(params[j,supports[j]])) for j in range(pidx,len(seq)))
            paths.append(dict(terminal=i,order=[list(v) for v in perm],log_likelihood_conditioned_prefix=log))
    counts=Counter(r["terminal"] for r in paths)
    part=np.array([float(logsumexp([r["log_likelihood_conditioned_prefix"] for r in paths if r["terminal"]==i])) for i in range(2)])
    probs=np.exp(part-logsumexp(part))
    # Standard flow construction. Each terminal has an exit and the reward is
    # counted once. Assign weight 1/k to each reverse action of a k-edge set.
    terminals=[frozenset(c) for c in candidates]
    states=set().union(*(set(frozenset(z) for j in range(len(ss)+1) for z in combinations(ss,j)) for ss in terminals))
    edges={s:sorted((t for t in states if len(t)==len(s)+1 and s<t),key=lambda q:sorted(q)) for s in states}
    flow={s:float(s in terminals) for s in states}
    for state in sorted(states,key=len,reverse=True):
        flow[state]+=sum(flow[t]/len(t) for t in edges[state])
    mass=defaultdict(float,{frozenset():1.0});readout=[]
    for state in sorted(states,key=len):
        for nxt in edges[state]:
            mass[nxt]+=mass[state]*flow[nxt]/len(nxt)/flow[state]
        if state in terminals:readout.append((terminals.index(state),mass[state]/flow[state]))
    end=np.array([dict(readout)[i] for i in range(2)])
    assert abs(flow[frozenset()]-2.)<1e-12 and np.allclose(end,[.5,.5])
    a=np.array([1/counts[i] for i in range(2)])
    out=SEC[10]
    save(out/"enumerated_paths.json",paths)
    table(out/"Strong_Baseline_Comparison.csv",[dict(terminal=i,paths=counts[i],restricted_native_P=probs[i],
          reward_target=.5,standard_exact_flow=end[i],incorrect_inverse_path_reward=a[i]/a.sum()) for i in range(2)])
    save(out/"correctness_receipt.json",dict(archive_id=src["id"],tested_paths=len(paths),states=len(states),
         pure_state_equivalence_scope="fixed input atom and explicit whole translation motifs, cross-verified E2 different",
         N10_core_equivalences="arbitrary order of the same voltage edge records",
         terminal_classes=2,starting_flow=flow[frozenset()],terminal_tvd=float(np.abs(end-.5).sum()/2),
         decode_probability_scope="native C2 masked softmax raw logits, restricted to the eight full paths after shared prompt, no top-p",
         model_weight=INIT["sha256"],n_gpu=0,additional_correction_needed_on_this_DAG=False))
    print(probs,end,flush=True)
if __name__=="__main__":locals()[sys.argv[1]]()
