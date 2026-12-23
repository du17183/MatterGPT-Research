"""Exact C2 mask-factorization audit and causal draft opportunities on generated traces."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys
from time import perf_counter


def lower(n):
    return 3*((max(0, n)+1)//2)


class CountFactored:
    def __init__(self, original):
        self.original = original
        self.all_endpoints = tuple(tuple(original.index_ids[:i]) for i in range(len(original.index_ids)+1))

    def allowed_ids(self, s, remaining):
        phase = s.phase
        o = self.original
        if phase not in ("edge", "atoms", "second", "image"):
            return o.allowed_ids(s, remaining)
        n, bits = s.n, s.coverage_bits
        missing = n-bits.bit_count()
        if phase == "image":
            unseen = (((1 << s.u)|(1 << s.v))&~bits).bit_count()
            return o.edge_ids if remaining >= 1+lower(missing-unseen) else ()
        select = self.all_endpoints[n]
        exclude = 0
        if phase == "second":
            exclude = 1 << s.u
            missing -= int(not (bits & exclude))
            base = 2
        else:
            missing -= 1
            base = 3
        if remaining < base+lower(missing):
            if remaining < base+lower(missing-1):
                select = ()
            else:
                free = ((1 << n)-1)&~(bits|exclude)
                selected = []
                while free:
                    bit = free & -free
                    selected.append(o.index_ids[bit.bit_length()-1])
                    free ^= bit
                select = tuple(selected)
        if phase == "atoms" and n < len(o.index_ids) and remaining >= 1+lower(n-bits.bit_count()+1):
            return (*select, *o.atom_ids)
        if phase == "edge" and bits.bit_count() == n:
            return (*select, o.eos)
        return select


def read_requests(paths, terminal):
    observed = set()
    for source in paths:
        for f in sorted(source.glob("pool_*.json")):
            content = json.loads(f.read_bytes())
            for row in content["requests"]:
                key = (row["tape_sha"], row["slices"])
                if key in observed or (row["status"] != "EOS" and terminal):
                    continue
                observed.add(key)
                yield row


def ngram_prefix(seq, phases, mask):
    monitors = defaultdict(Counter)
    seen = defaultdict(lambda: defaultdict(Counter))
    pending = []
    for i, actual in enumerate(seq):
        before = phases[i]
        legal = mask[i]
        for bins, name in (("global", "ordinary"), (before, "phase")):
            for k in (1, 2, 3, 4):
                if i < k:
                    continue
                subseq = tuple(seq[i-k:i])
                stats = seen[bins][subseq]
                pending.append((bins, subseq))
                counters = monitors[name, k]
                counters["eligible"] += 1
                total = stats.total()
                if not total:
                    continue
                draft, count = stats.most_common(1)[0]
                for threshold in (0, .6, .8):
                    if count < total*threshold:
                        continue
                    counters[f"considered_{threshold}"] += 1
                    counters[f"grammar_accepted_{threshold}"] += draft in legal
                    counters[f"accepted_{threshold}"] += draft == actual
        for bins, sub in pending:
            seen[bins][sub][actual] += 1
        pending.clear()
    return monitors


def main():
    p = ArgumentParser()
    for label in ("repo", "reference", "out"):
        p.add_argument(label, type=Path)
    p.add_argument("sources", type=Path, nargs="+")
    a = p.parse_args()
    lib = a.repo/"archive/project/experiments"
    up = a.reference/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src"
    sys.path[:0] = [str(lib/"P30_constrained_curriculum/src"), str(a.repo/"archive/project/p15_20261122/src"), str(up)]
    from constraints import Grammar
    from mask30 import Masks, Prefix

    raw_vocab = next(lib.glob("P100_*/manifests/vocabulary.json")).read_bytes()
    assert sha256(raw_vocab).hexdigest() == "55027afe9651cf41aa0736e58649a942cd8147cde0ebe054c00b05650a281001"
    vocab = json.loads(raw_vocab)
    grammar = Grammar(vocab)
    original = Masks(grammar)
    new = CountFactored(original)
    test = list(read_requests(a.sources, terminal=True))
    opportunities = Counter()
    outcomes = defaultdict(Counter)
    supports = []
    saved_states = []
    by_phase = defaultdict(Counter)
    by_target = defaultdict(Counter)
    for row in test:
        state = Prefix(grammar)
        seq = row["slices"].split()+["<"]
        old = None
        per_masks = []
        phases = []
        for i, token in enumerate(seq):
            remaining = 415-i
            legal = original.allowed_ids(state, remaining)
            fast = new.allowed_ids(state, remaining)
            assert set(legal) == set(fast)
            count = len(legal)
            token_id = vocab[token]
            assert token_id in legal, (row["request_id"], i, token, state.phase)
            if i % 7 == 0:
                tmp = Prefix(grammar)
                for w in seq[:i]:
                    tmp.append(w)
                saved_states.append((tmp, remaining))
                for r in range(14):
                    assert set(original.allowed_ids(state, r)) == set(new.allowed_ids(state, r))
                    opportunities["deadline_checks"] += 1
            # Leave the known atoms and header out of the draft audit.
            if state.phase in ("second", "image", "edge"):
                lookup = frozenset(legal)
                per_masks.append(lookup)
                phases.append(state.phase)
                supports.append(count)
                for c in (by_phase[state.phase], opportunities, by_target[row["target_id"]]):
                    c["decode_steps"] += 1
                    c["top_k_inactive"] += count <= 50
                    c["one_legal"] += count == 1
                    c["same_previous_support"] += lookup == old
                    c["all_logits"] += len(vocab)
                    c["legal_logits"] += count
                old = lookup
            state.append(token)
        seq = [vocab[w] for w in seq[-len(phases):]]
        for key, counts in ngram_prefix(seq, phases, per_masks).items():
            outcomes[key].update(counts)

    def clock_variant(method):
        t = perf_counter()
        for rep in range(12):
            for s, r in saved_states:
                method(s, r if rep < 9 else rep-8)
        took = perf_counter()-t
        return took

    timings = {"c2_lru": [], "count_factor": []}
    for i in range(6):
        second = Masks(grammar)
        pairs = [("c2_lru", second.allowed_ids), ("count_factor", CountFactored(second).allowed_ids)]
        for name, cb in pairs[::(-1 if i%2 else 1)]:
            # Timing cold independent small corpus. C2 retains its state interval for warm steps.
            for s, r in saved_states:
                s.mask_interval = None
            timings[name].append(clock_variant(cb))
    results = dict(requests=len(test), targets=len(by_target), masks=opportunities, by_target=by_target, by_phase=by_phase,
                   support_stats=dict(min=min(supports), median=statistics.median(supports), max=max(supports)),
                   cpu_timings_s=timings, replayed_state_count=len(saved_states),
                   ngram={f"{mode}/{k}": dict(counts) for (mode,k),counts in outcomes.items()})
    a.out.write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
