"""Screen a single-query short-context FP32 attention kernel on MatterGPT shapes."""
import json
from pathlib import Path

import torch
import torch.nn.functional as F
import triton
import triton.language as tl

from mask_check import replay_ms


@triton.jit
def short_attention(query, key, value, output, position, npos:tl.constexpr,
                    tile:tl.constexpr, dim:tl.constexpr):
    row=tl.program_id(0)
    time=tl.arange(0,tile)
    channels=tl.arange(0,dim)
    pos=tl.load(position)
    allowed=(time<npos)&(time<=pos)
    offsets=row*npos*dim+time[:,None]*dim+channels[None,:]
    q=tl.load(query+row*dim+channels)
    k=tl.load(key+offsets,allowed[:,None],other=0.)
    raw_scores=tl.sum(k*q[None,:],1)*(1.0/(dim**0.5))
    logits=tl.where(allowed,raw_scores,-float("inf"))
    probabilities=tl.exp(logits-tl.max(logits,0))
    probabilities=probabilities/tl.sum(probabilities,0)
    v=tl.load(value+offsets,allowed[:,None],other=0.)
    h=tl.sum(v*probabilities[:,None],0)
    tl.store(output+row*dim+channels,h)


def compare(cap):
    batches,heads,width=6,8,64
    create=lambda n:torch.randn((batches,heads,n,width),device="cuda",dtype=torch.float32)
    q,k,v=create(1),create(cap),create(cap)
    position=torch.tensor(cap-2,device="cuda",dtype=torch.int32)
    time_id=torch.arange(cap,device="cuda",dtype=torch.int32)
    y=torch.empty_like(q)
    def baseline():
        return F.scaled_dot_product_attention(q,k,v,attn_mask=(time_id<=position)[None,None,None,:],dropout_p=0.)
    def fused():
        short_attention[(batches*heads,)](q,k,v,y,position,cap,triton.next_power_of_2(cap),width,num_warps=8)
        return y
    errors=[]
    for end in (0,cap//2,cap-2):
        position.fill_(end)
        a,b=baseline(),fused()
        errors.append((a-b).abs().max().item())
        assert torch.allclose(a,b,rtol=3e-5,atol=4e-6), (cap,end,errors[-1])
    base,new=replay_ms(baseline,interval=32),replay_ms(fused,interval=32)
    return dict(capacity=cap,reference_us=1000*base,prototype_us=1000*new,
                speedup=base/new,max_abs_error=max(errors),
                input="Synthetic FP32 tensors shaped as 2 stems, 3 draws, 8 heads, 64 channels")


def main():
    torch.set_num_threads(1)
    torch.manual_seed(581632)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    info=dict(device=torch.cuda.get_device_name(),blocks=[compare(x) for x in (112,222,416)],
              status="Operator screening, no C2 or model-output parity claim")
    path=Path(__file__).resolve().parents[1]/"raw/attention-probe.json"
    path.write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info,indent=2))


if __name__=="__main__":
    main()
