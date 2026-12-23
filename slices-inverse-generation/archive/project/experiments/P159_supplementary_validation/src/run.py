"""Unified decoder, GPU performance, independent generation, and measured cold/hot system paths."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter,sleep
import hashlib,json,os,socket,subprocess,sys
from contextlib import nullcontext

import numpy as np
import torch
from core159 import *
from resources import guard
from dec import arm_resources,decode_batch,specs,NullGuard
from select111 import take,measure

SEED=159501

def get(seed,a,mode):
    path=DATA/"training"/str(seed)/a/"weights.json"
    obj=read(path)[mode]
    for prefix in ("tokenizer","expansions"):
        if obj.get(prefix):
            assert sha(obj[prefix])==obj[prefix+"_sha256"],obj[prefix]
    assert sha(obj["path"])==obj["sha256"],obj["path"]
    return obj

def locks(seed=SEED):
    j={}
    for key,a,k in (("E1","E1","same_exposure"),("E1C","E1","same_compute"),("E2","E2","same_exposure"),
                    ("E3","E2","same_compute"),("BW","BW","same_exposure"),("BWC","BW","same_compute"),
                    *[(n,n,"same_exposure") for n in ("A1","A2","A3","A4","A5")]):
        if (DATA/"training"/str(seed)/a/"weights.json").exists():j[key]=get(seed,a,k)
    e0=read(P159/"manifests/frozen_baselines.json")["B1"]
    e0["seed"]=153740
    j["E0"]=e0
    return j

def panel():
    historic=read(P159/"manifests/selected_targets.json")
    return sorted(historic,key=lambda x:identity("P159S performance|"+x["target_id"]))

def release_model(res):
    res[0].cpu()
    torch.cuda.empty_cache()

def gen(res,i,arm,p,draws,group,g,diagnostic=False,compact=False,device="cuda"):
    m,acts,tok,sp,setup=res
    q=list(specs([p],draws,arm,group))
    for x in q:
        x["training_seed"]=i["seed"]
    result,timing=decode_batch(m,i["kind"],q,i,device,g,acts,tok,sp,diagnostic,compact)
    return result,timing

def batch_generate(meta,name,targets,stage,scope,g,diag=False,compact=False,res=None):
    owned=res is None
    if owned:res=arm_resources(name,meta,"cuda")
    d=DATA/stage
    d.mkdir(parents=True,exist_ok=True)
    r=[]
    stat=[]
    stream_file = (d / f"{name}_group_capture.jsonl").open("x", buffering=1) if stage.startswith("screen") else nullcontext()
    with stream_file as capture:
        for j,t in enumerate(targets):
            g.check()
            z,s=gen(res,meta,name,t,8,scope,g,diag,compact)
            r.extend(z)
            stat.append(dict(arm=name,target=t["target_id"],**s))
            if capture is not None:
                capture.write(json.dumps(dict(rows=z,timing=stat[-1]),allow_nan=False)+"\n")
                if (j+1)%16==0:
                    print(stage,"targets",j+1,"/",len(targets),flush=True)
    assert len(r)==len(targets)*8 and len({x["request_id"] for x in r})==len(r)
    save(d/f"{name}_outputs.json",r)
    save(d/f"{name}_receipt.json",dict(arm=name,weight=meta["sha256"],requests=len(r),checkpoint=str(meta["path"]),device="cuda",
         n_eos=sum(x["terminal"]=="EOS_FINISHED" for x in r),model_wall_s=sum(x["wall_s"] for x in stat),loaded_once=owned))
    table(d/f"{name}_timing.csv",stat)
    if owned:release_model(res)
    return r,stat

def perf(lease):
    g=guard(lease)
    cand=locks()
    arms=[a for a in ("E1C","E2","BWC") if a in cand]
    assert len(arms)==3
    t=panel()
    selected=t[:8]
    save(MAN/"S4_panel.json",selected)
    dest=ROOT/"S4_h20_inference"
    stats=[]
    detail=[]
    model_load=[]
    parity=[]
    rng=np.random.default_rng(15954)
    first={}
    for a in arms:
        res=arm_resources(a,cand[a],"cuda")
        out,st=gen(res,cand[a],a,t[8],8,"P159S S4 init",g)
        first[a]=st["wall_s"]
        for i,p in enumerate(selected[:4]):
            u,_=gen(res,cand[a],a,p,8,"P159S parity",g)
            v,_=gen(res,cand[a],a,p,8,"P159S parity",g,compact=True)
            ok=all(j["token_ids"]==k["token_ids"] and j["terminal"]==k["terminal"] for j,k in zip(u,v,strict=True))
            parity.append(dict(arm=a,target=p["target_id"],output_parity=ok))
        release_model(res)
    compact_ok=all(r["output_parity"] for r in parity)
    table(dest/"Decode_Active_Row_Parity.csv",parity)
    for j in range(5):
        for a in rng.permutation(arms):
            g.check()
            torch.cuda.empty_cache()
            res=arm_resources(a,cand[a],"cuda")
            torch.cuda.synchronize()
            alloc=torch.cuda.memory_allocated();reserved=torch.cuda.memory_reserved()
            for b in (1,4,8,16):
                for mode in (False,True) if compact_ok else (False,):
                    gen(res,cand[a],a,t[8],b,f"P159S warm {j}",g,compact=mode)
                    torch.cuda.reset_peak_memory_stats()
                    for x in selected:
                        g.check()
                        raw,mt=gen(res,cand[a],a,x,b,"P159S S4 fixed tape",g,compact=mode)
                        stats.append(dict(arm=a,trial=j,batch=b,compact=mode,target=x["target_id"],allocated_start=alloc,
                            reserved_start=reserved,allocated_peak=torch.cuda.max_memory_allocated(),reserved_peak=torch.cuda.max_memory_reserved(),
                            **{k:v for k,v in mt.items() if k!="batch"}))
            model_load.append(dict(arm=a,trial=j,cold_first_s=first[a],load_s=res[-1],params=cand[a]["parameters"]))
            if j==0:
                for x in selected[:2]:
                    raw,mt=gen(res,cand[a],a,x,8,"P159S S4 profile",g,diagnostic=True)
                    detail.append(dict(arm=a,target=x["target_id"],**mt))
            if j==0:
                with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU,torch.profiler.ProfilerActivity.CUDA],
                                            with_flops=True,record_shapes=True) as trace:
                    gen(res,cand[a],a,selected[0],8,"P159S S4 isolated op profile",g,diagnostic=True)
                trace.export_chrome_trace(str(dest/(a+"_inference_trace.json")))
            release_model(res)
        table(dest/f"Raw_Complete_Round_{j+1}.csv",[r for r in stats if r["trial"]==j])
        print("S4 rounds",j+1,flush=True)
    table(dest/"P159S4_H20_Timing_Raw.csv",stats)
    table(dest/"P159S4_GPU_Memory.csv",[dict(arm=x["arm"],batch=x["batch"],trial=x["trial"],compact=x["compact"],
         target=x["target"],allocated=x["allocated_peak"],reserved=x["reserved_peak"],kv=x["kv_peak_bytes"]) for x in stats])
    table(dest/"Substage_CUDA_Diagnostic.csv",detail)
    table(dest/"Model_Load_and_Cold.csv",model_load)
    p=[]
    for a in arms:
        for batch in (1,4,8,16):
            for c in (False,True) if compact_ok else (False,):
                s=[x for x in stats if x["arm"]==a and x["batch"]==batch and x["compact"]==c]
                dur=np.array([x["wall_s"] for x in s])
                p.append(dict(arm=a,batch=batch,compact=c,reps=5,n=len(s),wall_s=dur.sum(),p50=np.quantile(dur,.5),p95=np.quantile(dur,.95),
                       p99=np.quantile(dur,.99),
                       first_raw_p50=np.median([x["time_to_first_raw_s"] for x in s if "time_to_first_raw_s" in x]),
                       backbone_prefill=sum(x["prefill_steps"] for x in s),
                       backbone_suffix=sum(x["suffix_steps"] for x in s),raw_tokens_per_s=sum(x["raw_postprompt"] for x in s)/dur.sum(),
                       complete_per_min=60*sum(x["complete"] for x in s)/dur.sum(),kv_peak=max(x["kv_peak_bytes"] for x in s),
                       gpu_peak=max(x["allocated_peak"] for x in s)))
    table(dest/"P159S4_H20_Batch_Comparison.csv",p)
    save(MAN/"s4_done.json",dict(status="PASS",arms=arms,device=str(torch.cuda.get_device_properties(0)),host=socket.gethostname(),
        cuda=torch.version.cuda,torch=torch.__version__,active_row_token_parity=compact_ok,normal_measurements=len(stats)))

def quality(lease):
    g=guard(lease)
    targets=read(MAN/"fresh_screen.json")
    for seed in (159501,159502):
        cand=locks(seed)
        available=[x for x in (("E0","E1","E1C","E2","E3","BW","BWC","A1","A2","A3","A4","A5") if seed==159501
                               else ("E1C","E2","BWC","A1")) if x in cand]
        use=targets if seed==159501 else targets[:64]
        table(ROOT/"S6_quality_noninferiority"/f"Arm_Identity_{seed}.csv",
             [dict(arm=x,sha256=cand[x]["sha256"],path=cand[x]["path"],groups=len(use)) for x in available])
        for a in available:
            st=f"screen{seed}_{a}"
            batch_generate(cand[a],a,use,st,f"P159S S6 paired {seed}",g)
            print("quality",seed,a,len(use),flush=True)

def quality_quick(lease):
    g=guard(lease)
    cand=locks()
    t=panel()[48:56]
    for a in ("E1","E2","E1C","E3","BWC","A1","A2","A3","A4","A5"):
        if a not in cand:continue
        batch_generate(cand[a],a,t,"dev_"+a,"P159S dev frozen",g)
        print("dev",a,flush=True)

def summarize_result(d,a):
    s=read(d/"pools.json")
    out=[]
    for x in s:
        if x["policy"]!=a:continue
        r=x["rows"]
        ids,log=take(r,x["distance"],"D4",3,x["seed"],x["target_id"])
        sel=[r[i] for i in ids]
        out.append(dict(target=x["target_id"],raw_valid=sum(z["valid"] for z in r),d4_valid=sum(z["valid"] for z in sel),
             d4_unique=len({z["e3"] for z in sel if z["valid"]}),
             d4_qual=len({z["e3"] for z in sel if z["valid"] and z["joint"] and z["P0_error"] is not None and z["P0_error"]<=.35 and z["fingerprint"]}),
             qual_raw=len({z["e3"] for z in r if z["valid"] and z["joint"] and z["P0_error"] is not None and z["P0_error"]<=.35 and z["fingerprint"]})))
    return out

def evaluate(st,g,cpu_host=None):
    import signal
    import shlex
    from time import time
    cmd=["bash","src/evaluate_stage.sh",st]
    if cpu_host:
        assert cpu_host=="compute-2"
        remaining=int(g.max_s - (time()-g.start)) - 15
        if remaining<=0:
            raise TimeoutError("S5 remaining budget is too small to dispatch a CPU block")
        remote=(f"cd {shlex.quote(str(ROOT))} && env -u P159S_GPU_LEASE_UUID CUDA_VISIBLE_DEVICES='' "
                f"timeout --kill-after=8 {remaining} bash src/evaluate_stage.sh {shlex.quote(st)}")
        cmd=["ssh","-o","BatchMode=yes","-o","ConnectTimeout=10",cpu_host,remote]
    p=subprocess.Popen(cmd,cwd=ROOT,start_new_session=True)
    try:
        while p.poll() is None:
            g.check()
            sleep(.65)
    except BaseException:
        if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
        p.wait(timeout=12)
        raise
    if p.returncode:raise RuntimeError(f"endpoint job {st} returned {p.returncode}")

def e2e(lease,cpu_host=None):
    g=guard(lease)
    cand=locks()
    arms=("E1C","BWC","E2")
    assert all(a in cand for a in arms)
    pool=panel()[8:48]
    st=[]
    meta=[]
    seq=np.random.default_rng(15955)
    d=ROOT/"S5_end_to_end_pipeline"
    for j in range(5):
        targets=pool[j*8:(j+1)*8]
        scope=f"P159S S5 paired block {j}"
        for ix,a in enumerate(seq.permutation(arms)):
            g.check()
            overall=perf_counter()
            stage=f"e2e_split{j}_{a}" if cpu_host else f"e2e{j}_{a}"
            raw,tm=batch_generate(cand[a],a,targets,stage,scope,g,False)
            afterdecode=perf_counter()
            evaluate(stage,g,cpu_host)
            root=DATA/stage
            before_d4=perf_counter()
            outcome=summarize_result(root,a)
            elapsed=perf_counter()-overall
            d4_wall=perf_counter()-before_d4
            g0=read(root/"evaluation/work/geometry_receipt.json")
            m0=read(root/"metric_receipt.json")
            p0=read(root/"evaluation/work/p0/receipt.json")
            al=read(root/"evaluation/work/alignn/receipt.json")
            base=dict(arm=a,block=j,order=ix,groups=len(targets),requests=len(raw),geometry_jobs=g0["unique_jobs"],
                gpu_host=socket.gethostname().split(".")[0],cpu_host=cpu_host or socket.gethostname().split(".")[0],
                workers=g0["workers"],qualified=sum(z["d4_qual"] for z in outcome),valid_unique=sum(z["d4_unique"] for z in outcome),
                valid=sum(z["d4_valid"] for z in outcome))
            trc=dict(base,mode="cold_independent_batch",wall=elapsed,prefill_s=sum(v.get("prefill_gpu_timeline_s",0.) for v in tm),
                     suffix_s=sum(v.get("suffix_gpu_timeline_s",0.) for v in tm),fields_host_s=sum(v.get("field_lookup_sample_sync_s",0.) for v in tm),
                     decoder_wall=afterdecode-overall,reconstruction_wall=g0["seconds"],P0_wall=p0["wall_s"],
                     explicit_expand_s=sum(v.get("explicit_token_expand_s",0.) for v in tm),
                     c2_lookup_expand_s=sum(v.get("C2_lookup_expand_support_s",0.) for v in tm),
                     c2_first_or_bpe_commit_s=sum(v.get("C2_commit_first_or_BPE_span_s",0.) for v in tm),
                     d4_final_readout_wall=d4_wall,
                     ALIGNN_wall=al["wall_s"],metrics_wall=m0["seconds"],exact_work_reuse=g0["exact_work_reuse"])
            st.append(trc)
            save(root/"system_cold_receipt.json",trc)
            # Same-arm cache: verify every model output matches, then select from that content-addressed cold output.
            h=perf_counter()
            res=arm_resources(a,cand[a],"cuda")
            replay=[]
            for t in targets:
                re,_=gen(res,cand[a],a,t,8,scope,g,diagnostic=False)
                replay.extend(re)
            release_model(res)
            ids={r["request_id"]:r for r in raw}
            assert len(ids)==len(replay)
            assert all((r["token_ids"],r["terminal"],r["tape_sha256"]) ==
                       (ids[r["request_id"]]["token_ids"],ids[r["request_id"]]["terminal"],ids[r["request_id"]]["tape_sha256"])
                       for r in replay)
            hit=summarize_result(root,a)
            assert hit==outcome
            st.append(dict(base,mode="hot_same_arm_exact_endpoints",wall=perf_counter()-h,
                cache_hits=len(replay),endpoint_manifest_sha=sha(root/"evaluation/work/endpoint_records.json")))
            meta.extend(dict(base,**z) for z in outcome)
            print("S5",j,a,round(elapsed,1),base["qualified"],flush=True)
            save(root/"system_cold_hot_receipt.json",dict(cold=trc,hot=st[-1]))
    table(d/"P159S5_End_to_End_Timing.csv",st)
    table(d/"Per_Target_Qualified_Results.csv",meta)
    save(MAN/"s5_done.json",dict(cold_pairs=5,hot_pairs=5,arm_count=3,status="PASS",cpu_host=cpu_host,
        variant="split-host recovery" if cpu_host else "co-located"))

def e2e_split_host(lease):
    proof=MAN/"s5_split_host_recovery.md"
    assert sha(proof)==(MAN/"s5_split_host_recovery.sha256").read_text().split()[0]
    assert (MAN/"e2e_process_exit.txt").read_text().strip()=="1"
    assert read(MAN/"cpu_quality_delivery.json")["status"] in ("PASS","PARTIAL")
    e2e(lease,cpu_host="compute-2")

if __name__=="__main__":
    task,lease=sys.argv[1:]
    lk=read(lease)
    fn=ROOT/"logs"/f"nvml_{task}.csv"
    with fn.open("x") as tele:
        p=subprocess.Popen(["nvidia-smi","-i",lk["uuid"],"--query-gpu=timestamp,utilization.gpu,utilization.memory,memory.used,power.draw,temperature.gpu","--format=csv","--loop-ms=500"],stdout=tele,stderr=subprocess.STDOUT)
        try:
            globals()[task](lease)
        finally:
            p.terminate()
            p.wait(timeout=8)
