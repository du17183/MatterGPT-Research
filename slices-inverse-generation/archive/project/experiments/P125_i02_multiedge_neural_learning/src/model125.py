"""Matched residual network with representation-specific edge packing."""
from collections import Counter
from functools import lru_cache
import math

import numpy as np
from pymatgen.core import Element
import torch
from torch import nn

EDGE_WIDTH = 13
WIDTH = 40
SHEAR = ((1, 0), (2, 0), (2, 1))


def chart(h):
    diag = np.diag(h)
    if not np.isfinite(h).all() or min(diag) <= 0:
        raise ValueError("expected finite positive Cholesky factor")
    return np.r_[np.log(diag), [h[i, j] / diag[i] for i, j in SHEAR]]


def cell(p):
    d = p[..., :3].exp()
    z = torch.zeros_like(d[..., 0])
    return torch.stack((d[..., 0], z, z, d[..., 1]*p[..., 3], d[..., 1], z,
                        d[..., 2]*p[..., 4], d[..., 2]*p[..., 5], d[..., 2]), dim=-1).reshape(-1, 3, 3)


def wrap(x):
    return (x + .5).remainder(1.) - .5


@lru_cache(maxsize=118)
def atomic_number(symbol):
    return Element(symbol).Z


def pack(row, full):
    n = len(row["symbols"])
    f = np.asarray(row["F0"], dtype=np.float64)
    h = np.asarray(row["H0"], dtype=np.float64)
    shift = np.asarray(row["Y"], dtype=np.float64) - f
    a, b, volt = [], [], []
    for i, j, offset in row["edges"]:
        a.extend((i, j))
        b.extend((j, i))
        volt.extend((np.asarray(offset, dtype=np.int64), -np.asarray(offset, dtype=np.int64)))
    t = np.asarray(volt, dtype=np.int64).reshape(-1, 3)
    e = np.asarray((a, b), dtype=np.int64).reshape(2, -1)
    physical = f[e[1]] - f[e[0]] + t
    xyz = physical @ h / 4
    length = np.linalg.norm(xyz, axis=1)
    weight_counts = Counter(zip(*e))
    counts = np.array([weight_counts[i, j] for i, j in zip(*e, strict=True)])
    v = np.column_stack((np.log1p(counts), physical, length, length**2, np.linalg.norm(t, axis=1)/2,
                         t/4, xyz))
    if not full:
        pairs = sorted(weight_counts)
        v = np.stack([v[(e[0] == i) & (e[1] == j)].mean(axis=0) for i, j in pairs]) if pairs else v
        e = np.array(pairs, dtype=np.int64).reshape(-1, 2).T
        w = np.ones(len(pairs))
    else:
        w = 1 / counts
    out = dict(z=np.array([atomic_number(s) for s in row["symbols"]]),
               f=f, centered=f-f.mean(axis=0), c=chart(h), shift=shift, target=chart(np.asarray(row["HY"])),
               e=e, v=v, w=w)
    assert n == len(out["f"]) and v.shape == (e.shape[1], EDGE_WIDTH)
    return out


def batch(items):
    def floats(a):
        return torch.from_numpy(np.asarray(a, dtype=np.float32))
    offsets = np.cumsum([0] + [len(q["z"]) for q in items[:-1]])
    lengths = [len(q["z"]) for q in items]
    return dict(z=torch.from_numpy(np.concatenate([q["z"] for q in items])),
                f=floats(np.concatenate([q["f"] for q in items])),
                centered=floats(np.concatenate([q["centered"] for q in items])),
                c=floats([q["c"] for q in items]), h_target=floats([q["target"] for q in items]),
                shift=floats(np.concatenate([q["shift"] for q in items])),
                e=torch.from_numpy(np.concatenate([q["e"]+off for q, off in zip(items, offsets, strict=True)], axis=1)),
                v=floats(np.concatenate([q["v"] for q in items])),
                w=floats(np.concatenate([q["w"] for q in items])),
                g=torch.repeat_interleave(torch.arange(len(items)), torch.tensor(lengths)),
                lengths=torch.tensor(lengths))


def gather_sum(x, idx, size):
    return x.new_zeros((size, *x.shape[1:])).index_add_(0, idx, x)


class Block(nn.Module):
    def __init__(self, width, attention):
        super().__init__()
        self.attention = attention
        self.edge = nn.Sequential(nn.Linear(EDGE_WIDTH, width), nn.GELU(), nn.Linear(width, 2*width))
        self.node = nn.Linear(width, 3*width)
        self.norm = nn.LayerNorm(width)
        self.out = nn.Linear(width, width)
        self.ff_norm = nn.LayerNorm(width)
        self.ff = nn.Sequential(nn.Linear(width, 2*width), nn.GELU(), nn.Linear(2*width, width))

    def forward(self, x, e, v, weights):
        src, dst = e
        node_a, node_b, node_c = self.node(self.norm(x)).chunk(3, dim=-1)
        edge_shift, edge_gate = self.edge(v).chunk(2, dim=-1)
        if self.attention:
            logits = ((node_a[dst] * (node_b[src] + edge_gate)).sum(-1) / math.sqrt(x.shape[1]))
            maximum = logits.new_full((len(x),), float("-inf")).scatter_reduce_(0, dst, logits.detach(), reduce="amax")
            coefficients = (logits-maximum[dst]).exp()[:, None] * weights[:, None]
            messages = node_c[src] + edge_shift
            norm = gather_sum(coefficients, dst, len(x)).clamp_min(1e-8)
            aggregation = gather_sum(coefficients*messages, dst, len(x))/norm
        else:
            gate = (node_a[dst]+node_b[src]+edge_gate).sigmoid()
            msg = gate * (node_c[src]+edge_shift) * weights[:, None]
            norm = gather_sum(weights, dst, len(x)).clamp_min(1)[:, None]
            aggregation = gather_sum(msg, dst, len(x)) / norm
        update = x + self.out(aggregation)
        return update + self.ff(self.ff_norm(update))


class Net(nn.Module):
    def __init__(self, center, attention=False, width=WIDTH):
        super().__init__()
        self.embed = nn.Embedding(119, width)
        self.coordinate = nn.Linear(6, width)
        self.lattice = nn.Linear(6, width)
        self.blocks = nn.ModuleList(Block(width, attention) for _ in range(2))
        self.coord_head = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 3))
        self.cell_head = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 6))
        self.register_buffer("center", center.detach().clone())
        for head in (self.coord_head, self.cell_head):
            nn.init.zeros_(head[-1].weight)
            nn.init.zeros_(head[-1].bias)

    def forward(self, b):
        ph = 2*math.pi*b["centered"]
        g = b["g"]
        weights = b["lengths"][:, None]
        x = self.embed(b["z"]) + self.coordinate(torch.cat((ph.sin(), ph.cos()), -1))
        x = x + self.lattice(b["c"]-self.center)[g]
        for block in self.blocks:
            x = block(x, b["e"], b["v"], b["w"])
        avg = gather_sum(x, g, len(weights))/weights
        displacement = .35*self.coord_head(x).tanh()
        displacement = displacement - (gather_sum(displacement, g, len(weights))/weights)[g]
        return displacement, b["c"]+.8*self.cell_head(avg).tanh()


def loss(displacement, c, b):
    local = wrap(displacement - b["shift"]).square().mean(-1)
    geometry = (gather_sum(local, b["g"], len(c))/b["lengths"]).mean()
    lattice = (c-b["h_target"]).square().mean()
    return geometry + .1*lattice
