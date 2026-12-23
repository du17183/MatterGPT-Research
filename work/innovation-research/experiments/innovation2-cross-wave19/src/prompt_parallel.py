"""Fill both frozen MatterGPT KV streams with one causal prompt layer traversal."""
import torch
from torch.nn import functional as F


def prefill_parallel(packed,tokens,prop,sym,chunk=None):
    model=packed.model
    batch,words=tokens.shape
    dim=model.tok_emb.embedding_dim
    depth=words+1
    zero=torch.zeros((batch,1),device=tokens.device,dtype=torch.long)
    content=(model.tok_emb(tokens)+model.pos_emb[0,:words]+model.type_emb(torch.ones_like(tokens)))
    prop_cond=model.prop_nn(prop.unsqueeze(1))+model.type_emb(zero)
    sym_cond=model.sym_nn(sym).unsqueeze(1)+model.type_emb(zero+2)
    condition=torch.stack((prop_cond,sym_cond))
    hidden=torch.cat((condition,content[None].expand(2,-1,-1,-1)),dim=2).reshape(2,batch*depth,dim)
    for weights,cache in zip(packed.layers,packed.cache,strict=True):
        heads=weights['modules'][0].attn.n_head
        qkv=packed.project(packed.normalize(hidden,weights['ln1']),weights['qkv'])
        q,k,v=(t.reshape(2,batch,depth,heads,dim//heads).transpose(2,3) for t in qkv.split(dim,dim=-1))
        cache[0,:,:,:,:depth,:].copy_(k)
        cache[1,:,:,:,:depth,:].copy_(v)
        q=q.reshape(2*batch,heads,depth,dim//heads)
        k=k.reshape_as(q)
        v=v.reshape_as(q)
        if not chunk or chunk>=depth:
            attention=F.scaled_dot_product_attention(q,k,v,is_causal=True,dropout_p=0.)
        else:
            positions=torch.arange(depth,device=q.device)
            sections=[]
            for i in range(0,depth,chunk):
                hi=min(i+chunk,depth)
                mask=positions[:hi][None,:]<=positions[i:hi,None]
                sections.append(F.scaled_dot_product_attention(q[...,i:hi,:],k[...,:hi,:],v[...,:hi,:],
                                                               attn_mask=mask,dropout_p=0.))
            attention=torch.cat(sections,dim=-2)
        context=attention.transpose(1,2).reshape(2,batch*depth,dim)
        z=hidden+packed.project(context,weights['proj'])
        hidden=z+packed.project(F.gelu(packed.project(packed.normalize(z,weights['ln2']),weights['up'])),weights['down'])
    h=hidden.reshape(2,batch,depth,dim)
    return model.head(model.ln_f(model.linear(torch.cat((h[0],h[1]),dim=-1))))
