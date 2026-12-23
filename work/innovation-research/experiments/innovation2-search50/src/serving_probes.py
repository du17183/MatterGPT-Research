"""A fixed decode-step CUDA Graph probe and an optional official FlashInfer comparison."""
from itertools import product
import json
import os
from pathlib import Path
from time import perf_counter

import torch
from torch.nn.functional import scaled_dot_product_attention

from graph_and_decode_probes import write


def wall(fn,sync,iterations):
    for _ in range(3):
        fn()
    sync()
    t=perf_counter()
    for _ in range(iterations):
        fn()
    sync()
    return (perf_counter()-t)*1000/iterations


def flashinfer_probe(q,k,v,prefix,suffix,sync):
    import flashinfer
    n,h,d=q.shape
    lengths=[prefix-(3*j)%max(4,prefix//3)+suffix for j in range(n)]
    kvp=[torch.cat((k[j,:length],v[j,:length]),dim=-1) for j,length in enumerate(lengths)]
    flat=torch.cat(kvp)
    pk,pv=(x.contiguous().unsqueeze(1) for x in flat.split(d,dim=-1))
    starts=[0]
    for x in lengths:
        starts.append(starts[-1]+x)
    w=torch.empty(128*1024**2,device=q.device,dtype=torch.uint8)
    wrap=flashinfer.BatchDecodeWithPagedKVCacheWrapper(w,"NHD")
    kwargs=dict(q_data_type=q.dtype,kv_data_type=q.dtype,pos_encoding_mode='NONE')
    ia=torch.tensor(starts,device=q.device,dtype=torch.int32)
    indices=torch.arange(len(flat),device=q.device,dtype=torch.int32)
    last=torch.ones(n,device=q.device,dtype=torch.int32)
    def plan():
        wrap.plan(ia,indices,last,h,h,d,1,**kwargs)
    plan()
    mask=torch.arange(k.shape[1],device=q.device)[None,:]<torch.tensor(lengths,device=q.device)[:,None]
    def eager():
        return scaled_dot_product_attention(q[:,:,None],k.transpose(1,2),v.transpose(1,2),
                        attn_mask=mask[:,None,None,:]).squeeze(2)
    def paged():
        return wrap.run(q,(pk,pv))
    def plan_and_run():
        plan()
        return paged()
    error=float((paged().float()-eager().float()).abs().max())
    return dict(flashinfer_version=flashinfer.__version__,ragged_lengths=" ".join(map(str,lengths)),
                bf16_sdpa_ms=wall(eager,sync,80),bf16_paged_ms=wall(paged,sync,80),
                bf16_plan_and_run_ms=wall(plan_and_run,sync,40),max_output_error=error)


def flash_attention_probe(q,k,v,sync):
    n,h,d=q.shape
    length=k.shape[1]
    spans=[length-(3*j)%max(4,length//3) for j in range(n)]
    starts=[0]
    for count in spans:
        starts.append(starts[-1]+count)
    qa=torch.arange(n+1,device=q.device,dtype=torch.int32)
    ka=torch.tensor(starts,device=q.device,dtype=torch.int32)
    mask=torch.arange(length,device=q.device)[None,:]<torch.tensor(spans,device=q.device)[:,None]
    def pack_inputs():
        return tuple(torch.cat([x[i,:ln] for i,ln in enumerate(spans)]) for x in (k,v))
    prepacked=pack_inputs()
    def ragged(data):
        return torch.ops.aten._flash_attention_forward(q,*data,qa,ka,1,max(spans),0.,False,False)[0]
    def dense():
        return scaled_dot_product_attention(q[:,:,None],k.transpose(1,2),v.transpose(1,2),
                                           attn_mask=mask[:,None,None,:]).squeeze(2)
    return dict(torch_version=torch.__version__,lengths=" ".join(map(str,spans)),
                padded_sdpa_ms=wall(dense,sync,100),
                varlen_prepacked_ms=wall(lambda:ragged(prepacked),sync,100),
                varlen_repack_and_run_ms=wall(lambda:ragged(pack_inputs()),sync,100),
                max_abs_error=float((ragged(prepacked).float()-dense().float()).abs().max()))


def run(args,model,cls,load_queue,grammar,systems,sync):
    if args.device=="cpu":
        raise ValueError("a CUDA device is required")
    rows=[]
    paged_rows=[]
    torch_rows=[]
    os.environ.setdefault("FLASHINFER_WORKSPACE_BASE",str(args.output))
    with torch.inference_mode():
        for pid in args.pool_id:
            target,prompt=load_queue(pid,"late")
            syst=systems.index(target["phase"])
            cond=list(product([float(target["property"])+.1*i for i in range(4)],[(syst+i)%7 for i in range(4)]))
            n=len(cond)
            x=torch.tensor([prompt],device=args.device)
            p=torch.tensor([[v] for v,_ in cond],device=args.device)
            s=torch.eye(7,device=args.device)[[i for _,i in cond]]
            cache=cls(model,n)
            cache.allocate()
            cache.prefix_group(x,p,s,[v for v,_ in cond],[i for _,i in cond],"branch")
            slots=list(range(n))
            positions=[len(prompt)]*n
            sample=next(r for r in json.loads((args.source_pools/f'pool_{pid:03d}.json').read_bytes())['requests'] if r['native_parse'])
            token=grammar.stoi[sample['slices'].split()[len(prompt)-1]]
            tokens=torch.full((n,1),token,device=args.device,dtype=torch.long)
            indices=torch.arange(n,device=args.device)
            position=len(prompt)
            def step():
                word=model.tok_emb(tokens)+model.pos_emb[0,position]+model.type_emb(torch.ones_like(tokens))
                outputs=[]
                for b,layers in enumerate((model.blocks_1,model.blocks_2)):
                    h=word
                    for i,layer in enumerate(layers,start=1):
                        h=cache.block(h,layer,b,i,indices,position+1,position+2,None,True,True)
                    outputs.append(h)
                return model.head(model.ln_f(model.linear(torch.cat(outputs,dim=-1))))
            frozen=cache.decode(slots,positions,tokens)
            eager=step()
            graph=torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph):
                result=step()
            graph.replay()
            sync()
            exact=bool(torch.equal(eager,result) and torch.equal(frozen,result))
            eager_ms=wall(step,sync,100)
            capture_ms=wall(graph.replay,sync,100)
            rows.append(dict(pool=pid,prefix=len(prompt),batch=n,exact=exact,eager_step_ms=eager_ms,captured_step_ms=capture_ms))
            if args.flashinfer_probe:
                k,v=cache.storage[0,1]
                k=k[:,:,:len(prompt)+1].transpose(1,2).to(torch.bfloat16).contiguous()
                v=v[:,:,:len(prompt)+1].transpose(1,2).to(torch.bfloat16).contiguous()
                h=model.blocks_1[0].attn.n_head
                embed=model.tok_emb(tokens)+model.pos_emb[0,len(prompt)]+model.type_emb(torch.ones_like(tokens))
                q=model.blocks_1[0].attn.query(model.blocks_1[0].ln1(embed)).reshape(n,h,-1).to(torch.bfloat16)
                torch_rows.append(dict(pool=pid,**flash_attention_probe(q,k,v,sync)))
                try:
                    item=flashinfer_probe(q,k,v,len(prompt),0,sync)
                except (ImportError,RuntimeError,ValueError,OSError,AttributeError) as exc:
                    item=dict(error=f'{type(exc).__name__}: {exc}')
                paged_rows.append(dict(pool=pid,**item))
    write(args.output/'019_cuda_graph_fixed_step.csv',rows)
    write(args.output/'018_official_paged_attention.csv',paged_rows)
    write(args.output/'018_torch_varlen_attention.csv',torch_rows)
    (Path(args.output)/'scope.txt').write_text("Fixed-position decoder replay with real conditional prefill; full C2 generation timing is excluded.\n")
