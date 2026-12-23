"""Frozen I07 CUDA microbenchmark on genuine P195 readouts."""
from pathlib import Path
import csv
import ctypes as c
import json
import time
import random
import statistics
import numpy as np
import torch
from torch.nn import functional as F
from lab268 import ar, CP, conditions, sha

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parent/"P268_P290_constrained_generation_second_contribution"
OUT=ROOT/"P290_I07_GPU_followup"

def checked(code):
    if code:
        raise RuntimeError(f"CUDA driver result {code}")

def load_function(path,name):
    lib=c.CDLL("libcuda.so.1")
    ptr=c.c_void_p()
    checked(lib.cuModuleLoad(c.byref(ptr),str(path).encode()))
    func=c.c_void_p()
    checked(lib.cuModuleGetFunction(c.byref(func),ptr,name.encode()))
    def invoke(grid,block,args):
        args=[c.c_void_p(v.data_ptr()) if isinstance(v,torch.Tensor) else c.c_int(v) for v in args]
        arr=(c.c_void_p*len(args))(*(c.addressof(v) for v in args))
        checked(lib.cuLaunchKernel(func,c.c_uint(grid),1,1,c.c_uint(block),1,1,0,
            c.c_void_p(torch.cuda.current_stream().cuda_stream),arr,None))
    return invoke

def times(methods,repeats=11,iters=70,key=291313):
    rng=random.Random(key)
    for f in methods.values():
        for _ in range(15):
            f()
    torch.cuda.synchronize()
    rows=[]
    for rep in range(repeats):
        keys=list(methods)
        rng.shuffle(keys)
        for mode in keys:
            start,end=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
            start.record()
            t0=time.perf_counter_ns()
            for i in range(iters):
                methods[mode]()
            end.record()
            end.synchronize()
            rows.append((rep,mode,start.elapsed_time(end)*1000/iters,(time.perf_counter_ns()-t0)/1000/iters))
    return rows

def same_distribution(a,b,offset):
    tv=0.
    diff=0
    sample=0
    for l,r in zip(offset[:-1],offset[1:],strict=True):
        x=a[l:r].double().softmax(0)
        y=b[l:r].double().softmax(0)
        tv=max(tv,float((x-y).abs().sum())*.5)
        diff+=int(a[l:r].argmax()!=b[l:r].argmax())
        u=torch.linspace(.005,.995,101,device=x.device,dtype=x.dtype)
        sample+=int((torch.searchsorted(x.cumsum(0),u)!=torch.searchsorted(y.cumsum(0),u)).sum())
    return tv,diff,sample

@torch.inference_mode()
def main():
    t0=time.perf_counter()
    torch.cuda.set_device(0)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    fn=load_function(OLD/"build/c2_kernels.cubin","c2_legal_head")
    npz=np.load(ROOT/"build/frozen_readouts.npz")
    mh=list(csv.DictReader((ROOT/"build/frozen_readouts.csv").open()))
    h_all=torch.tensor(npz["hidden"],device="cuda")
    weight=torch.tensor(npz["weight"],device="cuda")
    legal=npz["legal"]
    assert weight.shape==(183,96) and len(mh)==len(legal)
    print("CUDA",torch.cuda.get_device_name(),torch.cuda.get_device_capability(),torch.__version__,flush=True)
    values=[]
    guards=[]
    for cohort in ("dev","val","disc"):
        selected=[i for i,r in enumerate(mh) if r["cohort"]==cohort]
        for batch in (1,8,32):
            for mode in ("short","wide"):
                family=[i for i in selected if (int(legal[i].sum())<=16)==(mode=="short")]
                if len(family)<batch:continue
                rows=family[::max(1,len(family)//batch)][:batch]
                h=h_all[rows].contiguous()
                offsets=[0]
                flat=[]
                rid=[]
                for b,j in enumerate(rows):
                    ids=np.flatnonzero(legal[j]).tolist()
                    flat.extend(ids)
                    rid.extend([b]*len(ids))
                    offsets.append(len(flat))
                index=torch.tensor(flat,device="cuda")
                row=torch.tensor(rid,device="cuda")
                offsets_d=torch.tensor(offsets,device="cuda",dtype=torch.int32)
                index_d=index.int()
                row_d=row.int()
                out=torch.empty(len(flat),device="cuda")
                def fused():
                    fn((len(flat)+3)//4,128,(h,weight,offsets_d,index_d,row_d,out,len(flat)))
                    return out
                methods=dict(dense=lambda:F.linear(h,weight)[row,index],
                    gather=lambda:(h.index_select(0,row)*weight.index_select(0,index)).sum(-1),
                    fused=fused)
                ref=methods["dense"]()
                for meth in ("gather","fused"):
                    got=methods[meth]()
                    v,d,s=same_distribution(ref,got,offsets)
                    err=float((got-ref).abs().max())
                    guards.append(dict(cohort=cohort,batch=batch,width=mode,arm=meth,max_abs=err,tv=v,top1_changed=d,quantile_changed=s,n_logits=len(flat)))
                    assert err<=2e-5 and v<=1e-5 and not(d or s), guards[-1]
                for repeat,method,gpu,wall in times(methods,key=291313+batch):
                    values.append(dict(cohort=cohort,batch=batch,width=mode,method=method,repeat=repeat,
                        gpu_us=gpu,host_us=wall,n_logits=len(flat),total_vocab=183*batch,request_ids="|".join(mh[j]["row_id"] for j in rows)))
    for data,name in ((guards,"numerical_guards.csv"),(values,"measurements.csv")):
        with (OUT/name).open("x",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    (OUT/"receipt.json").write_text(json.dumps(dict(status="PASS",host="compute-2",config=ar.CONFIG,
        device=str(torch.cuda.get_device_properties(0)),gpu=torch.cuda.get_device_name(),torch=torch.__version__,
        checkpoint=sha(CP),cubin=sha(OLD/"build/c2_kernels.cubin"),seconds=time.perf_counter()-t0,n_rows=len(values),
        profiler="CUDA event timing; allocation and host enqueue included where exposed by same stream",
        global_throughput_measured=False),indent=2)+"\n")
    print("I07 PASS",len(values),"maximum numerical error",max(r["max_abs"] for r in guards),flush=True)
if __name__=="__main__":
    main()
