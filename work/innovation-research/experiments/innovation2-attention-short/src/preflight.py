"""Validate and warm the actual strided cache signatures before full process timing."""
import json
from pathlib import Path
from time import perf_counter

import torch
import torch.nn.functional as F

from short_attention import attention


def main():
    torch.manual_seed(428680)
    torch.set_num_threads(1)
    device="cuda"
    b,h,d,allocation=6,8,64,416
    q=torch.randn((b,3*h*d),device=device).split(h*d,-1)[0].reshape(b,h,1,d)
    k,v=(torch.randn((b,h,allocation,d),device=device) for _ in range(2))
    start=perf_counter()
    checks=[]
    for cap in (112,222,416):
        shape=(k[:,:,:cap],v[:,:,:cap])
        indices=torch.arange(cap,device=device)
        errors=[]
        for end in (0,cap//2,cap-2):
            pos=torch.tensor([end],device=device,dtype=torch.long)
            valid=(indices<=end)[None,None,None,:]
            base=F.scaled_dot_product_attention(q,*shape,attn_mask=valid,dropout_p=0.)
            out=attention(q,*shape,pos)
            errors.append((base-out).abs().max().item())
            assert torch.allclose(out,base,rtol=3e-5,atol=4e-6)
        checks.append(dict(capacity=cap,max_abs=max(errors),q_stride=q.stride(),k_stride=shape[0].stride()))
    elapsed=perf_counter()-start
    result=dict(device=torch.cuda.get_device_name(),first_use_and_preflight_s=elapsed,checks=checks)
    path=Path(__file__).resolve().parents[1]/"raw/attention-preflight.json"
    path.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
