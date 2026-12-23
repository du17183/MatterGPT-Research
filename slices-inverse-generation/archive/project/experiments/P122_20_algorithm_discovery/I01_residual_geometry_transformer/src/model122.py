"""Matched periodic-geometry point prediction and residual heads."""
import math

import numpy as np
from pymatgen.core import Element
import torch
from torch import nn

EDGE_DIM = 7
MAX_NODES = 20
H_SHEAR = ((1,0),(2,0),(2,1))
ARMS = ("T_direct", "T_residual", "T_residual_no_edge", "GNN_direct", "GNN_residual")


def cell_pack(h):
    diag = np.diag(h)
    if np.min(diag) <= 0:
        raise ValueError("cell chart requires a positive diagonal")
    return np.r_[np.log(diag), [h[i,j]/diag[i] for i,j in H_SHEAR]]


def cell_unpack(p):
    d = p[..., :3].exp()
    z = torch.zeros_like(d[...,0])
    return torch.stack((d[...,0], z, z,
        d[...,1]*p[...,3], d[...,1], z, d[...,2]*p[...,4], d[...,2]*p[...,5], d[...,2]), dim=-1).reshape(*p.shape[:-1],3,3)


def torus(x):
    return (x+.5).remainder(1.)-.5


def pack(r):
    symbols=r["symbols"]
    n=len(symbols)
    if not 0<n<=MAX_NODES:
        raise ValueError("invalid node count")
    f=np.asarray(r["F0"],dtype=np.float64)
    h=np.asarray(r["H0"],dtype=np.float64)
    y=np.asarray(r["Y"],dtype=np.float64)
    hy=np.asarray(r["HY"],dtype=np.float64)
    # Center cell coordinates at the input centroid. This does not use labels.
    origin=f.mean(axis=0,keepdims=True)
    fn=f-origin
    fraw=np.zeros((MAX_NODES,3),np.float32)
    fraw[:n]=fn
    target=np.zeros((MAX_NODES,3),np.float32)
    target[:n]=y-origin
    key=np.zeros(MAX_NODES,np.int64)
    key[:n]=[Element(x).Z for x in symbols]
    count=np.zeros((MAX_NODES,MAX_NODES))
    stat=np.zeros((MAX_NODES,MAX_NODES,EDGE_DIM))
    for i,j,t in r["edges"]:
        for a,b,t_ in ((i,j,np.asarray(t)),(j,i,-np.asarray(t))):
            displacement=fn[b]-fn[a]+t_
            norm=np.linalg.norm(displacement@h)
            count[a,b]+=1
            stat[a,b,:]+=np.r_[0.,displacement,dot_features(norm,np.linalg.norm(t_))]
    stat/=np.maximum(count[...,None],1.)
    stat[:,:,0]=np.log1p(count)
    return dict(z=key,mask=key!=0,f=fraw,pair=stat.astype(np.float32),cell=cell_pack(h).astype(np.float32),
                y=target,hy=cell_pack(hy).astype(np.float32),origin=origin.astype(np.float32))


def dot_features(length, voltage_norm):
    return [length/4., (length/4.)**2, voltage_norm/2.]


def dataset(rows):
    stack=[pack(r) for r in rows]
    return {k:torch.from_numpy(np.stack([r[k] for r in stack])) for k in stack[0]}


class Block(nn.Module):
    def __init__(self, width, graph_conv):
        super().__init__()
        self.graph_conv=graph_conv
        self.mix=nn.Linear(width,3*width)
        self.edge=nn.Linear(EDGE_DIM,4,bias=False)
        self.out=nn.Linear(width,width)
        self.norm=nn.LayerNorm(width)
        self.end=nn.LayerNorm(width)
        self.mlp=nn.Sequential(nn.Linear(width,2*width),nn.GELU(),nn.Linear(2*width,width))

    def forward(self, x, edges, mask):
        b,n,w=x.shape
        a,k,v=self.mix(self.norm(x)).reshape(b,n,3,4,w//4).unbind(dim=2)
        e=self.edge(edges).permute(0,3,1,2)
        if self.graph_conv:
            # Local gated graph aggregation, matched hidden transformations with attention.
            valid=mask[:,None,None,:] & ((edges[...,0]>0) | torch.eye(n,device=x.device,dtype=torch.bool))[...,None,:,:]
            p=torch.sigmoid(e)*valid
            p=p/p.sum(-1,keepdim=True).clamp_min(1e-8)
            v=v*torch.sigmoid(k)+a
        else:
            score=torch.einsum("bihd,bjhd->bhij",a,k)/math.sqrt(w//4)
            p=(score+e).masked_fill(~mask[:,None,None,:],float("-inf")).softmax(-1)
        y=torch.einsum("bhij,bjhd->bihd",p,v).reshape(b,n,w)
        y=x+self.out(y)
        return (y+self.mlp(self.end(y)))*mask[...,None]


class Network(nn.Module):
    def __init__(self, arm, cell_center, width=40):
        super().__init__()
        if arm not in ARMS:
            raise ValueError(arm)
        self.residual="residual" in arm
        self.edge_features=arm!="T_residual_no_edge"
        self.embed=nn.Embedding(119,width,padding_idx=0)
        self.coordinates=nn.Linear(6,width)
        self.cell_input=nn.Linear(6,width)
        self.block=nn.ModuleList([Block(width,arm.startswith("GNN")) for _ in range(2)])
        self.pos_out=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,3))
        self.lattice_out=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,6))
        self.register_buffer("cell_center",cell_center.detach().clone())

    def forward(self, b):
        f=b["f"]
        valid=b["mask"]
        ph=2*math.pi*f
        x=(self.embed(b["z"])+self.coordinates(torch.cat((ph.cos(),ph.sin()),dim=-1))
           +self.cell_input(b["cell"]-self.cell_center)[:,None,:])*valid[...,None]
        edges=b["pair"] if self.edge_features else torch.zeros_like(b["pair"])
        for block in self.block:
            x=block(x,edges,valid)
        avg=x.sum(dim=1)/valid.sum(dim=1,keepdim=True)
        shift=.5*self.pos_out(x).tanh()
        # Bound the head's output in a log-Cholesky chart. Base H is accounted at inference.
        cp=1.6*self.lattice_out(avg).tanh()
        if self.residual:
            return f+shift,b["cell"]+cp
        return shift,self.cell_center+cp


def loss(f,c,b):
    d=torus(f-b["y"]).square().mean(-1)*b["mask"]
    pos=(d.sum(-1)/b["mask"].sum(-1)).mean()
    lat=(c-b["hy"]).square().mean()
    return pos+.10*lat
