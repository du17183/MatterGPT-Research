"""Evaluate real C2 generation with packed independent Transformer streams."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

from action_residual import ActionHead, OnlineGraph, SYSTEMS, WIDTH, model_env


COUPLING_ARMS = ("batch-systematic", "prefix-systematic", "state-systematic", "state-ordered",
                 "state-ordered-lhs", "arithmetic-id", "arithmetic-tour", "rotation-pair", "rotation-ordered")


class Packed:
    def __init__(self, model, capacity, mode):
        self.model = model
        self.mode = mode
        self.capacity = capacity
        self.depth = model.get_block_size()+1
        self.layers = []
        self.cache = []
        self.slots = list(range(capacity))
        for modules in zip(model.blocks_1, model.blocks_2, strict=True):
            a, b = modules
            pack = {"modules": modules}
            def linear_stack(layers):
                return (torch.stack([m.weight for m in layers]), torch.stack([m.bias for m in layers]))
            pack["qkv"] = tuple(torch.stack(t) for t in zip(*(
                (torch.cat([k.weight for k in (layer.attn.query, layer.attn.key, layer.attn.value)]),
                 torch.cat([k.bias for k in (layer.attn.query, layer.attn.key, layer.attn.value)]))
                for layer in modules), strict=True))
            if mode != "fused-qkv":
                for key, linears in (("proj", [a.attn.proj, b.attn.proj]),
                                     ("up", [a.mlp[0], b.mlp[0]]), ("down", [a.mlp[2], b.mlp[2]])):
                    pack[key] = linear_stack(linears)
                for name in ("ln1", "ln2"):
                    norms = [getattr(layer, name) for layer in modules]
                    pack[name] = (torch.stack([m.weight for m in norms])[:, None],
                                  torch.stack([m.bias for m in norms])[:, None], norms[0].eps)
            self.layers.append(pack)
            dim = model.tok_emb.embedding_dim
            heads = a.attn.n_head
            self.cache.append(torch.zeros((2, 2, capacity, heads, self.depth, dim//heads), device="cuda"))

    @property
    def weight_bytes(self):
        return sum(x.numel()*x.element_size() for p in self.layers for key, parts in p.items()
                   if key != "modules" for x in parts if isinstance(x, torch.Tensor))

    @staticmethod
    def project(t, pack):
        w, bias = pack
        return torch.baddbmm(bias[:, None, :], t, w.transpose(-1, -2))

    @staticmethod
    def normalize(t, pack):
        w, bias, eps = pack
        return F.layer_norm(t, (t.shape[-1],), eps=eps)*w+bias

    def forward(self, h, depth, indices=None):
        pair, batch, dim = h.shape
        use_packed = self.mode == "packed" or (self.mode.startswith("route") and batch <= 8)
        for p, cache in zip(self.layers, self.cache):
            levels = p["modules"]
            heads = levels[0].attn.n_head
            head = dim//heads
            if use_packed:
                a = self.normalize(h, p["ln1"])
                s = self.project(a, p["qkv"])
            else:
                s = torch.stack([F.linear(layer.ln1(z), w, b)
                                 for layer, z, w, b in zip(levels, h, *p["qkv"], strict=True)])
            q, k, v = (x.reshape(pair, batch, heads, 1, head) for x in s.split(dim, dim=-1))
            keys, values = cache[..., :depth+1, :].unbind(0)
            if indices is None:
                keys[..., -1:, :].copy_(k)
                values[..., -1:, :].copy_(v)
            else:
                keys[..., -1:, :].index_copy_(1, indices, k)
                values[..., -1:, :].index_copy_(1, indices, v)
                keys = keys.index_select(1, indices)
                values = values.index_select(1, indices)
            if not use_packed:
                out = []
                for i, (layer, residual) in enumerate(zip(levels, h)):
                    a = F.scaled_dot_product_attention(q[i], keys[i], values[i], dropout_p=0.)
                    z = residual + layer.attn.proj(a.reshape(batch, dim))
                    out.append(z + layer.mlp(layer.ln2(z)))
                h = torch.stack(out)
                continue
            qkv_shape = (pair*batch, heads, -1, head)
            a = F.scaled_dot_product_attention(
                q.reshape(qkv_shape), keys.reshape(qkv_shape), values.reshape(qkv_shape), dropout_p=0.)
            z = h + self.project(a.reshape(pair, batch, dim), p["proj"])
            h = z + self.project(F.gelu(self.project(self.normalize(z, p["ln2"]), p["up"])), p["down"])
        return self.model.head(self.model.ln_f(self.model.linear(torch.cat(tuple(h), -1))))[:, None, :]

    def prefill(self, prop, sym):
        types = torch.zeros((self.capacity, 1), dtype=torch.long, device=prop.device)
        p = self.model.prop_nn(prop.unsqueeze(1))+self.model.type_emb(types)
        s = self.model.sym_nn(sym).unsqueeze(1)+self.model.type_emb(types+2)
        self.forward(torch.stack((p[:, 0], s[:, 0])), 0)

    def step(self, position, tokens, indices=None):
        word = self.model.tok_emb(tokens)+self.model.pos_emb[0, position]+self.model.type_emb(torch.ones_like(tokens))
        return self.forward(word[:, 0].expand(2, -1, -1), position+1, indices)


class Legacy:
    def __init__(self, model, batch, slot_class):
        self.state = slot_class(model, batch)
        self.slots = list(range(batch))

    def prefill(self, prop, sym):
        self.state.prefill(self.slots, prop, sym)

    def step(self, position, tokens):
        return self.state.decode(self.slots, [position]*len(self.slots), tokens)


@torch.inference_mode()
def run(target, batch, mode, arm, env, slot_class, seed, allocations, training_seed, sampler):
    model, hidden, grammar, masks, prefix, filtered, draw, _ = env
    mask = masks(grammar)
    v = grammar.stoi
    eos, bos = v["<"], v[">"]
    words = target["raw"].split()
    start = next(i for i, x in enumerate(words) if x.isdecimal())
    prompt = [bos] + [v[x] for x in words[:start]] + [v["0"]]
    values = torch.tensor([[target["property"]]]*batch, dtype=torch.float32, device="cuda")
    syms = torch.eye(7, device="cuda")[[SYSTEMS.index(target["phase"])]*batch]
    tapes = np.random.default_rng(seed).random((batch, 416))
    tape = torch.tensor(tapes, device="cuda", dtype=torch.float64)
    coupling = None
    if sampler in COUPLING_ARMS:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"innovation2-wave4/src"))
        from coupled_sampling import builder
        coupling = builder(sampler, seed, tapes, grammar, model)
    states, graphs = [prefix(grammar) for _ in range(batch)], [OnlineGraph(len(grammar.indices)) for _ in range(batch)]
    history = [prompt.copy() for _ in range(batch)]
    attempts = [0]*batch
    status = ["LENGTH_LIMIT"]*batch
    active = list(range(batch))
    head = arm
    cap = max(len(grammar.indices)+1, len(grammar.labels))
    torch.cuda.synchronize()
    t0 = perf_counter()
    key = (mode, batch)
    if mode.startswith("legacy"):
        engine = Legacy(model, batch, slot_class)
    else:
        if key not in allocations:
            allocations[key] = Packed(model, batch, mode)
        engine = allocations[key]
    initial_cache = engine.cache if isinstance(engine, Packed) else None
    torch.cuda.synchronize()
    init = perf_counter()-t0
    t0 = perf_counter()
    engine.prefill(values, syms)
    hidden.clear()
    for j, token in enumerate(prompt):
        z = engine.step(j, torch.full((batch, 1), token, device="cuda", dtype=torch.long))
        h = hidden.pop()
        if j > 0:
            for state, graph in zip(states, graphs):
                assert token in mask.allowed_ids(state, 416-j)
                graph.append(state, grammar.itos[token])
    prefill_s = perf_counter()-t0
    ftime = 0.
    processed_rows = batch
    fused_steps = 0
    compact_base = None
    compressed = False
    bypassed_topk = 0
    for length in range(len(prompt), 416):
        legal, ids, fs = [], [], []
        fstart = perf_counter()
        for i in active:
            ll = sorted(mask.allowed_ids(states[i], 416-length))
            legal.append(ll)
            if head is not None:
                ids.append(ll+[-1]*(cap-len(ll)))
                feat = graphs[i].features(states[i], [grammar.itos[j] for j in ll]) if ll else []
                fs.append(feat+[(0,)*WIDTH]*(cap-len(feat)))
        ftime += perf_counter()-fstart
        if mode == "legacy-active" or compressed:
            logits = z[:, 0]
            ht = h[:, 0]
        else:
            logits = z[active, 0]
            ht = h[active, 0]
        bool_mask = np.zeros((len(active), len(v)), dtype=np.bool_)
        for i, chosen in enumerate(legal):
            bool_mask[i, chosen if chosen else [eos]] = True
        scores = logits.masked_fill(~torch.as_tensor(bool_mask, device="cuda"), -torch.inf)
        if head is not None:
            it = torch.as_tensor(ids, dtype=torch.long, device="cuda")
            st = head(ht, logits.gather(-1, it.clamp_min(0)), it,
                      torch.as_tensor(np.asarray(fs, np.int8), device="cuda"))
            # A padded index is routed to a scratch column, never to token zero.
            index = torch.where(it >= 0, it, len(v))
            scores = F.pad(scores, (0, 1)).scatter(-1, index, st)[:, :len(v)]
        topk_count = 50
        if sampler == "skip-redundant-topk" and max(map(len, legal)) <= 50:
            topk_count = 0
            bypassed_topk += 1
        pp = torch.softmax(filtered(scores/.9, topk_count, .9), dim=-1)
        if coupling is None:
            samples = draw(pp, tape[active, length-1]).tolist()
        else:
            samples = coupling.sample(pp, active, states, graphs, history, legal, length-1, draw).tolist()
        survivors, incoming = [], []
        dense_words = [eos]*batch
        for i, token, ll in zip(active, samples, legal, strict=True):
            attempts[i] += 1
            if not ll:
                status[i] = "DEAD_END"
            elif token == eos:
                status[i] = "EOS"
            else:
                assert token in ll, (target["structure_group"], i, length, token)
                graphs[i].append(states[i], grammar.itos[token])
                history[i].append(token)
                dense_words[i] = token
                incoming.append(token)
                survivors.append(i)
        active = survivors
        if not active or length == 415:
            break
        if mode == "legacy-active":
            engine.slots = active
            next_tokens = incoming
        else:
            next_tokens = dense_words
        indices = None
        if mode == "route-adaptive" and len(active) <= min(8, batch//2):
            compressed = True
            indices = torch.as_tensor(active, device="cuda")
            next_tokens = incoming
        elif mode in ("route-compact", "route-amortized"):
            remaining = 415-length
            enough_future = mode == "route-compact" or remaining >= 32
            if compact_base is None and enough_future and len(active) <= min(8, batch//2):
                compact_base = active.copy()
                idx = torch.as_tensor(compact_base, device="cuda")
                # One-time compaction of written positions. Retain later slots for append.
                for cache in engine.cache:
                    segment = cache[..., :length+1, :]
                    segment[:, :, :len(active)].copy_(segment.index_select(2, idx))
                engine.cache = [cache[:, :, :len(active)] for cache in engine.cache]
                engine.capacity = len(active)
            if compact_base is not None:
                next_tokens = [dense_words[i] for i in compact_base]
        if compact_base is not None:
            z = engine.step(length, torch.as_tensor(next_tokens, device="cuda")[:, None])
            if active != compact_base:
                row_map = [compact_base.index(i) for i in active]
                z = z[row_map]
            compressed = True
        elif isinstance(engine, Packed):
            z = engine.step(length, torch.as_tensor(next_tokens, device="cuda")[:, None], indices)
        else:
            z = engine.step(length, torch.as_tensor(next_tokens, device="cuda")[:, None])
        h = hidden.pop()
        if compact_base is not None and active != compact_base:
            h = h[row_map]
        if mode == "packed" or mode.startswith("route") and len(next_tokens) <= 8:
            fused_steps += 1
        processed_rows += len(next_tokens)
    torch.cuda.synchronize()
    end = perf_counter()
    if initial_cache is not None:
        engine.cache = initial_cache
        engine.capacity = batch
    rows = []
    for i, tokens in enumerate(history):
        raw = " ".join(grammar.itos[t] for t in tokens[1:])
        rows.append(dict(draw=i, seed=training_seed, request_id=f"{target['structure_group']}-{i}",
                         target_id=target["structure_group"], target_composition=target.get("composition", ""),
                         condition={"formation_energy_per_atom": target["property"]},
                         reconstruction_seed=seed+i, sampling_seed=seed,
                         tape_sha=sha256(tapes[i].astype("<f8").tobytes()).hexdigest(),
                         status=status[i], slices=raw, forward=attempts[i], tokens=len(tokens)-1,
                         native_parse=bool(grammar.native(raw)), components=states[i].n-graphs[i].joins,
                         cycle_rank=graphs[i].rank, edge_count=graphs[i].edges))
    return (dict(batch=batch, seed=seed, mode=mode, target=target["structure_group"], forward_wall_s=end-t0,
                 setup_s=init, prefill_host_s=prefill_s, feature_host_s=ftime, start=t0, end=end,
                 active_tokens=sum(attempts), dense_tokens=processed_rows,
                 native=sum(row["native_parse"] for row in rows), eos=status.count("EOS"),
                 additional_weight_bytes=getattr(engine, "weight_bytes", 0), requests=batch,
                 packed_steps=fused_steps, bypassed_topk=bypassed_topk, sampler=sampler,
                 coupled_draws=coupling.coupled if coupling is not None else 0),
            rows)


def main():
    p = ArgumentParser()
    for label in ("repo", "ref", "roster", "out"):
        p.add_argument(label, type=Path)
    p.add_argument("--mode", nargs="+", default=("legacy-active", "legacy-fixed", "fused-qkv", "packed"))
    p.add_argument("--batches", nargs="+", type=int, default=(1, 6, 24))
    p.add_argument("--max-targets", type=int, default=6)
    p.add_argument("--seed", type=int, default=832030)
    p.add_argument("--base-seed", type=int, default=9301)
    p.add_argument("--heads", nargs="+", default=("frozen",))
    p.add_argument("--weights", type=Path)
    p.add_argument("--samplers", nargs="+", choices=("frozen", "skip-redundant-topk", *COUPLING_ARMS), default=("frozen",))
    p.add_argument("--publish-directly", action="store_true")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision = "ieee"
    env = model_env(a.repo, a.ref, a.base_seed, incremental=True)
    hist = next((a.repo/"archive/project/experiments").glob("P107_*/src"))
    sys.path.insert(0, str(hist))
    from kv_cache_compaction import SlotKV
    targets = json.loads(a.roster.read_bytes())[:a.max_targets]
    truth = {}
    allocations = {}
    results = []
    if a.publish_directly and len(a.mode)*len(a.heads)*len(a.samplers) != 1:
        p.error("A live publication directory accepts exactly one arm")
    arm_grid = [(mode, head, sampler) for mode in a.mode for head in a.heads for sampler in a.samplers]
    for i, target in enumerate(targets):
        bs = a.batches[i % len(a.batches)]
        seed = a.seed+i
        for mode, regime, sampler in arm_grid[::(-1 if i%2 else 1)]:
            head = None
            if regime != "frozen":
                head = ActionHead(len(env[2].stoi), regime).eval().cuda()
                head.load_state_dict(torch.load(a.weights/f"{regime}.pt", map_location="cpu", weights_only=True))
            row, jobs = run(target, bs, mode, head, env, SlotKV, seed, allocations, a.base_seed, sampler)
            row["head"] = regime
            label = f"{mode}-{regime}" + ("" if sampler == "frozen" else f"-{sampler}")
            where = a.out if a.publish_directly else a.out/label
            where.mkdir(exist_ok=True)
            final = where/f"pool_{i:03d}.json"
            tmp = final.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(metrics=row, requests=jobs), indent=2)+"\n")
            tmp.replace(final)
            results.append(row)
            truth[i, mode, regime, sampler] = [(x["tape_sha"], x["status"], x["slices"], x["native_parse"]) for x in jobs]
            print(json.dumps(row), flush=True)
    mismatches = defaultdict(int)
    for i, target in enumerate(targets):
        for mode, head, sampler in arm_grid:
            baseline = truth[i, a.mode[0], head, a.samplers[0]]
            mismatches[mode, head, sampler] += sum(a != b for a, b in zip(
                baseline, truth[i, mode, head, sampler], strict=True))
    (a.out/"results.json").write_text(json.dumps(dict(
        measurements=results, mismatch={"/".join(k): v for k, v in mismatches.items()},
        seed=a.seed, frozen_assets=env[-1], gpu=torch.cuda.get_device_name(), torch=torch.__version__), indent=2)+"\n")


if __name__ == "__main__":
    main()
