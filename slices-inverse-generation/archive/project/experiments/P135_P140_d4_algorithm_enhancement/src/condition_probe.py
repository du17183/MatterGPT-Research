"""Actual same-prefix fixed-MatterGPT condition intervention only."""
from time import perf_counter

import numpy as np
import torch

from generation import build,RUN,specs
from shared import arm,DIRS,read,dump,csv_write
from benchmark import tensor_inputs
from inference.scheduler_interface import Scheduler


def chunks(seq,width):
    return [seq[i:i+width] for i in range(0,len(seq),width)]


def stats(a,b):
    midpoint=(a+b)/2
    def k(x):
        return (x*(x.clamp_min(1e-15).log()-midpoint.clamp_min(1e-15).log())).sum(-1)
    return (a-b).abs().sum(-1)/2,(k(a)+k(b))/2


def main():
    torch.set_num_threads(1)
    model,grammar,config,entry=build()
    p=arm(408)
    rc=read(p/"data_admission.json")
    schedule=specs()
    q=read(DIRS[116]/"data/test/generated.json")
    history={(r["training_seed"],r["target_id"],r["draw_index"]):r for r in q if r["policy"]=="C2"}
    target=[r for r in schedule if r["draw_index"]==0]
    start=perf_counter()
    b=grammar.stoi[">"]
    eos=grammar.stoi["<"]
    result=[]
    rejected=None
    prop={"formation_energy_per_atom":-1.,"band_gap":1.}
    try:
        scheduler=Scheduler(model,grammar,config,"cpu")
        scheduler.submit_request(target[0]|{"condition":prop})
    except ValueError as ex:
        rejected=str(ex)
    assert rejected and "condition schema" in rejected
    for batch in chunks(target,4):
        state=[history[(9301,r["target_id"],0)] for r in batch]
        self_tokens=[r["token_ids"][:min(180,r["logical_tokens"])] for r in state]
        n=max(map(len,self_tokens))
        x=torch.tensor([[b]+v+[eos]*(n-len(v)) for v in self_tokens])
        base,sym=tensor_inputs(batch,grammar,"cpu")
        other=base+torch.tensor([[-.35] if j%2 else [.35] for j in range(len(batch))])
        with torch.inference_mode():
            a=model(x,prop=base,sym=sym)[0].softmax(-1)
            o=model(x,prop=other,sym=sym)[0].softmax(-1)
        tv,js=stats(a,o)
        for i,r in enumerate(batch):
            k0=len(r["prompt"])
            times=[("prefix",k0),("prefix+8",k0+8),("prefix+32",k0+32)]
            for tag,k in times:
                if k<len(self_tokens[i]):
                    result.append(dict(target=r["target_id"],composition=r["composition"],where=tag,tv=float(tv[i,k]),
                        js=float(js[i,k]),shift=float(other[i]-base[i]),same_tokens=True))
    csv_write(p/"paired_frozen_condition_logits.csv",result)
    report=dict(direction=408,status="STOP",gate1=False,gate2=False,training="NOT_RUN",
       n=len(target),actual_frozen_condition_test=True,forward_passes=2*len(chunks(target,4)),
       verified_groups=rc["verified_protocol_groups"],label_admission=rc,
       eform_steps={k:float(np.mean([x["tv"] for x in result if x["where"]==k]))
                    for k in ("prefix","prefix+8","prefix+32") if any(x["where"]==k for x in result)},
       bandgap_schema_rejection=rejected,model_sha=entry["sha256"],gpu_h=0,wall_s=perf_counter()-start,
       reason="固定组成前缀对形成能有可测响应，但无同计算协议认证反事实组成组，冻结模型也没有可改变的带隙输入")
    dump(p/"result.json",report)
    print("condition probes",report["eform_steps"],"eligible groups",report["verified_groups"],flush=True)


if __name__=="__main__":
    main()
