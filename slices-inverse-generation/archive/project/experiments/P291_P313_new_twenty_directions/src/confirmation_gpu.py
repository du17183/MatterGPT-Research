"""Narrow strong baseline and certified periodic distance verification on H20."""
from pathlib import Path
import csv,json
from time import perf_counter
import numpy as np
import torch
from torch.nn import functional as F
from gpu_i07 import ROOT, load_function, times, ar, CP,conditions,sha
from model_pilots import emit
from runtime_pilots import philox,key64
from lab268 import C2,WINDOW,TOKENS,Masks,new_state
from kv_cache_compaction import SlotKV
import importlib.util

def r18():
    func=load_function(ROOT/"build/new_kernels.cubin","periodic_norm")
    args=np.load(ROOT/"build/geometry_inputs.npz")
    source=list(csv.DictReader((ROOT/"P310_J18/pilot.csv").open()))
    frac,cell,bounds,ref=[args[n] for n in ("frac","cell","bounds","reference")]
    rows=[]
    for cohort in ("dev","val","disc"):
        idx=[i for i,r in enumerate(source) if r["cohort"]==cohort]
        for batch in (8,32):
            ids=idx[:batch]
            f,c,b=[torch.as_tensor(t[ids],device="cuda") for t in (frac,cell,bounds)]
            out=torch.empty(len(ids),device="cuda",dtype=torch.float64)
            def exact():
                func((len(ids)+31)//32,32,(f,c,b,out,len(ids)))
                return out
            i=torch.cartesian_prod(*[torch.arange(-1,2,dtype=f.dtype,device="cuda")]*3)
            simple=lambda:torch.linalg.vector_norm(torch.bmm(f[:,None]+i,c),dim=-1).min(dim=1).values
            err=float(np.abs(exact().cpu().numpy()-ref[ids]).max())
            e27=float(np.abs(simple().cpu().numpy()-ref[ids]).max())
            assert err<=1e-9,(cohort,batch,err)
            for rep,method,gtime,htime in times(dict(certified=exact,fast_27=simple),repeats=9,iters=60):
                rows.append(dict(cohort=cohort,batch=len(ids),method=method,repeat=rep,gpu_us=gtime,host_us=htime,
                    max_error_A=err,error_27_A=e27,max_R=int(b.max()),pair_count=len(ids),scope="single-pair per CIF, not full P96"))
    emit(18,rows,"gpu.csv")

def j06():
    fn=load_function(ROOT/"build/fast_sample.cubin","cdf_legal")
    paths=ROOT/"P313_final_report/independent"
    rows=[json.loads(line) for line in (paths/"requests.jsonl").open()]
    model=ar.load(CP,"cuda")
    props,_=conditions()
    phase_timings=[]
    compare=[]
    for batch in (1,8,32):
        for offset in (0,32,64):
            pool=rows[offset:offset+32:32//batch]
            T=min(48,min(len(r["tokens"]) for r in pool))
            ids=[r["tokens"][:T] for r in pool]
            x=torch.tensor([[ar.BOS,*seq] for seq in ids],device="cuda")
            y=torch.tensor((np.array([r["condition"] for r in pool])-props["loc"])/props["scale"],dtype=torch.float32,device="cuda")
            sym=y.new_zeros((batch,7))
            z=model(x,prop=y,sym=sym)[0][:,-1].contiguous()
            a=torch.zeros_like(z,dtype=torch.bool)
            masks=Masks(C2)
            for i,ids_i in enumerate(ids):
                s=new_state()
                for t in ids_i:s.append(TOKENS[t])
                a[i,list(masks.allowed_ids(s,WINDOW-T))]=True
            assert bool(a.any(-1).all())
            u=torch.as_tensor([(philox(key64(r["row_id"]),T)+.5)/2**32 for r in pool],dtype=torch.float64,device="cuda")
            p=torch.zeros_like(z)
            out=torch.full((batch,),-1,device="cuda",dtype=torch.int32)
            def proposed():
                fn(batch,256,(z,a,u,p,out,batch))
                return p,out
            def dense():
                p=z.masked_fill(~a,-torch.inf).double().softmax(-1)
                t=(p.cumsum(-1)<u[:,None]).sum(-1).int()
                return p,t
            g=torch.Generator(device="cuda").manual_seed(291313)
            def native():
                p=z.masked_fill(~a,-torch.inf).softmax(-1)
                return p,torch.multinomial(p,1,generator=g).view(-1)
            ref,ix=dense()
            prob,j=proposed()
            err=float((ref-prob).abs().max())
            assert err<2e-6 and torch.equal(j,ix)
            cache=SlotKV(model,batch)
            slot=list(range(batch))
            cache.prefill(slot,y,sym)
            for t in range(T+1):
                res=cache.decode(slot,[t]*batch,x[:,t:t+1])
            assert float((res[:,0]-z).abs().max())<7e-5
            f=lambda:cache.decode(slot,[T]*batch,x[:,-1:])
            original=model.head
            model.head=torch.nn.Identity()
            try:
                for rep,arm,gpu,host in times({"cached_backbone_only":f},repeats=9,iters=80):
                    phase_timings.append(dict(batch=batch,offset=offset,T=T,repeat=rep,arm=arm,gpu_us=gpu,host_us=host))
            finally:model.head=original
            for rep,arm,gpu,host in times(dict(cached_decode_full=f,dense_id_cdf=dense,native_multinomial=native,cuda_legal_cdf=proposed),
                                       repeats=11,iters=60):
                compare.append(dict(batch=batch,offset=offset,T=T,arm=arm,repeat=rep,gpu_us=gpu,host_us=host,
                    prob_max_abs=err,same_seed_tokens=True if arm in ("dense_id_cdf","cuda_legal_cdf") else "",
                    scope="P259 independent frozen readouts, rows may repeat across batch arms"))
    path=ROOT/"P313_final_report/independent"
    for data,name in ((compare,"J06_optimized_gpu.csv"),(phase_timings,"backbone_gpu.csv")):
        with (path/name).open("x",newline="") as s:
            w=csv.DictWriter(s,fieldnames=list(data[0]));w.writeheader();w.writerows(data)

@torch.inference_mode()
def main():
    torch.cuda.set_device(0)
    torch.backends.cuda.matmul.allow_tf32=False
    t=perf_counter()
    print("device",torch.cuda.get_device_properties(0),flush=True)
    print("third-party import specs", {name: importlib.util.find_spec(name) is not None
          for name in ("triton","flashinfer","cutlass","torch")},flush=True)
    r18()
    j06()
    print("complete",perf_counter()-t,flush=True)
if __name__=="__main__":
    main()
