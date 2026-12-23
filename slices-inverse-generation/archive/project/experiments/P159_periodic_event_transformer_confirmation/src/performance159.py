"""Alternating identical runs with implementation controls and separate profiler."""
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import os,socket,sys
import numpy as np
import torch

from core159 import ROOT,DATA,MAN,P153,read,save,table,identity
from decoder159 import NullGuard,arm_resources,decode_batch,specs
from analysis159 import paired_rows


def perf(device,guard,diagnostic=False):
    chosen=read(MAN/"selected_targets.json")
    chosen=sorted(chosen,key=lambda r:identity("P159 timing choose no results|"+r["target_id"]))
    panel=chosen[:(10 if device=="cuda" else 5)]
    # Benchmark inputs are locked by SHA before timing. Trial identity stays equal across arms.
    batches=(1,4,8,16)
    rec=read(MAN/"frozen_baselines.json")
    arms=["B1","B3"]
    from core159 import read as load
    if (MAN/"B4_frozen_weight.json").exists() and device=="cuda":
        rec["B4"]=load(MAN/"B4_frozen_weight.json")
        arms.insert(1,"B4")
    models={a:arm_resources(a,rec[a],device) for a in arms}
    dest=DATA/("inference_benchmark_"+device)
    dest.mkdir()
    meter=[]
    full=[]
    checks=[]
    rng=np.random.default_rng(1595)
    scope="P159|timing|preselected"
    # Warmup from a development target not used for performance.
    warm=read(P153/"manifests/codec_panel.json")[:1]
    def pair(a,rr,bs,compact,diag=False):
        m,ac,tok,sp,setup=models[a]
        return decode_batch(m,rec[a]["kind"],list(specs(rr,bs,a,scope)),rec[a],device,guard,ac,tok,sp,diag,compact)
    for a in arms:
        for b in batches:pair(a,warm,b,False)
    for a in arms:
        for r in panel:
            q0,s0=pair(a,[r],8,False)
            q1,s1=pair(a,[r],8,True)
            same=all(x["token_ids"]==y["token_ids"] and x["terminal"]==y["terminal"] for x,y in zip(q0,q1,strict=True))
            checks.append(dict(arm=a,target=r["target_id"],token_path_exact=same,
                               old_rows=s0["suffix_dense_rows"],compact_rows=s1["suffix_dense_rows"]))
    all_exact=all(r["token_path_exact"] for r in checks)
    modes=(False,True) if all_exact else (False,)
    for trial in range(5):
        for b in batches:
            for compact in modes:
                for a in rng.permutation(arms):
                    meter_mode=[]
                    if device=="cuda":torch.cuda.reset_peak_memory_stats()
                    for t in panel:
                        guard.check()
                        _,s=pair(a,[t],b,compact)
                        meter_mode.append(dict(arm=a,rep=trial,target=t["target_id"],batch=b,compact=compact,
                                               engine=device,host=socket.gethostname(),**{k:v for k,v in s.items() if k!="batch"}))
                    if device=="cuda":
                        mem=dict(gpu_allocated_peak=torch.cuda.max_memory_allocated(),gpu_reserved_peak=torch.cuda.max_memory_reserved())
                        for row in meter_mode:row.update(mem)
                    meter.extend(meter_mode)
                print(device,"trial",trial,"batch",b,"compact",compact,flush=True)
    for a in arms:
        for t in panel[:4]:
            _,x=pair(a,[t],8,False,True)
            full.append(dict(arm=a,engine=device,target=t["target_id"],**x))
    table(dest/"timing.csv",meter)
    table(dest/"timing_extra_instrumentation.csv",full)
    table(dest/"compaction_parity.csv",checks)
    table(dest/"weight_load.csv",[dict(arm=k,seconds=v[-1],engine=device,all_models_resident=True) for k,v in models.items()])
    sums=[]
    for batch in batches:
        for mode in modes:
            ledger={}
            for a in arms:
                values=[x for x in meter if x["batch"]==batch and x["compact"]==mode and x["arm"]==a]
                ledger[a]={p:sum(float(x["wall_s"]) for x in values if x["rep"]==p) for p in range(5)}
                zs=np.asarray([x["wall_s"] for x in values])
                s=sum(zs)
                raw=sum(x["raw_postprompt"] for x in values)
                final=sum(x["complete"] for x in values)
                sums.append(dict(arm=a,batch=batch,compact=mode,engine=device,runs=5,target_runs=len(zs),wall_s=s,requests_per_s=len(zs)*batch/s,
                                 native_tokens_per_s=raw/s,legal_sequence_per_s=final/s,p50=np.quantile(zs,.5),p95=np.quantile(zs,.95),p99=np.quantile(zs,.99),
                                 prefill_calls=sum(x["prefill_steps"] for x in values),
                                 suffix_calls=sum(x["suffix_steps"] for x in values),
                                 suffix_dense_rows=sum(x["suffix_dense_rows"] for x in values),
                                 peak_kv_bytes=max(x["kv_peak_bytes"] for x in values)))
    table(dest/"batch_summary.csv",sums)
    save(dest/"coverage.json",dict(engine=device,full_static_batch_sizes=batches,rounds=5,compaction_result="PASS" if all_exact else "FAIL_TAPE_PARITY_NO_COMPACTION_TIMING",
                                  full_continuous_cross_target_B2=False,source_mode="microbenchmark no CIF calls",
                                  seeds="same across arms and modes",panel_size=len(panel)))


if __name__=="__main__":
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    torch.set_num_threads(4)
    perf("cpu",NullGuard())
