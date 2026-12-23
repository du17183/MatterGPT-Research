"""Test a word-sized C2 state and split lossless event output against frozen C2."""
import ctypes as ct
import csv
import json
import random
from functools import lru_cache
from pathlib import Path
from time import perf_counter

from collections import Counter
from codecs153 import C2, TOKENS, WINDOW
from core166 import training_rows
from mask30 import Masks, Prefix
from formal173 import Abstract
from refinement173 import ProjectedMasks, projection, projected_transition

ROOT = Path(__file__).resolve().parents[1]
PHASES = {"atoms": 1, "edge": 2, "second": 3, "image": 4, "ended": 5}

def compact(state):
    code = PHASES.get(state.phase, 0)
    u = state.u if state.phase in ("second", "image") else 31
    v = state.v if state.phase == "image" else 31
    return state.coverage_bits | (state.n << 20) | (u << 25) | (v << 30) | (code << 35)

def compact_step(code, word):
    """Update support state and emit the original edge, without canonicalizing labels."""
    phase = (code >> 35) & 7
    if word == "<":
        return (code & ((1 << 35) - 1)) | (5 << 35), None
    if phase == 1 and word in C2.elements:
        return code + (1 << 20), None
    if phase in (1, 2):
        return (code & ((1 << 25) - 1)) | (int(word) << 25) | (31 << 30) | (3 << 35), None
    if phase == 3:
        return (code & ((1 << 30) - 1)) | (int(word) << 30) | (4 << 35), None
    if phase == 4:
        u, v = (code >> 25) & 31, (code >> 30) & 31
        return ((code & ((1 << 25) - 1)) | (1 << u) | (1 << v)
                | (31 << 25) | (31 << 30) | (2 << 35)), (u, v, word)
    raise ValueError("Unsupported compact transition")

def array(values):
    return (ct.c_int * len(values))(*values)

def kernel():
    lib = ct.CDLL(str(ROOT / "raw/c2_bridge.so"))
    lib.mask_words.argtypes = [ct.c_uint64, ct.c_int, ct.POINTER(ct.c_uint32)]
    lib.mask_init.argtypes = [ct.POINTER(ct.c_int), ct.c_int, ct.POINTER(ct.c_int),
                             ct.c_int, ct.POINTER(ct.c_int), ct.c_int]
    native = Masks(C2)
    lib.mask_init(array(native.atom_ids), len(native.atom_ids), array(native.edge_ids),
                  len(native.edge_ids), array(native.index_ids), native.eos)
    out = (ct.c_uint32 * 6)()
    def execute(code, remaining):
        lib.mask_words(code, remaining, out)
        return int.from_bytes(bytes(out), "little")
    return execute

def bits(ids):
    return sum(1 << i for i in ids)

def node_equivalent(sequence, rng):
    """Permute completed edge events and transform all images with a signed basis permutation."""
    prefix = Prefix(C2)
    header, edges = [], []
    tail = []
    for t in sequence:
        word = TOKENS[t]
        if word == "<":
            tail.append(t)
        elif prefix.phase in ("atoms", "edge") and word.isdigit():
            edges.append([word])
        elif prefix.phase in ("second", "image"):
            edges[-1].append(word)
        else:
            header.append(t)
        prefix.append(word)
    if any(len(e) != 3 for e in edges):
        return None
    axes = rng.sample(range(3), 3)
    invert = rng.getrandbits(3)
    flip = str.maketrans("-+", "+-")
    rng.shuffle(edges)
    for i in range(len(edges)):
        u, v, label = edges[i]
        edges[i] = [u, v, "".join(label[j].translate(flip) if invert & (1 << k) else label[j]
                                  for k, j in enumerate(axes))]
    if any(w not in C2.stoi for e in edges for w in e):
        return None
    return header + [C2.stoi[w] for e in edges for w in e] + tail

def compare(rows, simd, exhaustive):
    native, projected = Masks(C2), ProjectedMasks(C2)
    count = Counter()
    for row in rows:
        prefix = Prefix(C2)
        state_word = None
        for i, token in enumerate(row["tokens"]):
            word, remaining = TOKENS[token], WINDOW-i
            base = native.allowed_ids(prefix, remaining)
            assert base == projected.allowed_ids(prefix, remaining), (row["id"], i)
            assert token in base, (row["id"], i, word)
            visible = Abstract.of(prefix)
            if prefix.phase in PHASES:
                value = compact(prefix)
                count["simd_states"] += 1
                assert state_word is None or state_word == value, (row["id"], i)
                assert simd(value, remaining) == bits(base), (row["id"], i, prefix.phase)
                state_word, event = compact_step(value, word)
                if event:
                    assert event == (prefix.u, prefix.v, word)
                    count["events"] += 1
                    count["self_edges"] += event[0] == event[1]
                    count["repeated_pair_events"] += event[:2] in previous
                    previous.add(event[:2])
            else:
                previous = set()
            if exhaustive and prefix.phase != "ended":
                for next_id in base:
                    nxt = TOKENS[next_id]
                    assert projected_transition(projection(visible), nxt) == projection(visible.step(nxt))
                    if prefix.phase in PHASES:
                        a, event = compact_step(compact(prefix), nxt)
                        s = visible.step(nxt)
                        assert (a >> 35) == PHASES[s.phase]
                        if s.phase != "ended":
                            assert a & ((1 << 25) - 1) == s.c | (s.n << 20)
                            if s.phase in ("second", "image"):
                                assert (a >> 25) & 31 == s.u
                            if s.phase == "image":
                                assert (a >> 30) & 31 == s.v
                            if event:
                                assert event == (prefix.u, prefix.v, nxt)
                    count["successors"] += 1
            prefix.append(word)
            count["prefixes"] += 1
    return dict(count)

def time_rows(rows, simd, name):
    for repetition in range(9):
        arms = ["B0", "B1", "B2", "B3", "B4", "B5"]
        random.Random(36300 + repetition).shuffle(arms)
        for arm in arms:
            native = Masks(C2)
            projected = ProjectedMasks(C2, capacity=0)
            plain = Masks(C2, capacity=0)
            @lru_cache(maxsize=8192)
            def precached(key, budget):
                return bits(t for cut, ids in plain.cutoffs(key) if cut <= budget for t in ids)
            fast = lru_cache(maxsize=8192)(simd) if arm == "B5" else simd
            start = perf_counter()
            caps = Counter()
            for row in rows:
                prefix = Prefix(C2)
                packed = None
                for i, token in enumerate(row["tokens"]):
                    word, budget = TOKENS[token], WINDOW-i
                    if arm == "B0" or prefix.phase == "header":
                        answer = bits(native.allowed_ids(prefix, budget))
                    elif arm == "B1":
                        answer = bits(projected.allowed_ids(prefix, budget))
                    elif arm == "B3":
                        answer = precached(plain.keys(prefix), budget)
                    else:
                        packed = compact(prefix) if packed is None or arm == "B2" else packed
                        answer = fast(packed, budget)
                        if arm != "B2":
                            packed, emitted = compact_step(packed, word)
                            caps["events"] += emitted is not None
                    if not (answer >> token) & 1:
                        raise ValueError((arm, row["id"], i))
                    prefix.append(word)
                    caps["positions"] += 1
            seconds = perf_counter() - start
            yield dict(panel=name, repeat=repetition, arm=arm, elapsed_s=seconds,
                       count=caps["positions"], event_count=caps["events"],
                       cache_hits=(fast.cache_info().hits if arm == "B5" else
                                   precached.cache_info().hits if arm == "B3" else native.hits))

def main():
    _, validation = training_rows()
    old = validation[192:384]
    rng = random.Random(363370)
    new = []
    for row in validation[384:512]:
        variant = node_equivalent(row["tokens"], rng)
        if variant is not None:
            prefix = Prefix(C2)
            m = Masks(C2)
            for i, token in enumerate(variant):
                if token not in m.allowed_ids(prefix, WINDOW-i):
                    break
                prefix.append(TOKENS[token])
            else:
                new.append(dict(id=row["id"], tokens=variant))
    simd = kernel()
    a, b = compare(old, simd, True), compare(new, simd, True)
    assert a["prefixes"] == 26299 and a["successors"] == 591918
    note = dict(old=a, new=b, original_groups=len(old), new_groups=len(new),
                transformed_rows_excluded=128-len(new), seed=363370,
                evaluation="C2 support, output events and transition replay. No real model/geometry in timing.")
    (ROOT/"raw/c2_correctness.json").write_text(json.dumps(note, indent=2))
    result = list(time_rows(old, simd, "F03")) + list(time_rows(new, simd, "transformed"))
    with (ROOT/"P370_C2_Runtime_Results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)

if __name__ == "__main__":
    main()
