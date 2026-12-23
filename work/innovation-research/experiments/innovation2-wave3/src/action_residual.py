"""Frozen Transformer action-residual pilot for bounded graph serialization."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
import random
import sys
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "innovation2-wave2/src"))
from architecture_pilots import SYSTEMS, cmp, frozen_funcs

REGIMES = ("static", "state", "local", "shuffled", "linear", "full", "joint", "risk",
           "state-gate", "linear-local", "linear-shuffled", "linear-cycle", "constant", "constant-local", "linear-cond")
PHASE = {"edge": 0, "second": 1, "image": 2}
WIDTH = 12
DIM = 32
GEOMETRY = {''.join(c): tuple("-o+".index(t) - 1 for t in c)
            for c in product("-o+", repeat=3)}


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


class OnlineGraph:
    """Track DSU, signed forest potentials, multiedges and exact rank over Q."""
    def __init__(self, capacity):
        self.parent = list(range(capacity))
        self.offset = [(0, 0, 0)] * capacity
        self.size = [1] * capacity
        self.degree = [0] * capacity
        self.multiplicity = Counter()
        self.seen = set()
        self.joins = 0
        self.edges = 0
        self.line = None
        self.normal = None
        self.rank = 0

    def lookup(self, u):
        p = self.parent[u]
        if p == u:
            return u, self.offset[u]
        r, w = self.lookup(p)
        self.parent[u] = r
        self.offset[u] = add(self.offset[u], w)
        return r, self.offset[u]

    def independent(self, w):
        if not any(w) or self.rank == 3:
            return False
        if self.rank == 0:
            return True
        if self.rank == 1:
            return any(cross(self.line, w))
        return sum(a*b for a, b in zip(self.normal, w)) != 0

    @staticmethod
    def key(u, v, w):
        if u > v or u == v and w > (0, 0, 0):
            return v, u, tuple(-x for x in w)
        return u, v, w

    def add_edge(self, u, v, w):
        a, p = self.lookup(u)
        b, q = self.lookup(v)
        delta = sub(add(p, w), q)
        if a != b:
            if self.size[a] < self.size[b]:
                self.parent[a] = b
                self.offset[a] = tuple(-x for x in delta)
                self.size[b] += self.size[a]
            else:
                self.parent[b] = a
                self.offset[b] = delta
                self.size[a] += self.size[b]
            self.joins += 1
        elif self.independent(delta):
            if self.rank == 0:
                self.line = delta
            elif self.rank == 1:
                self.normal = cross(self.line, delta)
            self.rank += 1
        self.degree[u] += 1
        self.degree[v] += 1
        self.multiplicity[min(u, v), max(u, v)] += 1
        self.seen.add(self.key(u, v, w))
        self.edges += 1

    def append(self, state, word):
        if state.phase == "image" and word in GEOMETRY:
            self.add_edge(state.u, state.v, GEOMETRY[word])
        state.append(word)

    def features(self, state, words):
        phase, n = state.phase, state.n
        components, missing = n-self.joins, n-state.coverage_bits.bit_count()
        v0 = state.v if phase == "image" else None
        u0 = state.u if phase in ("second", "image") else None
        if u0 is not None:
            ru, pu = self.lookup(u0)
        if v0 is not None:
            rv, pv = self.lookup(v0)
        f = []
        for word in words:
            # Shared state, followed by action-specific local and structural effects.
            dg = pair = cover = join = novelty = cycle = completion = 0
            if word.isdecimal():
                v = int(word)
                dg = min(self.degree[v], 12)
                cover = int(self.degree[v] == 0)
                if u0 is not None:
                    pair = min(self.multiplicity[min(u0, v), max(u0, v)], 8)
                    join = int(ru != self.lookup(v)[0])
                    completion = int(v == u0)
            elif phase == "image":
                w = GEOMETRY[word]
                dg = min(self.degree[u0]+self.degree[v0], 12)
                pair = min(self.multiplicity[min(u0, v0), max(u0, v0)], 8)
                cover = int(self.degree[u0] == 0) + int(v0 != u0 and self.degree[v0] == 0)
                join = int(ru != rv)
                novelty = int(self.key(u0, v0, w) not in self.seen)
                cycle = int(ru == rv and self.independent(sub(add(pu, w), pv)))
                completion = int(u0 == v0 and not any(w))
            elif word == "<":
                completion = int(components == 1 and self.rank == 3)
            f.append((PHASE[phase], min(n, 24), min(missing, 24), min(components, 24), self.rank,
                      dg, pair, cover, join, novelty, cycle, completion))
        return f


def model_env(repo, ref, seed, *, incremental=False):
    a = repo/"archive/project/experiments"
    assets = ref/"local_runs/run-fetch-resumed/assets"
    up = assets/"SLICES-v4.0.2"
    sys.path[:0] = [str(a/"P30_constrained_curriculum/src"), str(repo/"archive/project/p15_20261122/src"),
                    str(up/"src")]
    from mask30 import Masks, Prefix
    from constraints import Grammar
    vpath = next(a.glob("P100_*/manifests/vocabulary.json"))
    mpath = up/"MatterGPT/1_train_generate/model.py"
    weights = assets/"weights"
    cpath = weights/f"mattergpt-p115-mle-seed{seed}-step2000.pt"
    ck_sha = {name: dig for dig, name in (x.split() for x in (weights/"SHA256SUMS").read_text().splitlines())}
    hashes = {p.name: sha256(p.read_bytes()).hexdigest() for p in (vpath, mpath, cpath)}
    assert hashes[vpath.name] == "55027afe9651cf41aa0736e58649a942cd8147cde0ebe054c00b05650a281001"
    assert hashes[mpath.name] == "706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc"
    assert hashes[cpath.name] == ck_sha[cpath.name]
    vocab = json.loads(vpath.read_bytes())
    grammar = Grammar(vocab)
    source = importlib.util.spec_from_file_location("action_teacher", mpath)
    mod = importlib.util.module_from_spec(source)
    source.loader.exec_module(mod)
    model = mod.MatterGPT(mod.MatterGPTConfig(vocab_size=len(vocab), block_size=415, n_layer=8,
                            n_head=8, n_embd=512, sym_dim=7, num_props=1))
    checkpoint = torch.load(cpath, map_location="cpu", weights_only=True)
    assert (checkpoint["seed"], checkpoint["arm"], checkpoint["step"]) == (seed, "MLE", 2000)
    model.load_state_dict({k.removeprefix("base."): v for k, v in checkpoint["model"].items()}, strict=True)
    model.eval().requires_grad_(False).cuda()
    hidden = []
    def capture_hidden(module, inputs):
        x, = inputs
        if incremental:
            hidden.append(x.reshape(x.shape[0], -1, x.shape[-1]))
        else:
            hidden.append(x[:, 1:])
    model.head.register_forward_pre_hook(capture_hidden)
    filtered, draw = frozen_funcs(repo)
    return model, hidden, grammar, Masks, Prefix, filtered, draw, hashes


def dataset(root, vocab, seed, limits):
    def read(split):
        with (root/f"{split}.csv").open() as fp:
            for line, row in enumerate(csv.DictReader(fp)):
                raw = row["SLICES"]
                words = raw.split()
                if 24 <= len(words) <= 146 and all(w in vocab for w in words):
                    yield dict(line=line, raw=raw, words=words, composition=cmp(words),
                               prop=float(row["formation_energy_per_atom"]), sym=SYSTEMS.index(row["crystal_system"]))
    rng = random.Random(seed)
    rows = {s: list(read(s)) for s in ["train", "val", "test"]}
    excluded = {r["composition"] for r in rows["train"]}
    seen = set(excluded)
    recovered = {}
    for s, size in zip(rows, limits):
        items = rows[s][:]
        rng.shuffle(items)
        used = set()
        picked = []
        for r in items:
            composition = r["composition"]
            if s != "train" and (composition in seen or composition in used):
                continue
            if len(picked) < size:
                picked.append(r)
            used.add(composition)
        recovered[s] = sorted(picked, key=lambda r: len(r["words"]))
        seen.update(used)
    return recovered


def prepare(model, hidden, grammar, masks, prefix, items):
    vocab = grammar.stoi
    pad = vocab["<"]
    cap = max(len(grammar.indices)+1, len(grammar.labels))
    rows = {key: [] for key in ("h", "base", "ids", "f", "target", "group", "phase")}
    skipped = 0
    with torch.no_grad():
        for start in range(0, len(items), 12):
            pack = items[start:start+12]
            t = max(len(r["words"]) for r in pack)+1
            x = np.full((len(pack), t), pad, np.int64)
            bx, bt, ids, feat, yy, gg, ph = [], [], [], [], [], [], []
            for i, row in enumerate(pack):
                sequence = [vocab[">"]] + [vocab[w] for w in row["words"]]
                x[i, :len(sequence)] = sequence
                state = prefix(grammar)
                online = OnlineGraph(len(grammar.indices))
                for j, word in enumerate(row["words"]+["<"]):
                    if state.phase in PHASE:
                        legal = sorted(masks.allowed_ids(state, 415-j))
                        if vocab[word] in legal:
                            bx.append(i)
                            bt.append(j)
                            ids.append(legal+[-1]*(cap-len(legal)))
                            f = online.features(state, [grammar.itos[z] for z in legal])
                            feat.append(f+[(0,)*WIDTH]*(cap-len(legal)))
                            yy.append(legal.index(vocab[word]))
                            gg.append(start+i)
                            ph.append(PHASE[state.phase])
                        else:
                            skipped += 1
                    online.append(state, word)
            if not yy:
                continue
            x = torch.tensor(x, device="cuda")
            p = torch.tensor([[r["prop"]] for r in pack], device="cuda", dtype=torch.float32)
            s = torch.eye(7, device="cuda")[[r["sym"] for r in pack]]
            logits = model(x, prop=p, sym=s)[0][bx, bt]
            h = hidden.pop()[bx, bt]
            id_tensor = torch.tensor(ids, device="cuda", dtype=torch.int32)
            rows["h"].append(h.half())
            rows["base"].append(logits.gather(-1, id_tensor.clamp_min(0).long()))
            rows["ids"].append(id_tensor)
            rows["f"].append(torch.tensor(np.asarray(feat, dtype=np.int8), device="cuda"))
            for name, vals in (("target", yy), ("group", gg), ("phase", ph)):
                rows[name].append(torch.tensor(vals, device="cuda", dtype=torch.long))
    return {k: torch.cat(parts) for k, parts in rows.items()}, skipped


class ActionHead(nn.Module):
    def __init__(self, n, regime):
        super().__init__()
        self.regime = regime
        self.q = nn.Linear(512, DIM)
        self.k = nn.Embedding(n, DIM)
        self.feature = nn.Sequential(nn.Linear(WIDTH, DIM), nn.SiLU(), nn.Linear(DIM, DIM))
        self.linear = nn.Linear(WIDTH, DIM)
        nn.init.zeros_(self.q.weight)
        nn.init.zeros_(self.q.bias)
        self.register_buffer("s", torch.tensor([2, 24, 24, 24, 3, 12, 8, 2, 1, 1, 1, 1]))

    def forward(self, h, base, ids, feature):
        mask = ids >= 0
        f = feature.float()/self.s
        if self.regime == "static":
            f = torch.zeros_like(f)
        elif self.regime in ("state", "state-gate"):
            f = f * (torch.arange(WIDTH, device=f.device)<5)
        elif self.regime in ("local", "linear-local", "constant-local"):
            f = f * (torch.arange(WIDTH, device=f.device)<8)
        elif self.regime in ("shuffled", "linear-shuffled"):
            count = mask.sum(-1, keepdim=True).clamp_min(1)
            # Deterministic within-prefix placebo, preserving feature histogram.
            index = ((torch.arange(f.shape[1], device=f.device)+1) % count)
            f = f.gather(1, index[..., None].expand_as(f))
        q = self.q(h.float())[:, None]
        if self.regime == "linear-cycle":
            f = f * (torch.arange(WIDTH, device=f.device)>=8)
        if self.regime in ("constant", "constant-local"):
            q = self.q.bias[None, None]
        if self.regime.startswith("linear") or self.regime in ("constant", "constant-local"):
            k = self.linear(f)
        elif self.regime in ("joint", "state-gate"):
            k = self.feature(f) * torch.tanh(self.k(ids.clamp_min(0))) + self.k(ids.clamp_min(0))
        else:
            k = self.feature(f) + self.k(ids.clamp_min(0))
        if self.regime == "risk":
            q = q * (f[..., :1] != 0)
        if self.regime == "linear-cond":
            q = q * (1 + f[..., :1])
        return (base+(q*k).sum(-1)/DIM**.5).masked_fill(~mask, -torch.inf)


def infer_head(head, data, idx):
    h, base, ids, f = (data[k][idx] for k in ("h", "base", "ids", "f"))
    return head(h, base, ids, f) if head else base.masked_fill(ids < 0, -torch.inf)


@torch.no_grad()
def assess(head, data):
    loss, acc = [], []
    for idx in torch.arange(len(data["h"]), device="cuda").split(2048):
        s = infer_head(head, data, idx)
        y = data["target"][idx]
        loss.append(F.cross_entropy(s, y, reduction="none"))
        acc.append(s.argmax(-1) == y)
    loss, acc, phase, groups = (v.cpu().numpy() for v in
                               (torch.cat(loss), torch.cat(acc), data["phase"], data["group"]))
    report = dict(n=int(loss.size), nll=float(loss.mean()), acc=float(acc.mean()),
                  by_phase={str(k): [int((j := phase == k).sum()), float(loss[j].mean()), float(acc[j].mean())]
                            for k in sorted(set(phase.tolist()))})
    grouped = {str(k): [int((j := groups == k).sum()), float(loss[j].mean()), float(acc[j].mean())]
               for k in sorted(set(groups.tolist()))}
    return report, grouped


def main():
    p = ArgumentParser()
    for label in ("repo", "ref", "out"):
        p.add_argument(label, type=Path)
    p.add_argument("--steps", type=int, default=360)
    p.add_argument("--limits", type=int, nargs=3, default=(800, 110, 110))
    p.add_argument("--regimes", nargs="+", choices=REGIMES, default=REGIMES)
    p.add_argument("--seed", type=int, default=81031)
    p.add_argument("--base-seed", type=int, default=9301)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision("highest")
    model, hidden, grammar, masks, prefix, _, _, hashes = model_env(a.repo, a.ref, a.base_seed)
    masks = masks(grammar)
    source = a.ref/"recovery_assets/restored/data/splits"
    data = dataset(source, grammar.stoi, a.seed, a.limits)
    arrays, stats = {}, {}
    started = perf_counter()
    for name, items in data.items():
        arrays[name], skipped = prepare(model, hidden, grammar, masks, prefix, items)
        stats[name] = dict(structures=len(items), events=len(arrays[name]["h"]), illegal_reference_steps=skipped,
                           sha256=sha256((source/f"{name}.csv").read_bytes()).hexdigest(),
                           ordered_indices=[row["line"] for row in items])
        print(name, len(items), len(arrays[name]["h"]), skipped, flush=True)
    torch.cuda.synchronize()
    feature_seconds = perf_counter()-started
    result = dict(seeds=dict(frozen=a.base_seed, pilot=a.seed), hardware=torch.cuda.get_device_name(),
                  torch=torch.__version__, assets=hashes, data=stats, feature_seconds=feature_seconds,
                  arms={}, steps=a.steps)
    rows = {}
    gpu_rng = torch.Generator(device="cuda").manual_seed(a.seed)
    train = arrays["train"]
    indices = torch.randint(len(train["h"]), (a.steps, 768), generator=gpu_rng, device="cuda")
    for regime in ("frozen", *a.regimes):
        torch.manual_seed(a.seed)
        head = ActionHead(len(grammar.stoi), regime).cuda() if regime != "frozen" else None
        wall = perf_counter()
        if head is not None:
            adam = torch.optim.AdamW(head.parameters(), lr=.0009, fused=True)
            for i in indices:
                adam.zero_grad(set_to_none=True)
                loss = F.cross_entropy(infer_head(head, train, i), train["target"][i])
                loss.backward()
                adam.step()
            torch.cuda.synchronize()
            torch.save(head.state_dict(), a.out/f"{regime}.pt")
        params = sum(x.numel() for x in head.parameters()) if head else 0
        val, valrows = assess(head, arrays["val"])
        test, testrows = assess(head, arrays["test"])
        result["arms"][regime] = dict(parameters_allocated=params, train_s=perf_counter()-wall, val=val, test=test)
        rows[regime] = dict(val=valrows, test=testrows)
        (a.out/"pilot.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")
        (a.out/"paired_groups.json").write_text(json.dumps(rows, ensure_ascii=False)+"\n")
        print(regime, result["arms"][regime], flush=True)


if __name__ == "__main__":
    main()
