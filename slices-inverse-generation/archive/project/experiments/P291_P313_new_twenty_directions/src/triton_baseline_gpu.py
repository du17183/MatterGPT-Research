"""Strong no-sort Triton baseline and direct low-precision linear microbenchmarks."""
from pathlib import Path
import csv,json
import numpy as np
import torch
import triton
import triton.language as tl
from torch.nn import functional as F
from gpu_i07 import ROOT,load_function,times
from model_pilots import emit
from runtime_pilots import philox,key64

@triton.jit
def legal_cdf(z,mask,u,out,tok,V:tl.constexpr,B:tl.constexpr):
    row=tl.program_id(0)
    x=tl.arange(0,B)
    ix=row*V+x
    a=tl.load(mask+ix,x<V,0).to(tl.int1)
    q=tl.load(z+ix,x<V,0.)
    selected=tl.where(a,q,-float("inf"))
    peak=tl.max(selected,0)
    vals=tl.where(a,tl.exp(q-peak),0.)
    weight=tl.sum(vals,0)
    cdf=tl.cumsum(vals)/weight
    u0=tl.load(u+row).to(tl.float32)
    winner=tl.min(tl.where(a & (cdf>=u0),x,B),0)
    tl.store(out+ix,vals/weight,x<V)
    tl.store(tok+row,winner)

@torch.inference_mode()
def main():
    torch.cuda.set_device(0)
    torch.backends.cuda.matmul.allow_tf32=False
    rows=list(csv.DictReader((ROOT/"build/frozen_readouts.csv").open()))
    g=np.load(ROOT/"build/frozen_readouts.npz")
    weight=torch.tensor(g["weight"],device="cuda")
    proposed=load_function(ROOT/"build/fast_sample.cubin","cdf_legal")
    data=[];p2=[]
    for cohort in ("dev","val","disc"):
        candidates=[i for i,r in enumerate(rows) if r["cohort"]==cohort]
        for batch in (1,8,32):
            ids=candidates[::max(1,len(candidates)//batch)][:batch]
            h=torch.tensor(g["hidden"][ids],device="cuda")
            a=torch.tensor(g["legal"][ids],device="cuda")
            z=F.linear(h,weight)
            u=torch.tensor([(philox(key64(rows[j]["row_id"]),int(rows[j]["position"]))+.5)/2**32 for j in ids],
                           device="cuda",dtype=torch.float64)
            p=torch.empty_like(z)
            ix=torch.empty(batch,dtype=torch.int32,device="cuda")
            q=torch.empty_like(z)
            iy=torch.empty_like(ix)
            def triton_cdf():
                legal_cdf[(batch,)](z,a,u,p,ix,183,256)
                return p,ix
            def cuda_cdf():
                proposed(batch,256,(z,a,u,q,iy,batch))
                return q,iy
            def torch_cdf():
                q=z.masked_fill(~a,-torch.inf).double().softmax(-1)
                return q,(q.cumsum(-1)<u[:,None]).sum(-1).int()
            tr,tok=triton_cdf();ref,it=torch_cdf();cc,op=cuda_cdf()
            error=max(float((tr-ref).abs().max()),float((cc-ref).abs().max()))
            assert torch.equal(tok,it) and torch.equal(op,it) and error<2e-6
            for rep,meth,us,host in times(dict(triton=triton_cdf,cuda=cuda_cdf,torch_cdf=torch_cdf),repeats=11,iters=75):
                data.append(dict(cohort=cohort,batch=batch,method=meth,repeat=rep,gpu_us=us,host_us=host,err=error,
                                 scope="real frozen supports, same inverse-CDF order and uniform"))
            hv={name:h.to(dt) for name,dt in (("fp16",torch.float16),("bf16",torch.bfloat16))}
            wv={name:weight.to(val.dtype) for name,val in hv.items()}
            b={"fp32":lambda:F.linear(h,weight)}
            for name in hv:
                b[name]=lambda name=name:F.linear(hv[name],wv[name])
            # Preserve native w rows by padding only the legal projection dimensions.
            if batch in (8,32) and hasattr(torch,"_scaled_mm"):
                try:
                    x=F.pad(h,(0,0,0,(-len(h))%16)).to(torch.float8_e4m3fn).contiguous()
                    wt=F.pad(weight,(0,0,0,(-len(weight))%16)).to(torch.float8_e4m3fn).contiguous()
                    one=torch.ones((),device="cuda")
                    fp8=lambda:torch._scaled_mm(x,wt.T,scale_a=one,scale_b=one,out_dtype=torch.float16)[:batch,:183]
                    fp8()
                    b["fp8_unscaled_padded"]=fp8
                except RuntimeError as err:
                    print("FP8 adapter rejected",batch,str(err),flush=True)
            for rep,arm,us,host in times(b,repeats=9,iters=80):
                top1=int((b[arm]().float().masked_fill(~a,-torch.inf).argmax(-1)==z.masked_fill(~a,-torch.inf).argmax(-1)).sum())
                p2.append(dict(cohort=cohort,batch=batch,method=arm,repeat=rep,gpu_us=us,host_us=host,top1=top1,
                    scope="LM head GEMM only, cast and quant-scale excluded"))
    emit(6,data,"triton_baseline.csv")
    emit(2,p2,"gpu.csv")
if __name__=="__main__":
    main()
