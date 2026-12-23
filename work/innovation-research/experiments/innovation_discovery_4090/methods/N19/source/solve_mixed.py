"""RTX 4090 batch kernel screen using real Stage 2 linearizations."""
import csv
import json
from pathlib import Path
import sys
from time import perf_counter,process_time
import numpy as np
import torch

src,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True)
torch.set_num_threads(1)
torch.set_float32_matmul_precision("highest")
dev=torch.device("cuda:0")
assert torch.cuda.is_available()
samples=[]
for file in sorted(src.glob("d*/linearization_0.npz")):
    a=np.load(file)
    samples.append((a["jacobian"]*(a["upper"]-a["lower"]),a["residual"]))
assert samples
n=max(j.shape[0] for j,_ in samples)
m=max(j.shape[1] for j,_ in samples)
stats=[]
for B in (8,32,128):
    # Repeat six real linearizations to benchmark device occupancy. Repetitions
    # do not increase the number of distinct cases.
    jp=np.zeros((B,n,m),np.float64)
    rp=np.zeros((B,n,1),np.float64)
    for i in range(B):
        j,r=samples[i%len(samples)]
        jp[i,:j.shape[0],:j.shape[1]]=j
        rp[i,:len(r),0]=r
    def build(J,r):
        H=J.mT@J
        b=-(J.mT@r)
        damp=H.diagonal(dim1=-2,dim2=-1).amax(-1).clamp_min(1e-3)*1e-7
        H=H+torch.diag_embed(damp[:,None].expand(-1,H.shape[-1]))
        return H,b
    jd,rd=torch.from_numpy(jp),torch.from_numpy(rp)
    Hc,bc=build(jd,rd)
    H,b=build(jd.to(dev),rd.to(dev))
    dref=torch.linalg.solve_ex(H,b).result
    for rep in range(5):
        for arm in ("cpu_fp64","gpu_fp64","gpu_fp32_guarded") if rep%2==0 else ("gpu_fp32_guarded","gpu_fp64","cpu_fp64"):
            torch.cuda.synchronize()
            begin,cpu=perf_counter(),process_time()
            bad=0
            initial=None
            if arm=="cpu_fp64":
                h,b0=build(jd,rd)
                y=torch.linalg.solve_ex(h,b0).result.to(dev)
            elif arm=="gpu_fp64":
                h,b0=build(jd.to(dev),rd.to(dev))
                y=torch.linalg.solve_ex(h,b0).result
            else:
                j32=jd.to(dev,dtype=torch.float32)
                r32=rd.to(dev,dtype=torch.float32)
                h,b0=build(j32,r32)
                z=torch.linalg.solve_ex(h,b0)
                y=z.result.double()
                check_H,check_b=build(jd.to(dev),rd.to(dev))
                initial=(check_H@y-check_b).norm(dim=(1,2))/check_b.norm(dim=(1,2)).clamp_min(1e-15)
                mask=(initial>5e-8)|(~torch.isfinite(initial))|(z.info!=0)
                bad=int(mask.sum())
                if bad:
                    # Solve only rejected lanes in full FP64. H and b are the
                    # FP64 oracle; their build is charged below per repetition.
                    y[mask]=torch.linalg.solve_ex(check_H[mask],check_b[mask]).result
            torch.cuda.synchronize()
            wall,cpu=perf_counter()-begin,process_time()-cpu
            residual=(H@y-b).norm(dim=(1,2))/b.norm(dim=(1,2)).clamp_min(1e-15)
            stats.append(dict(batch=B,distinct_inputs=len(samples),repeat=rep,arm=arm,wall_s=wall,cpu_core_s=cpu,
                              fallback_lanes=bad,max_fp64_backward_error=float(residual.max()),
                              max_initial_error=float(initial.max()) if initial is not None else "",
                              max_absolute_step_difference=float((y-dref).abs().max())))
with (out/"linear_solve_microbench.csv").open("w") as f:
    writer=csv.DictWriter(f,list(stats[0]))
    writer.writeheader()
    writer.writerows(stats)
print(json.dumps(dict(real_inputs=len(samples),rows=len(stats),scope="normal_equation_probe_with_fp64_guard_only")))
