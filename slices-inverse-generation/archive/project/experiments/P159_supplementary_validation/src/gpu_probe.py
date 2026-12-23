"""Optional H20 training probe, separate from measured training performance."""
import sys
import torch,numpy as np
from core159 import *
from prep import corpus
from fit import setup,batch,objective
from wide159 import make_model
from resources import guard
from run import locks

g=guard(sys.argv[1])
p=ROOT/"S1_equal_compute_bpe"
tr,va=corpus()
q=locks()
out=[]
for arm in ("E1C","E2","BWC"):
    name=q[arm]["arm"]
    model=make_model(q[arm]).cuda()
    model.load_state_dict(torch.load(q[arm]["path"],map_location="cpu",weights_only=True)["model"],strict=True)
    cfg,d,_=setup(name,tr,va)
    opt=torch.optim.AdamW(model.parameters(),lr=0.,betas=(.9,.95),weight_decay=.01)
    ix=np.argsort(d[-1])[:8192]
    def step(ii):
        g.check()
        z=batch(cfg,d,ii,"cuda")
        with torch.profiler.record_function("zero_grad"):
            opt.zero_grad(set_to_none=True)
        with torch.autocast("cuda",torch.bfloat16):
            with torch.profiler.record_function("model_and_head_CE"):
                loss,_=objective(model,z,cfg)
        with torch.profiler.record_function("autograd"):
            loss.backward()
        with torch.profiler.record_function("adamw"):
            opt.step()
        torch.cuda.synchronize()
    step(ix[3072:3136]);step(ix[4800:4864])
    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU,torch.profiler.ProfilerActivity.CUDA],
                                record_shapes=True,with_flops=True) as profile:
        step(ix[3500:3564])
        step(ix[7000:7064])
    profile.export_chrome_trace(str(p/(arm+"_training_probe.json")))
    for e in profile.key_averages():
        out.append(dict(arm=arm,operator=e.key,count=e.count,cpu_s=e.cpu_time_total*1e-6,
                       device_s=getattr(e,"device_time_total",0)*1e-6,reported_flops=e.flops))
    del model,opt
    torch.cuda.empty_cache()
table(p/"Training_Profiler_Totals.csv",out)
