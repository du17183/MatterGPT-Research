"""Explicit supervision used in the I07–I16 screens."""
import math

import torch
from torch import nn

from network import center, cell_chart, orient, reconstruct, wrap


def average(x,m):
    shape=m.shape
    return ((x*m).reshape(len(x),-1).sum(-1)/m.reshape(len(x),-1).sum(-1).clamp_min(1)).mean()


def position_error(f,y,mask,align=False):
    d=f-y
    if align:
        p=2*math.pi*d
        trig=torch.atan2((p.sin()*mask[...,None]).sum(1),(p.cos()*mask[...,None]).sum(1))/(2*math.pi)
        d=d-trig[:,None]
    return wrap(d)


def coordinate_loss(out,b,align=False):
    return average(position_error(out.f,b["y"],b["mask"],align).square().mean(-1),b["mask"])


def state_loss(f,c,b,align=False):
    pos=average(position_error(f,b["y"],b["mask"],align).square().mean(-1),b["mask"])
    lat=(c-cell_chart(b["hy"])).square().mean()
    return pos+.1*lat


def native_edges(out,b):
    n=len(out.f)
    ii,jj=b["idx"].unbind(-1)
    bs=torch.arange(n)[:,None]
    # Align prediction in the source label gauge for supervised edge metrics only.
    d=b["ref"]-out.f
    p=2*math.pi*d
    a=torch.atan2((p.sin()*b["mask"][...,None]).sum(1),(p.cos()*b["mask"][...,None]).sum(1))/(2*math.pi)
    f=out.f+(d-a[:,None]).round().detach()
    h=orient(out.c,b["h"],cell_chart(b["h"]))
    d=(f[bs,jj]-f[bs,ii]+b["volts"])@h
    y=(b["ref"][bs,jj]-b["ref"][bs,ii]+b["volts"])@b["hy"]
    return d,y,bs,ii,jj


def relative_geometry_terms(out,b):
    d,y,bs,ii,jj=native_edges(out,b)
    m=b["bonds"]
    l=average((d.norm(dim=-1)-y.norm(dim=-1)).square()/16,m)
    vector=average((d-y).square().mean(-1)/16,m)
    # Consecutive directed bonds are paired only when they have the same incident atom.
    samenode=(ii[:,1:]==ii[:,:-1]) & m[:,1:] & m[:,:-1]
    def coss(v):
        unit=v/v.norm(dim=-1,keepdim=True).clamp_min(1e-8)
        return (unit[:,1:]*unit[:,:-1]).sum(-1)
    angle=average((coss(d)-coss(y)).square(),samenode)
    return l,angle,vector


def nonedge_term(out,b):
    def distances(f,c):
        dif=wrap(f[:,None]-f[:,:,None])
        return (dif@reconstruct(c)[:,None]).norm(dim=-1)
    r=distances(out.f,out.c)
    y=distances(b["y"],cell_chart(b["hy"]))
    identity=torch.eye(r.shape[1],dtype=torch.bool)[None]
    m=(b["a"]==0)&(~identity)&b["mask"][:,None,:]&b["mask"][:,:,None]
    return average((r-y).square()/16 + (.75-r).clamp_min(0).square(),m)


def risk(model,out,b,target=None):
    raw=model.risk(out.nodes)
    scale=nn.functional.softplus(raw[...,0] - 4.) + .005
    latent=nn.functional.softplus(raw[...,1:].mean(-1)-4.)+.005
    if target is None:
        return scale,latent
    m=b["mask"]
    d=position_error(out.f,b["y"],m,True)
    if target=="vonmises":
        kappa=scale.reciprocal().square().clamp_max(400)
        # log(i0(k)) - k cos(phi), implemented without overflow.
        p=2*math.pi*d
        pos=average((torch.special.i0e(kappa).log()+kappa*(1-p.cos().mean(-1))),m)
    else:
        pos=average(d.square().mean(-1)/2/scale.square()+scale.log(),m)
    lat=(out.c-cell_chart(b["hy"])).square().mean(-1)
    g=(latent*m).sum(1)/m.sum(1)
    lc=(lat/2/g.square()+g.log()).mean()
    return pos+.1*lc


def gated(model,out,b,training,random=False):
    scores=model.local_gate(out.nodes).squeeze(-1).masked_fill(~b["mask"], -1e6)
    if random:
        scores=(b["z"].float()*37.0 + torch.arange(scores.shape[-1])*13.0).sin().masked_fill(~b["mask"],-1e6)
    if training:
        gain=scores.sigmoid()*b["mask"]
    else:
        count=(.25*b["mask"].sum(-1)).ceil().long()
        rank=scores.argsort(descending=True).argsort()
        gain=(rank<count[:,None])&b["mask"]
    return b["f"]+gain[...,None]*(out.f-b["f"]), scores


def quantized(model,out,b,codes):
    atom, lat=codes
    node_log=model.quant_node(out.nodes)
    glob=(out.nodes*b["mask"][...,None]).sum(1)/b["mask"].sum(1)[:,None]
    cell_log=model.quant_cell(glob)
    cell0=cell_chart(b["h"])
    pred_f=b["f"]+atom[node_log.argmax(-1)]
    pred_c=cell0+lat[cell_log.argmax(-1)]
    ny=wrap(b["y"]-b["f"])
    ly=cell_chart(b["hy"])-cell0
    node_ids=(ny[...,None,:]-atom).square().sum(-1).argmin(-1)
    cell_ids=(ly[:,None]-lat).square().sum(-1).argmin(-1)
    a=nn.functional.cross_entropy(node_log.flatten(0,1),node_ids.flatten(),reduction="none").reshape_as(b["mask"])
    loss=average(a,b["mask"])+.2*nn.functional.cross_entropy(cell_log,cell_ids)
    return pred_f,pred_c,loss


def objective(model,out,b,codes=None):
    typ=model.spec.loss_mode
    value=state_loss(out.f,out.c,b,typ in ("align","quotient"))
    if typ=="deep":
        return sum(state_loss(f,c,b) for f,c in out.series)/len(out.series)
    if typ=="monotonic":
        d0=position_error(b["f"],b["y"],b["mask"]).square().mean(-1)
        for f,_ in out.series:
            d=position_error(f,b["y"],b["mask"]).square().mean(-1)
            value=value+.25*average((d-d0).clamp_min(0),b["mask"])
            d0=d
        return value
    if typ in ("length","angle","vector","multitask","topo","labels","topoguard","adaptive") or typ.startswith("multitask/"):
        l,a,v=relative_geometry_terms(out,b)
        if typ=="length":
            return value+.08*l
        if typ=="angle":
            return value+.08*a
        if typ=="vector":
            return value+.08*v
        if typ.startswith("multitask"):
            alpha=.04 if "/" not in typ else float(typ.split("/")[1])
            return value+alpha*(l+a+v)
        if typ=="adaptive":
            w=torch.softmax(model.risk(out.nodes).mean((0,1))[:3],dim=0)
            return value+.12*(w*torch.stack((l,a,v))).sum()
        if typ=="topo":
            return value+.06*l+.06*nonedge_term(out,b)
        if typ=="labels":
            return value+.05*(l+v+nonedge_term(out,b))
        return value+.05*(l+v+2*nonedge_term(out,b))
    if typ in ("gauss","vonmises"):
        return value+.001*risk(model,out,b,typ)
    if typ=="gate":
        f,scores=gated(model,out,b,True)
        un=position_error(b["f"],b["y"],b["mask"]).square().mean(-1).detach()
        corr=position_error(out.f,b["y"],b["mask"]).square().mean(-1).detach()
        g=nn.functional.binary_cross_entropy_with_logits(scores,(corr<un).float(),reduction="none")
        frac=average(scores.sigmoid(),b["mask"])
        return state_loss(f,out.c,b)+.002*average(g,b["mask"])+.003*(frac-.25).square()
    if typ=="quant":
        return quantized(model,out,b,codes)[2]
    if typ=="quotient":
        orig=position_error(out.f,b["y"],b["mask"],True).square().mean(-1)
        alt=position_error(out.f,b["y_alt"],b["mask"],True).square().mean(-1)
        mask=b["mask"]
        cost=torch.minimum((orig*mask).sum(1),(alt*mask).sum(1))/mask.sum(1)
        base=average(orig,mask)
        return value-base+cost.mean()
    if typ in ("edgehead","edgecycle"):
        _,y,bs,i,j=native_edges(out,b)
        inp=torch.cat((out.nodes[bs,i],out.nodes[bs,j],b["volts"]/4),-1)
        rev=torch.cat((out.nodes[bs,j],out.nodes[bs,i],-b["volts"]/4),-1)
        e=(model.edge_aux(inp)-model.edge_aux(rev))/2
        value=value+.06*average((e-y/4).square().mean(-1),b["bonds"])
        if typ=="edgecycle":
            c=b["cycles"]
            den=c.abs().sum(-1,keepdim=True).clamp_min(1)
            value=value+.06*((c@(e-y/4)/den).square().sum(-1)).mean()
    return value


def build_pretext(model,b,rng,kind):
    exists=b["mask"]
    n=exists.sum(1)
    order=torch.rand(exists.shape,generator=rng).masked_fill(~exists,2)
    if kind != "random":
        anchor=order.argmin(1)
        positional=(b["a"]>0)[torch.arange(len(order)),anchor]
        order=order+((~positional)&exists)*2
        order[torch.arange(len(order)),anchor]=-2
        order=order.masked_fill(~exists,10)
    count=torch.where(n>1,(.4*n).ceil().long().clamp_max(n-1),n)
    hidden=(order.argsort().argsort()<count[:,None])&exists
    visible=exists&~hidden
    # A relative origin with visible sites only. No use of hidden positions in origin or input edges.
    ref=(b["f"]*visible[...,None]).sum(1)/visible.sum(1).clamp_min(1)[:,None]
    coord=wrap(b["f"]-ref[:,None])
    ff=coord.masked_fill(~visible[...,None],0)
    raw_c=cell_chart(b["h"])
    pre=b | {"f":ff,"visible":visible}
    if kind=="multi":
        lattice_hidden=(torch.rand_like(raw_c)<.5)
        c=raw_c.masked_fill(lattice_hidden,0)
        # No Cartesian edge representation computed using any unmasked original lattice data.
        pre |= {"c_input":c,"geometry_h":reconstruct(c)}
    out=model(pre)
    p=2*math.pi*coord
    tr=torch.cat((p.sin(),p.cos()),-1)
    value=average((model.pre_node(out.nodes)-tr).square().mean(-1),hidden&(n>1)[:,None])
    if kind=="multi":
        m=hidden
        bs=torch.arange(len(m))[:,None]
        i,j=b["idx"].unbind(-1)
        target=(b["f"][bs,j]-b["f"][bs,i]+b["volts"])@b["h"]
        inp=torch.cat((out.nodes[bs,i],out.nodes[bs,j],b["volts"]/4),-1)
        pred=model.edge_aux(inp)
        edge_mask=b["bonds"]&(hidden[bs,i] | hidden[bs,j])
        v=average((pred-target/4).square().mean(-1),edge_mask)
        nodes=(out.nodes*exists[...,None]).sum(1)/n[:,None]
        h=average((model.pre_cell(nodes)-raw_c).square(),lattice_hidden)
        return value+.2*v+.1*h
    return value
