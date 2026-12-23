"""One FP32 single-query attention kernel for the frozen MatterGPT cache layout."""
import ast
import inspect
from textwrap import dedent

import torch
import triton
import triton.language as tl


@triton.jit
def short_attention(query, key, value, output, position,
                    heads:tl.constexpr, npos:tl.constexpr, tile:tl.constexpr, dim:tl.constexpr,
                    q0:tl.constexpr, q1:tl.constexpr,
                    k0:tl.constexpr, k1:tl.constexpr, k2:tl.constexpr,
                    v0:tl.constexpr, v1:tl.constexpr, v2:tl.constexpr):
    row=tl.program_id(0)
    b,h=row//heads,row%heads
    time=tl.arange(0,tile)
    channels=tl.arange(0,dim)
    allowed=(time<npos)&(time<=tl.load(position))
    q=tl.load(query+b*q0+h*q1+channels)
    k=tl.load(key+b*k0+h*k1+time[:,None]*k2+channels[None,:],allowed[:,None],other=0.)
    raw=tl.sum(k*q[None,:],1)*(1.0/(dim**0.5))
    scores=tl.where(allowed,raw,-float("inf"))
    probability=tl.exp(scores-tl.max(scores,0))
    probability=probability/tl.sum(probability,0)
    v=tl.load(value+b*v0+h*v1+time[:,None]*v2+channels[None,:],allowed[:,None],other=0.)
    output_row=tl.sum(v*probability[:,None],0)
    tl.store(output+row*dim+channels,output_row)


def attention(q, k, v, position):
    b,h,c,d=k.shape
    output=torch.empty(q.shape,device=q.device,dtype=q.dtype)
    short_attention[(b*h,)](q,k,v,output,position,h,c,triton.next_power_of_2(c),d,
                          *q.stride()[:2],*k.stride()[:3],*v.stride()[:3],num_warps=8)
    return output


def replace_attention(base):
    """Keep the frozen decode computation except for its SDPA call."""
    original=base.transformer
    program=ast.parse(dedent(inspect.getsource(original)))
    call,=[node for node in ast.walk(program)
           if isinstance(node,ast.Call) and ast.unparse(node.func)=="F.scaled_dot_product_attention"]
    call.func=ast.Name(id="_short_attention",ctx=ast.Load())
    call.keywords=[]
    call.args.append(ast.parse("index + 1",mode="eval").body)
    state=dict(original.__globals__,_short_attention=attention)
    exec(compile(ast.fix_missing_locations(program),original.__code__.co_filename,"exec"),state)
    return type("ShortAttentionLoop",(base,),{"transformer":state["transformer"]})
