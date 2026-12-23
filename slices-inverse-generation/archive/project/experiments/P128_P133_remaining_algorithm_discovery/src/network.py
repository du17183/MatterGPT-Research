"""Shared dense periodic geometry encoder and matched architecture variants."""
from dataclasses import dataclass
import math
from typing import NamedTuple

import numpy as np
import torch
from torch import nn

from model125 import SHEAR, atomic_number, wrap


class Output(NamedTuple):
    f: torch.Tensor
    c: torch.Tensor
    nodes: torch.Tensor
    series: tuple


@dataclass(frozen=True)
class Spec:
    route: str = "dense"
    depth: int = 2
    repeat: int = 1
    separate: bool = False
    width: int = 40
    loss_mode: str = "base"
    pretext: str = ""
    fraction: float = 1.
    update_limit: int = 5000
    pre_steps: int = 0


def reconstruct(c):
    d = c[..., :3].exp()
    z = torch.zeros_like(d[..., 0])
    return torch.stack((d[...,0],z,z,d[...,1]*c[...,3],d[...,1],z,d[...,2]*c[...,4],
                        d[...,2]*c[...,5],d[...,2]), dim=-1).reshape(-1,3,3)


def cell_chart(h):
    l = torch.linalg.cholesky(h@h.transpose(-1,-2))
    diag = l.diagonal(dim1=-1,dim2=-2)
    return torch.cat((diag.log(), torch.stack([l[:,i,j]/diag[:,i] for i,j in SHEAR],dim=-1)),dim=-1)


def orient(c,h,reference):
    return reconstruct(c)@torch.linalg.solve(reconstruct(reference),h)


def center(f,m):
    return f-(f*m[...,None]).sum(1,keepdim=True)/m.sum(1)[:,None,None]


def float_pack(rows, nmax=20, emax=384):
    group= len(rows)
    shapes={"z":(group,nmax),"f":(group,nmax,3),"h":(group,3,3),"y":(group,nmax,3),
            "hy":(group,3,3),"ref":(group,nmax,3),"mask":(group,nmax),"a":(group,nmax,nmax),
            "t":(group,nmax,nmax,3),"tt":(group,nmax,nmax,3,3),"idx":(group,emax,2),
            "volts":(group,emax,3),"bonds":(group,emax)}
    keys={"z","idx"}
    b={k:np.zeros(s,np.int64 if k in keys else np.bool_ if k in ("mask","bonds") else np.float32) for k,s in shapes.items()}
    for k,r in enumerate(rows):
        n=len(r["symbols"])
        assert n<=nmax and len(r["edges"])<=emax
        b["z"][k,:n]=[atomic_number(s) for s in r["symbols"]]
        b["mask"][k,:n]=True
        b["f"][k,:n]=r["F0"]
        b["h"][k]=r["H0"]
        b["y"][k,:n]=r["Y"]
        b["ref"][k,:n]=r.get("Fref",r["Y"])
        b["hy"][k]=r["HY"]
        for e,(i,j,t) in enumerate(r["edges"]):
            b["idx"][k,e]=(i,j)
            b["volts"][k,e]=t
            b["bonds"][k,e]=True
            for u,v,s in ((i,j,np.array(t)),(j,i,-np.array(t))):
                b["a"][k,u,v]+=1
                b["t"][k,u,v]+=s
                b["tt"][k,u,v]+=np.outer(s,s)
    norm=np.maximum(b["a"],1.)
    b["t"]/=norm[...,None]
    b["tt"]/=norm[...,None,None]
    return {k:torch.from_numpy(x) for k,x in b.items()}


PAIR_KEYS=("a","t","tt")
NODE_KEYS=("z","f","y","ref","mask","y_alt","physical")
EDGE_KEYS=("idx","volts","bonds")


def subset(dataset, ids):
    m=dataset["mask"][ids]
    n=int(m.sum(-1).max())
    ec=int(dataset["bonds"][ids].sum(-1).max())
    out={}
    for k,x in dataset.items():
        value=x[ids]
        if k in PAIR_KEYS:
            value=value[:,:n,:n]
        elif k in NODE_KEYS:
            value=value[:,:n]
        elif k == "cycles":
            value=value[:,:,:ec]
        elif k in EDGE_KEYS:
            value=value[:,:ec]
        out[k]=value
    return out


class Attention(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.width=width
        self.norm=nn.LayerNorm(width)
        self.qkv=nn.Linear(width,3*width)
        self.edge=nn.Linear(9,4,bias=False)
        self.out=nn.Linear(width,width)
        self.ffnorm=nn.LayerNorm(width)
        self.ff=nn.Sequential(nn.Linear(width,2*width),nn.GELU(),nn.Linear(2*width,width))
        self.fwd_arithmetic=0

    def forward(self, x, edge, allowed, local_uniform=False):
        b,n,w=x.shape
        q,k,v=self.qkv(self.norm(x)).reshape(b,n,3,4,w//4).permute(2,0,3,1,4)
        bias=self.edge(edge).permute(0,3,1,2)
        score=(q@k.transpose(-1,-2))/math.sqrt(w//4)
        if local_uniform:
            score=score*0
        attn=(score+bias).masked_fill(~allowed[:,None],-1e4).softmax(-1)
        y=(attn@v).transpose(1,2).reshape(b,n,w)
        new=x+self.out(y)
        self.fwd_arithmetic+=4*b*n*n*w
        return new+self.ff(self.ffnorm(new)),attn


class Step(nn.Module):
    def __init__(self,s):
        super().__init__()
        self.s=s
        w=s.width
        self.z=nn.Embedding(119,w,padding_idx=0)
        self.position=nn.Linear(9,w)
        self.cell=nn.Linear(6,w)
        self.block=nn.ModuleList(Attention(w) for _ in range(s.depth))
        self.pos_head=nn.Sequential(nn.LayerNorm(w),nn.Linear(w,3))
        self.cell_head=nn.Sequential(nn.LayerNorm(w),nn.Linear(w,6))
        self.scalar_gate=nn.Linear(w,1)
        self.input_gate=nn.Linear(w,w)
        if s.route.startswith("force_"):
            self.force_features=nn.Linear(10,w,bias=False)
        for head in (self.pos_head,self.cell_head):
            nn.init.zeros_(head[-1].weight)
            nn.init.zeros_(head[-1].bias)

    def design_edges(self,b,f,h):
        d=f[:,None]-f[:,:,None]
        adj=b["a"]>0
        u=(d+b["t"])*adj[...,None]
        v=u@h[:,None]
        metric=h@h.transpose(-1,-2)
        var=b["tt"]-b["t"][...,None]*b["t"][...,None,:]
        spread=(var*metric[:,None,None]).sum((-1,-2)).clamp_min(0)
        r2=v.square().sum(-1)+spread
        geom=adj
        if "visible" in b:
            visible=b["visible"]
            geom=geom&visible[:,:,None]&visible[:,None,:]
        vec=v*geom[...,None]
        length=(r2.clamp_min(1e-12)).sqrt()*geom
        normal=vec/vec.norm(dim=-1,keepdim=True).clamp_min(1e-8)
        pair_angles=(normal@normal.transpose(-1,-2)).square().sum(-1)/geom.sum(-1,keepdim=True).clamp_min(1)
        edge=torch.cat((b["a"].log1p()[...,None],(u*geom[...,None]),(length/4)[...,None],
                        (r2*geom/16)[...,None], vec/4),dim=-1)
        return edge,vec,adj,pair_angles

    def forward(self,b,f,c,h):
        s=self.s
        mask=b["mask"]
        bsz,n=mask.shape
        edge,vec,adj,angles=self.design_edges(b,f,h)
        fc=center(wrap(f) if s.route.startswith("equiv") or s.route=="scalar" else f,mask)
        phase=2*math.pi*fc
        deg=adj.sum(-1).float()/max(n,1)
        angle=angles.mean(-1)
        visible=b.get("visible",mask).float()
        structural=torch.stack((deg,angle,visible),-1)
        directional=torch.cat((phase.sin(),phase.cos()),-1)
        if s.route.startswith("equiv") or s.route=="scalar":
            directional=torch.zeros_like(directional)
            edge=torch.cat((edge[...,:1],torch.zeros_like(edge[...,1:4]),edge[...,4:6],
                            torch.zeros_like(edge[...,6:])),dim=-1)
        x=self.z(b["z"])+self.position(torch.cat((directional,structural),-1))
        if s.route.startswith("force_"):
            info=b["physical"]
            if s.route=="force_geom":
                info=torch.zeros_like(info)
            elif s.route=="force_only":
                info=torch.cat((info[...,:4],torch.zeros_like(info[...,4:])),dim=-1)
            x=x+self.force_features(info)
        cell_token=self.cell(c)
        x=x+cell_token[:,None]*self.input_gate(x).sigmoid()
        x=torch.cat((x,cell_token[:,None]),dim=1)
        exists=torch.cat((mask,torch.ones((bsz,1),dtype=torch.bool,device=f.device)),dim=1)
        dense=exists[:,None,:].expand(-1,n+1,-1)
        edge=nn.functional.pad(edge,(0,0,0,1,0,1))
        diagonal=torch.eye(n+1,dtype=torch.bool,device=f.device)[None]
        local=nn.functional.pad(adj,(0,1,0,1))|diagonal
        star=diagonal.expand(bsz,-1,-1).clone()
        star[:,-1,:]=True
        star[:,:,-1]=True
        for i, layer in enumerate(self.block):
            possible=dense
            if s.route in ("local","gnn","equiv_gnn"):
                possible=local&dense
                possible=possible.clone()
                possible[:,-1,:]=exists
            elif s.route=="global":
                possible=star&dense
            elif s.route=="hier":
                possible=(local|star)&dense if i>0 else (local|star&(~diagonal)).clone()&dense
                if i==0:
                    possible[:,:n,-1]=False
            x,attn=layer(x,edge,possible,local_uniform=s.route in ("gnn","equiv_gnn"))
        nodes=x[:,:n]
        displacement=.30*self.pos_head(nodes).tanh()
        if s.route.startswith("equiv"):
            coeff=attn[:,:,:n,:n].mean(1)
            signal=self.scalar_gate(nodes).tanh().transpose(-1,-2)
            cart=(vec*coeff[...,None]*signal[...,None]).sum(2)
            cart=cart/(1+cart.norm(dim=-1,keepdim=True))
            # Scalar coordinate coefficients rotate with the lattice. Add a Cartesian vector stream.
            displacement=displacement + .2*(cart@torch.linalg.inv(h))
        df=center(displacement,mask)*mask[...,None]
        cc=c+.7*self.cell_head(x[:,-1]).tanh()
        return f+df,cc,nodes


class GeometryNet(nn.Module):
    def __init__(self,spec):
        super().__init__()
        self.spec=spec
        self.blocks=nn.ModuleList(Step(spec) for _ in range(spec.repeat if spec.separate else 1))
        self.pre_node=nn.Linear(spec.width,6)
        self.pre_cell=nn.Linear(spec.width,6)
        self.risk=nn.Linear(spec.width,4)
        self.edge_aux=nn.Linear(2*spec.width+3,3)
        self.quant_node=nn.Linear(spec.width,128)
        self.quant_cell=nn.Linear(spec.width,128)
        self.local_gate=nn.Linear(spec.width,1)

    def forward(self,b):
        h0=b["h"]
        c0=cell_chart(h0)
        c=b.get("c_input",c0)
        h=b.get("geometry_h",h0)
        f=b["f"]
        path=[]
        for t in range(self.spec.repeat):
            f,c,nodes=self.blocks[t if self.spec.separate else 0](b,f,c,h)
            if t+1<self.spec.repeat:
                h=orient(c,h0,c0)
            path.append((f,c))
        return Output(f,c,nodes,tuple(path))
