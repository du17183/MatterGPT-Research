"""Systematic couplings for causal, constrained decoder populations."""
from collections import defaultdict

import numpy as np
import torch


MODES = ("batch-systematic", "prefix-systematic", "state-systematic", "state-ordered",
         "state-ordered-lhs", "arithmetic-id", "arithmetic-tour", "rotation-pair", "rotation-ordered")


def minimum_collision_shift(p, q):
    """CDF shift for minimum possible equal-category mass, in a shared category order."""
    p = p/p.sum(-1, keepdims=True)
    q = q/q.sum(-1, keepdims=True)
    right = q.cumsum(-1)-(p.cumsum(-1)-p)
    if isinstance(right, torch.Tensor):
        return right.amax(-1).remainder(1)
    return right.max(-1) % 1


def embedding_order(weight):
    x = torch.nn.functional.normalize(weight.float(), dim=-1).cpu().numpy()
    dist = np.maximum(0, 1-x@x.T)
    tour = [0]
    unused = set(range(1, len(x)))
    while unused:
        j = min(unused, key=lambda index: (dist[tour[-1], index], index))
        unused.remove(j)
        tour.append(j)
    improved = True
    while improved:
        improved = False
        for i in range(len(tour)-2):
            a, b = tour[i:i+2]
            for j in range(i+2, len(tour)):
                c, d = tour[j], tour[(j+1)%len(tour)]
                if dist[a,c]+dist[b,d]+1e-6 < dist[a,b]+dist[c,d]:
                    tour[i+1:j+1] = tour[i+1:j+1][::-1]
                    b = tour[i+1]
                    improved = True
    return tour


def stratum_uniforms(lanes, step, initial_u, seed, groups, latin=False):
    rng = np.random.default_rng(np.random.SeedSequence([seed, step, 690734]))
    u = initial_u.copy()
    proposed = 0
    for positions in groups.values():
        if len(positions) <= 1:
            continue
        idx = np.asarray(positions, dtype=np.int64)
        ranks = rng.permutation(len(idx))
        if latin:
            u[idx] = (ranks+u[idx])/len(idx)
        else:
            u[idx] = (ranks+u[idx[0]])/len(idx)
        proposed += len(positions)
    assert len(u) == len(lanes)
    return u, proposed


class Coupling:
    def __init__(self, mode, seed, tapes, grammar, fixed_tour=None):
        self.mode = mode
        self.seed = seed
        self.tapes = tapes
        self.g = grammar
        self.fixed_tour = fixed_tour
        self.arithmetic = mode.startswith("arithmetic")
        self.code = None
        self.coupled = 0
        self.calls = 0

    def grouping(self, active, states, graphs, histories):
        groups = defaultdict(list)
        for j, i in enumerate(active):
            s, g = states[i], graphs[i]
            if self.mode == "batch-systematic":
                key = 0
            elif self.mode == "prefix-systematic":
                key = tuple(histories[i])
            else:
                missing = s.n-s.coverage_bits.bit_count()
                key = (s.phase, g.rank, min(s.n-g.joins, 4), min(missing, 3))
            groups[key].append(j)
        return groups

    def order(self, active, states, graphs, legal):
        rows = []
        for i, ll in zip(active, legal, strict=True):
            f = graphs[i].features(states[i], [self.g.itos[n] for n in ll]) if ll else []
            # Group moves by their current causal effects and then by canonical token ID.
            s = sorted(zip(f, ll, strict=True), key=lambda z: (z[0][7:], z[0][5:7], z[1]))
            present = set(ll)
            ids = [token for _, token in s]
            rows.append(ids + [j for j in range(len(self.g.stoi)) if j not in present])
        return torch.as_tensor(rows, device="cuda")

    def rotation(self, probabilities, active, states, graphs, histories, legal, position, draw):
        groups = self.grouping(active, states, graphs, histories)
        rng = np.random.default_rng(np.random.SeedSequence([self.seed,position,690541]))
        a, b = [], []
        for rows in groups.values():
            indices = rng.permutation(rows)
            a.extend(indices[::2][:len(indices)//2])
            b.extend(indices[1::2])
        self.coupled += 2*len(a)
        uniform = torch.tensor(self.tapes[active,position], dtype=torch.float64, device="cuda")
        if not a:
            return draw(probabilities, uniform)
        q = probabilities.double()
        if self.mode == "rotation-ordered":
            gv = self.g.itos
            signatures = []
            for i, ll in zip(active, legal, strict=True):
                f = graphs[i].features(states[i], [gv[t] for t in ll]) if ll else []
                signatures.append({t:(gv[t] == "<", *x[7:], *x[5:7]) for t,x in zip(ll,f,strict=True)})
            # A common category alphabet permits position-dependent token classes.
            all_keys = sorted(set().union(*(set(d.values()) for d in signatures)))
            ids = {k:i for i,k in enumerate(all_keys)}
            bucket = [[ids[d[t]] if t in d else len(ids) for t in range(q.shape[-1])] for d in signatures]
            bucket = torch.as_tensor(bucket, device="cuda")
            masses = q.new_zeros((len(active),len(ids)+1)).scatter_add_(1,bucket,q)
            order = bucket.argsort(dim=-1,stable=True)
        else:
            masses, order = q, None
        a, b = torch.as_tensor([a,b], device="cuda")
        shift = minimum_collision_shift(masses[a],masses[b])
        uniform[b] = (uniform[a]+shift).remainder(1)
        if order is None:
            return draw(probabilities, uniform)
        chosen = draw(probabilities.gather(1, order), uniform)
        return order.gather(1,chosen[:,None])[:,0]

    def sample(self, probabilities, active, states, graphs, histories, legal, position, original_draw):
        self.calls += len(active)
        if self.mode.startswith("rotation-"):
            return self.rotation(probabilities, active, states, graphs, histories, legal, position, original_draw)
        if self.arithmetic:
            if self.code is None:
                ranks = np.random.default_rng(self.seed+295163).permutation(len(self.tapes))
                self.code = torch.tensor((ranks+self.tapes[0,position])/len(ranks),
                                         device="cuda", dtype=torch.float64)
            if self.fixed_tour is not None:
                ids = self.fixed_tour
                q = probabilities.index_select(1, ids)
            else:
                ids, q = None, probabilities
            cumulative = q.double().cumsum(-1)
            u = self.code[active]
            scaled = u[:, None]*cumulative[:,-1:]
            pick = (cumulative <= scaled).sum(-1).clamp_max(q.shape[-1]-1)
            lo = torch.where(pick == 0, 0., cumulative.gather(1, (pick-1).clamp_min(0)[:,None])[:,0])
            width = q.gather(1, pick[:,None])[:,0].double()
            self.code[active] = ((scaled[:,0]-lo)/width.clamp_min(1e-300)).clamp(0., 1-2**-53)
            self.coupled += len(active)
            return pick if ids is None else ids[pick]
        groups = self.grouping(active, states, graphs, histories)
        initial = self.tapes[active, position]
        u, coupled = stratum_uniforms(active, position, initial, self.seed, groups, self.mode.endswith("lhs"))
        self.coupled += coupled
        uniforms = torch.tensor(u, device="cuda", dtype=torch.float64)
        if self.mode.startswith("state-ordered"):
            ids = self.order(active, states, graphs, legal)
            local = original_draw(probabilities.gather(1, ids), uniforms)
            return ids.gather(1, local[:,None])[:,0]
        return original_draw(probabilities, uniforms)


def builder(mode, seed, tapes, grammar, model):
    tour = None
    if mode == "arithmetic-tour":
        tour = torch.as_tensor(embedding_order(model.tok_emb.weight), device="cuda")
    return Coupling(mode, seed, tapes, grammar, tour)
