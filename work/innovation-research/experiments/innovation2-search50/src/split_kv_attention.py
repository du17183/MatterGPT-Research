"""One-token attention over compact conditional prefixes and private suffixes."""
import torch
import triton
import triton.language as tl


@triton.jit
def _update(q, k, v, start, count, columns, scale, peak, size, total, TILE: tl.constexpr, DIM: tl.constexpr):
    offsets=start+tl.arange(0,TILE)
    addresses=offsets[:,None]*DIM+columns[None,:]
    valid=offsets<count
    keys=tl.load(k+addresses,valid[:,None],other=0.)
    vals=tl.load(v+addresses,valid[:,None],other=0.)
    score=tl.sum(keys*q[None,:],axis=1)*scale
    score=tl.where(valid,score,-float("inf"))
    high=tl.maximum(tl.max(score,axis=0),peak)
    carry=tl.exp(peak-high)
    weights=tl.exp(score-high)
    size=carry*size+tl.sum(weights,axis=0)
    total=carry*total+tl.sum(vals*weights[:,None],axis=0)
    return high,size,total


@triton.jit(do_not_specialize=["USED"])
def _attention(query,pk,pv,sk,sv,owner,slots,out,
               PREFIX:tl.constexpr,HORIZON:tl.constexpr,USED,
               HEADS:tl.constexpr,DIM:tl.constexpr,TILE:tl.constexpr):
    pair=tl.program_id(0)
    row=pair//HEADS
    head=pair%HEADS
    slot=tl.load(slots+row).to(tl.int32)
    group=tl.load(owner+slot).to(tl.int32)
    columns=tl.arange(0,DIM)
    q=tl.load(query+pair*DIM+columns)
    prefix_index=(group*HEADS+head)*PREFIX*DIM
    suffix_index=(slot*HEADS+head)*HORIZON*DIM
    peak=-float("inf")
    size=0.
    total=tl.full((DIM,),0.,tl.float32)
    scale=DIM**-.5
    for pos in range(tl.cdiv(PREFIX,TILE)):
        peak,size,total=_update(q,pk+prefix_index,pv+prefix_index,pos*TILE,PREFIX,columns,scale,
                                peak,size,total,TILE,DIM)
    for pos in range(tl.cdiv(USED,TILE)):
        peak,size,total=_update(q,sk+suffix_index,sv+suffix_index,pos*TILE,USED,columns,scale,
                                peak,size,total,TILE,DIM)
    tl.store(out+pair*DIM+columns,total/size)


def attend(q, prefix, suffix, owner, active, steps):
    n,heads,dim=q.shape
    assert q.dtype==torch.float32 and dim==64
    out=torch.empty_like(q)
    _attention[(n*heads,)](q,*prefix,*suffix,owner,active,out,prefix[0].shape[2],
                             suffix[0].shape[2],steps,heads,dim,16,num_warps=4)
    return out
