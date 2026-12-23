"""Run frozen C0/C2 decoders on P116-only conditions and shared request tapes."""
from collections import Counter
import hashlib
import os
from pathlib import Path
import socket
import sys
import time

import numpy as np
import torch
from b2_prompt import ScopedScheduler
from comb112 import dense_check
from generate115 import B2Unmasked, b0_reference, setup
from io111 import emit, read, save, sha
from request_state_manager import stream

H=Path(__file__).resolve().parents[1]
M,D=H/"manifests",H/"data"

def guard(path, expected):
    assert sha(path)==expected,path

def lock_check(stage):
    for n in ("admission","protocol","run_sources","aligned_sources"):
        for line in (M/f"{n}.sha256").read_text().splitlines():
            h,p=line.split("  ",1)
            guard(H/p,h)
    lk=read(M/"experiment_lock.json")
    assert lk["status"]=="PASS" and lk["K"]==8 and lk["R"]==3
    guard(H/"reports/P116_Test_Set_Manifest.csv",lk["target_manifest_sha"])
    for name,digest in lk["files"].items():
        guard(Path(name),digest)
    panel=lk["panels"][stage]
    path=H/panel["request_path"]
    guard(path,panel["request_sha"])
    spec=read(path)
    assert len(spec)==panel["requests"]==len({r["request_id"] for r in spec})
    assert all(hashlib.sha256(stream(r).astype("<f8").tobytes()).hexdigest()==r["tape_sha256"] for r in spec)
    return lk,spec

def cpu():
    assert os.environ["CUDA_VISIBLE_DEVICES"]=="" and not torch.cuda.is_initialized()
    torch.set_num_threads(1)
    lk,spec=lock_check("pilot")
    result=[]
    for c in lk["models"]:
        seed=c["training_seed"]
        m,g,cfg=setup(lk,c,"cpu")
        specs=[r for r in spec if r["training_seed"]==seed and r["draw_index"]==0][:18]
        # Exercise every external prefill, with no suffix sampling.
        for stage in ("pilot","test"):
            input_list=read(M/f"{stage}_targets.json")
            for r in input_list:
                from mask30 import Masks,Prefix
                masks= Masks(g)
                prefix=Prefix(g)
                for pos,tok in enumerate(r["prompt"]):
                    assert tok in masks.allowed_ids(prefix,415-pos),(stage,r["target_id"],pos)
                    prefix.append(g.itos[tok])
                assert prefix.phase=="second" and prefix.coverage_bits==0
        arm=[cls(m,g,cfg,"cpu",trace=True) for cls in (B2Unmasked,ScopedScheduler)]
        with torch.inference_mode():
            for s in arm:
                for r in specs:s.submit_request(r)
                s.schedule_iteration()
            _,(dense,chosen)=b0_reference(m,g,specs,steps=1)
        diff=[]
        for i,r in enumerate(specs):
            k=r["request_id"],len(r["prompt"])
            a,b=(s.trace[k] for s in arm)
            assert np.array_equal(a[0],b[0]) and a[-1]==chosen[i]
            assert len(a[3])==183 and 0<len(b[3])<183
            diff.append(float(np.max(np.abs(a[0]-dense[i]))))
        assert max(diff)<=1e-4
        result.append(dict(seed=seed,positions=len(diff),max_dense_error=max(diff),paired_logits_bitwise=True))
        del arm,m
    assert not torch.cuda.is_initialized()
    save(M/"cpu_gate.json",dict(status="PASS",tests=result))
    print(result,flush=True)

def fixed_group_exact(model, grammar, config, specs):
    a, b=(cls(model,grammar,config,"cuda:0",trace=True) for cls in (B2Unmasked,ScopedScheduler))
    with torch.inference_mode():
        for x in (a,b):
            for spec in specs:
                x.submit_request(spec)
            x.schedule_iteration()
    assert a.trace.keys()==b.trace.keys() and len(a.trace)==len(specs)
    assert all(np.array_equal(a.trace[k][0],b.trace[k][0]) for k in a.trace)
    return len(specs)

def same_prefix(records, old, current):
    count=0; exact=0; maximum=0.; first=0; first_top=True; legal_top=True
    for req,r in records.items():
        prev=old["records"][req]
        p=len(r["prompt"])
        for j,(a,b) in enumerate(zip(prev["token_ids"],r["token_ids"],strict=False),1):
            key=(req,j-1)
            if j-1>=p and key in old["trace"] and key in current:
                x,y=old["trace"][key][0],current[key][0]
                allowed=current[key][3]
                if j-1==p:
                    first+=1
                    first_top &= x.argmax()==y.argmax()
                if allowed:
                    legal_top &= x[list(allowed)].argmax()==y[list(allowed)].argmax()
                count+=1
                exact+=int(np.array_equal(x,y))
                maximum=max(maximum,float(np.max(np.abs(x-y))))
            if a!=b:break
    assert count>=len(records)
    return dict(first=first,same=count,bitwise=exact,max_abs=maximum,
                first_top1_equal=bool(first_top),common_legal_top1_equal=bool(legal_top))

def run(stage):
    lk,spec=lock_check(stage)
    assert read(M/"cpu_gate.json")["status"]=="PASS"
    if stage=="test":assert read(M/"pilot_gate.json")["status"]=="PASS"
    assert os.environ["P116_UUID"]==os.environ["CUDA_VISIBLE_DEVICES"]
    assert socket.gethostname().split(".")[0]==os.environ["P116_HOST"]
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    assert torch.cuda.device_count()==1 and "H20" in torch.cuda.get_device_name()
    out=D/stage
    out.mkdir(exist_ok=False)
    collected=[];reports=[]
    for entry in lk["models"]:
        seed=entry["training_seed"]
        m,g,cfg=setup(lk,entry,"cuda:0")
        candidates=[r for r in spec if r["training_seed"]==seed]
        torch.cuda.reset_peak_memory_stats()
        for index in range(0,len(candidates),208):
            batch=candidates[index:index+208]
            first={}
            exact_group=fixed_group_exact(m,g,cfg,batch[:20]) if index==0 else None
            for name,construct in (("C0",B2Unmasked),("C2",ScopedScheduler)):
                s=construct(m,g,cfg,"cuda:0",trace=index==0)
                t=time.monotonic()
                with torch.inference_mode():
                    for r in batch:s.submit_request(r)
                    while s.waiting or s.active:s.schedule_iteration()
                    torch.cuda.synchronize()
                wall=time.monotonic()-t
                result=s.collect_metrics()
                rr=result["records"]
                assert result["request_count"]==len(batch)==len(rr)
                for x in rr:
                    assert x["token_ids"][:len(x["prompt"])]==x["prompt"]
                    assert x["terminal"] not in ("FAILED","TIMEOUT","CANCELLED")
                    x.update(record_id=name+":"+x["request_id"],policy=name,rng_stream_id=x["request_id"])
                    if x["terminal"]!="EOS_FINISHED" or x["readout_status"]!="OK":x["slices"]=""
                path=out/f"{seed}_{name}_{index:04d}"
                check=None
                if index==0:
                    with torch.inference_mode():check=dense_check(m,g,rr,s.trace,count=7)
                    if name=="C0":
                        first=dict(trace=s.trace,records={r["request_id"]:r for r in rr})
                    np.savez_compressed(path.with_suffix(".npz"),request=np.array([i for i,j in s.trace]),
                         position=np.array([j for i,j in s.trace]),logits=np.stack([v[0] for v in s.trace.values()]),
                         chosen=np.array([v[-1] for v in s.trace.values()]))
                save(path.with_suffix(".json"),rr)
                if name=="C2" and index==0:
                    paired=same_prefix({r["request_id"]:r for r in rr},first,s.trace)
                    paired["fixed_group_bitwise"]=exact_group
                    save(path.with_name(path.name+"_parity.json"),paired)
                    assert paired["first"]==len(batch) and paired["max_abs"]<=1e-4 and paired["first_top1_equal"] and paired["common_legal_top1_equal"],paired
                    check.update(paired)
                emit(path.with_name(path.name+"_iterations.csv"),result["iterations"])
                collected.extend(rr)
                reports.append(dict(seed=seed,decode=name,sampling_seconds=wall,n=len(rr),parity=check,
                     terminal=dict(Counter(r["terminal"] for r in rr)),
                     peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved()))
                print(stage,seed,name,index,len(rr),round(wall,3),check,flush=True)
                del s
        del m
    assert len(collected)==len({r["record_id"] for r in collected})==2*len(spec)
    index={r["request_id"]:r for r in spec}
    for r in collected:
        q=index[r["request_id"]]
        assert all(r[k]==q[k] for k in ("training_seed","sampling_seed","tape_sha256","condition","composition","target_id","prompt"))
    save(out/"generated.json",collected)
    save(out/"generation_receipt.json",dict(status="PASS",requests=len(collected),generated_sha256=sha(out/"generated.json"),
            device=os.environ["P116_UUID"],paired_tapes=True,timings=reports))

if __name__=="__main__":cpu() if sys.argv[1]=="cpu" else run(sys.argv[1])
