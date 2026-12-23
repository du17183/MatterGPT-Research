"""Frozen dual-property native incremental inference and isolated C2 branches."""
from collections import Counter
from copy import copy
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
import hashlib
import json

import numpy as np
import torch
from ar import BOS, EOS, C2, TOKENS, c2
from kv_cache_compaction import SlotKV
from mask30 import Masks, Prefix, lower_bound

ROOT = Path(__file__).resolve().parents[1]
WINDOW = 415
BOUNDARIES = ("first_edge", "eighth_edge", "first_coverage")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            result.update(block)
    return result.hexdigest()


def clone_state(original):
    state = copy(original)
    state.words = original.words.copy()
    state.keys = original.keys.copy()
    state.covered = original.covered.copy()
    return state


def state_record(state, masks, remaining):
    allowed = masks.allowed_ids(state, remaining)
    return dict(phase=state.phase, header=state.header, n=state.n, words=state.words.copy(),
                coverage_bits=state.coverage_bits, endpoints=[state.u, state.v],
                covered=sorted(state.covered), edges=sorted(state.keys), duplicates=state.duplicates,
                legal_ids=list(allowed), interval=state.mask_interval, eos=EOS in allowed,
                node_limit=len(masks.index_ids), lower_bound=lower_bound(state.n-state.coverage_bits.bit_count()),
                remaining=remaining)


def tape(key, device):
    seed = int(digest(["P218 path", key]), 16) % (2**63)
    values = torch.rand((WINDOW,), device=device, generator=torch.Generator(device=device).manual_seed(seed))
    return seed, values


@dataclass
class Request:
    key: str
    cond: tuple
    prefix: tuple = ()
    snapshot: object = None
    capture: tuple = ()


@dataclass
class Snapshot:
    tokens: tuple
    condition: tuple
    state: object
    edges: int
    buffers: dict
    logits: object
    trace: tuple
    record: dict


class Decoder:
    def __init__(self, model):
        if model.training or model.get_block_size() != WINDOW:
            raise ValueError("Expected frozen, eval-mode 415-window model")
        self.model = model
        self.device = next(model.parameters()).device

    def synchronize(self):
        if self.device.type == "cuda":
            torch.cuda.synchronize(self.device)

    @torch.inference_mode()
    def run(self, requests, horizon=WINDOW):
        if not requests or len({r.key for r in requests}) != len(requests):
            raise ValueError("Need distinct, nonempty reservations")
        self.synchronize()
        start = perf_counter()
        n = len(requests)
        cache = SlotKV(self.model, n)
        states, tokens, traces, edge_counts, uniforms = [], [], [], [], []
        rng_ids, work, snapshots, stops = [], [Counter() for _ in requests], [{} for _ in requests], ["LENGTH"]*n
        prefix_masks = [Masks(C2) for _ in requests]
        calls = Counter()
        props = torch.tensor([r.cond for r in requests], device=self.device, dtype=torch.float32)
        if props.shape != (n, 2) or not bool(props.isfinite().all()):
            raise ValueError("Require two finite standardized properties")
        logit = {}
        for i, r in enumerate(requests):
            snap = r.snapshot
            state = clone_state(snap.state) if snap else Prefix(C2)
            for j, word in enumerate(r.prefix):
                if snap or word not in prefix_masks[i].allowed_ids(state, WINDOW-j) or word==EOS:
                    raise ValueError("Invalid raw continuation prefix")
                state.append(TOKENS[word])
            states.append(state)
            if snap and (r.prefix or snap.state.phase != "edge"):
                raise ValueError("Can resume only a captured semantic boundary")
            p = snap.tokens if snap else r.prefix
            if len(p)>=horizon:
                raise ValueError("Prefix exceeds requested horizon")
            tokens.append(list(p))
            traces.append(list(snap.trace) if snap else [])
            edge_counts.append(snap.edges if snap else (len(state.keys)+state.duplicates))
            rng, u = tape(r.key,self.device)
            rng_ids.append(rng)
            uniforms.append(u)
        # Only same-condition snapshots may supply cache rows. A changed
        # condition enters exactly the same prefill path as a fresh prefix.
        fresh = [i for i,r in enumerate(requests) if r.snapshot is None or r.cond != r.snapshot.condition]
        if fresh:
            cache.prefill(fresh, props[fresh], torch.zeros((len(fresh),7), device=self.device))
            calls["condition_physical_forwards"] += 1
            for i in fresh:
                work[i]["condition_rows"] += 1
        for i, r in enumerate(requests):
            if i in fresh:
                continue
            snap = r.snapshot
            for k, pair in snap.buffers.items():
                if k not in cache.storage:
                    _, a, _, d = pair[0].shape
                    cache.storage[k] = tuple(x.new_zeros((n,a,WINDOW+1,d)) for x in pair)
                for store, payload in zip(cache.storage[k], pair, strict=True):
                    store[i:i+1,:,:payload.shape[2]].copy_(payload)
                    work[i]["cache_copied_bytes"] += payload.numel()*payload.element_size()
            logit[i] = snap.logits
        for pos in range(1+max((len(tokens[i]) for i in fresh), default=-1)):
            ix = [i for i in fresh if pos <= len(tokens[i])]
            if not ix:
                continue
            x = torch.tensor([[BOS if pos==0 else tokens[i][pos-1]] for i in ix], device=self.device)
            q = cache.decode(ix,[pos]*len(ix),x)[:,0,:]
            calls["token_prefill_physical_forwards"] += 1
            for i, v in zip(ix,q,strict=True):
                logit[i] = v
                work[i]["prefill_token_rows"] += 1
        alive = list(range(n))
        while alive:
            for i in alive:
                s = states[i]
                for gate in requests[i].capture:
                    if gate not in BOUNDARIES:
                        raise ValueError(gate)
                    ready = s.phase=="edge" and {
                        "first_edge":edge_counts[i]==1, "eighth_edge":edge_counts[i]==8,
                        "first_coverage":s.coverage_bits.bit_count()==s.n,
                    }[gate]
                    if ready and gate not in snapshots[i]:
                        span = len(tokens[i])+2  # condition, BOS, then tokens
                        buffers = {k:tuple(v[i:i+1,:,:span].clone() for v in pair)
                                   for k,pair in cache.storage.items()}
                        work[i]["snapshot_bytes"] += sum(v.numel()*v.element_size() for p in buffers.values() for v in p)
                        snapshots[i][gate] = Snapshot(tuple(tokens[i]),requests[i].cond,clone_state(s),
                            edge_counts[i],buffers,logit[i].clone(),tuple(traces[i]),
                            state_record(s,prefix_masks[i],WINDOW-len(tokens[i])))
            active, allowed_lists = [], []
            for i in alive:
                allowed = prefix_masks[i].allowed_ids(states[i], horizon-len(tokens[i]))
                work[i]["mask_checks"] += 1
                if not allowed:
                    stops[i] = "DEAD_PREFIX"
                    continue
                active.append(i)
                allowed_lists.append(allowed)
            if not active:
                break
            z = torch.stack([logit[i] for i in active])
            mask = torch.zeros(z.shape,dtype=torch.bool,device=self.device)
            ii = [i for i,a in enumerate(allowed_lists) for _ in a]
            jj = [j for a in allowed_lists for j in a]
            mask[ii,jj] = True
            p = z.masked_fill(~mask, -torch.inf).softmax(-1)
            u = torch.stack([uniforms[i][len(tokens[i])] for i in active])
            candidates = (p.cumsum(-1)<u[:,None]).sum(-1).clamp_max(p.shape[1]-1)
            probability = p.gather(1,candidates[:,None]).squeeze(1)
            values = torch.stack((candidates,probability,u),dim=1).tolist()
            alive = []
            for i, a, (word, prob, draw) in zip(active,allowed_lists,values,strict=True):
                w = int(word)
                if w not in a or not 0<prob<=1.000001:
                    stops[i] = "NUMERIC_FAILED"
                    continue
                traces[i].append((w,prob,draw))
                work[i]["sampled_tokens"] += 1
                if w==EOS:
                    stops[i] = "EOS"
                    states[i].append(TOKENS[w])
                    continue
                if states[i].phase=="image":
                    edge_counts[i]+=1
                tokens[i].append(w)
                states[i].append(TOKENS[w])
                if states[i].phase=="unknown":
                    raise AssertionError("C2 advanced into unknown state")
                if len(tokens[i])<horizon:
                    alive.append(i)
            if alive:
                q = cache.decode(alive,[len(tokens[i]) for i in alive],
                                 torch.tensor([[tokens[i][-1]] for i in alive],device=self.device))[:,0,:]
                calls["suffix_physical_forwards"] += 1
                for i, v in zip(alive,q,strict=True):
                    logit[i] = v
                    work[i]["suffix_token_rows"] += 1
        self.synchronize()
        wall = perf_counter()-start
        # Deterministic per-candidate allocation of shared batch wall seconds.
        total = sum(w["prefill_token_rows"]+w["suffix_token_rows"]+w["condition_rows"] for w in work)
        checks_start = perf_counter()
        records = []
        for i, ids in enumerate(tokens):
            words = [TOKENS[t] for t in ids]
            text = " ".join(words)
            before = perf_counter()
            c2_pass = bool(words and stops[i]=="EOS" and c2(words))
            native = bool(c2_pass and C2.native(text))
            check_s = perf_counter()-before
            w = work[i]
            share = (w["prefill_token_rows"]+w["suffix_token_rows"]+w["condition_rows"])/max(total,1)
            records.append(dict(tokens=ids,path=requests[i].key,terminal=stops[i],raw_slices=text,
                c2_pass=c2_pass,native_pass=native,status="ACCEPTED" if native else "REJECTED",
                token_trace=traces[i],seed=rng_ids[i],state=state_record(states[i],prefix_masks[i],WINDOW-len(ids)),
                snapshots={name:v.record for name,v in snapshots[i].items()}, work=dict(w),
                generation_share_s=share*wall, endpoint_check_s=check_s,
                shared_tokens=len(requests[i].snapshot.tokens) if requests[i].snapshot else 0,
                same_condition_cache=bool(requests[i].snapshot and requests[i].cond==requests[i].snapshot.condition),
                proposal_cond=list(requests[i].cond)))
        receipt=dict(calls=dict(calls),rows=n,wall_s=wall,endpoint_check_wall_s=perf_counter()-checks_start,
                     peak_active_kv_bytes=cache.allocated_bytes,
                     retained_snapshot_bytes=sum(w["snapshot_bytes"] for w in work),
                     restored_cache_bytes=sum(w["cache_copied_bytes"] for w in work))
        return records,snapshots,receipt
