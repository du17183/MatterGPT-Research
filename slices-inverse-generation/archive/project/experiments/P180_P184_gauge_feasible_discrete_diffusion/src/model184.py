"""Whole-periodic-event absorbing graph diffusion with matched Transformer arms."""
from dataclasses import dataclass
import math
import torch
from torch import nn
import torch.nn.functional as F


@dataclass(frozen=True)
class Spec:
    nodes: int
    slots: int
    elements: int
    bound: int
    width: int = 96
    layers: int = 3
    heads: int = 4


class EventDenoiser(nn.Module):
    def __init__(self, spec):
        super().__init__()
        self.spec = spec
        w = spec.width
        self.element = nn.Embedding(spec.elements + 1, w, padding_idx=0)
        self.node_pos = nn.Embedding(spec.nodes, w)
        self.slot_pos = nn.Embedding(spec.slots, w)
        self.status = nn.Embedding(3, w)
        self.time = nn.Sequential(nn.Linear(4, w), nn.SiLU(), nn.Linear(w, w))
        self.src = nn.Embedding(spec.nodes, w)
        self.dst = nn.Embedding(spec.nodes, w)
        self.gains = nn.ModuleList(nn.Embedding(2 * spec.bound + 1, w) for _ in range(3))
        self.blocks = nn.ModuleList(
            nn.TransformerEncoderLayer(w, spec.heads, w * 3, dropout=0.0,
                                       batch_first=True, norm_first=True, activation="gelu")
            for _ in range(spec.layers))
        self.norm = nn.LayerNorm(w)
        self.present = nn.Linear(w, 2)
        self.u_head = nn.Linear(w, spec.nodes)
        self.v_head = nn.Linear(w, spec.nodes)
        self.gain_heads = nn.ModuleList(nn.Linear(w, 2 * spec.bound + 1) for _ in range(3))

    def forward(self, atoms, noisy, fraction):
        s = self.spec
        observed = (noisy[...,0] >= 0).unsqueeze(-1)
        status = (noisy[...,0] >= -1).long() + observed.squeeze(-1).long()
        slot = self.slot_pos.weight + self.status(status)
        edge_features = self.src(noisy[...,0].clamp_min(0)) + self.dst(noisy[...,1].clamp_min(0))
        for axis, embedding in enumerate(self.gains):
            edge_features = edge_features + embedding((noisy[...,axis+2]+s.bound).clamp(0,2*s.bound))
        slot = slot + observed * edge_features
        phase = torch.stack([fraction, fraction.square(), torch.sin(fraction*math.pi),
                             torch.cos(fraction*math.pi)], dim=-1)
        slot = slot + self.time(phase).unsqueeze(1)
        node = self.element(atoms) + self.node_pos.weight
        states = torch.cat([node,slot],dim=1)
        pad = F.pad(atoms == 0, (0,s.slots))
        for block in self.blocks:
            states = block(states, src_key_padding_mask=pad)
        return self.norm(states[:,s.nodes:])

    def initial_heads(self, h, atoms):
        invalid = (atoms == 0).unsqueeze(1)
        return self.present(h), self.u_head(h).masked_fill(invalid,-1e4)

    def target_head(self, h, atoms, u):
        state = h + self.src(u)
        order = torch.arange(self.spec.nodes,device=h.device)
        invalid = (atoms == 0).unsqueeze(1) | (order < u.unsqueeze(-1))
        return self.v_head(state).masked_fill(invalid,-1e4)

    def gain_head(self, h, u, v, axis, prior, limit):
        state = h + self.src(u) + self.dst(v)
        for j, token in enumerate(prior):
            state = state + self.gains[j](token)
        logits = self.gain_heads[axis](state)
        bound = self.spec.bound
        signed = torch.arange(-bound,bound+1,device=h.device)
        # Forest-normalized periodic self-edges never change their own gain.
        domain = torch.where(u == v, 1, limit).unsqueeze(-1)
        return logits.masked_fill(signed.abs() > domain,-1e4)

    def endpoints(self, h, atoms, labels, limit):
        u, v = labels[...,0].clamp_min(0), labels[...,1].clamp_min(0)
        p, up = self.initial_heads(h,atoms)
        vp = self.target_head(h,atoms,u)
        limit = limit.unsqueeze(-1)
        gains = [self.gain_head(h,u,v,j,[labels[...,i+2].clamp(-self.spec.bound,self.spec.bound)+self.spec.bound for i in range(j)],limit) for j in range(3)]
        return (p,up,vp,*gains)


def objective(model, atoms, x, r, noise, is_wide):
    mask = noise < r[:,None]
    xt = torch.where(mask[...,None], -2, x)
    h = model(atoms,xt,r)
    limit = (atoms!=0).sum(1) if is_wide else torch.ones_like(atoms[:,0])
    logits = model.endpoints(h,atoms,x,limit)
    edge = x[...,0] >= 0
    masked_edge = mask & edge
    status = edge.long()
    present_loss = F.cross_entropy(logits[0].transpose(1,2),status,reduction="none")
    total = (present_loss * mask).sum() / mask.sum().clamp_min(1)
    labels = [x[...,0].clamp_min(0),x[...,1].clamp_min(0),
              *[x[...,j].clamp(-model.spec.bound, model.spec.bound)+model.spec.bound for j in (2,3,4)]]
    matches = logits[0].argmax(-1)==1
    for lp,label in zip(logits[1:],labels,strict=True):
        ce = F.cross_entropy(lp.transpose(1,2),label,reduction="none")
        total = total + (ce * masked_edge).sum() / masked_edge.sum().clamp_min(1)
        matches = matches & (lp.argmax(-1)==label)
    return total, (matches & masked_edge).sum(), masked_edge.sum(), ((logits[0].argmax(-1)==status) & mask).sum(), mask.sum()
