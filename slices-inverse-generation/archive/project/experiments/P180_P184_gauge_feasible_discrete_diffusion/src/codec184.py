"""Pure integer representation for the fixed atom, finite event-slot domain."""
from collections import Counter
from pathlib import Path
import csv
import gzip
import hashlib
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "P174_P179_periodic_gain_graph_diffusion"
P180 = ROOT / "P180_fixed_and_expanded_representatives"
ROWS = OLD / "data/Certified_Gain_Graphs.jsonl.gz"
ZERO = (0, 0, 0)
NULL = -1
MASK = -2


def write_csv(path, rows):
    if not rows:
        raise ValueError("explicit status required for empty CSV")
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def sha(path):
    check = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            check.update(block)
    return check.hexdigest()


def read_rows():
    with gzip.open(ROWS, "rt") as source:
        yield from map(json.loads, source)


def edges(row, key="native_edges"):
    return tuple((u, v, tuple(t)) for u, v, t in row[key])


def signed(rows):
    return tuple(sorted((u, v, t) if u <= v else (v, u, tuple(-x for x in t)) for u, v, t in rows))


def switch(rows, phi):
    return tuple((u, v, tuple(t[i] + phi[u][i] - phi[v][i] for i in range(3))) for u, v, t in rows)


def expanded(n, rows):
    """Forest on complete input only. Never called on partially masked tensors."""
    adjacency = [[] for _ in range(n)]
    for u, v, t in rows:
        if u != v:
            adjacency[u].append((v, t))
            adjacency[v].append((u, tuple(-x for x in t)))
    phi = [None] * n
    for root in range(n):
        if phi[root] is not None:
            continue
        phi[root] = ZERO
        queue = [root]
        for u in queue:
            for v, t in adjacency[u]:
                if phi[v] is None:
                    phi[v] = tuple(phi[u][i] + t[i] for i in range(3))
                    queue.append(v)
    return switch(rows, phi), tuple(phi)


def padded(rows, nslots):
    if len(rows) > nslots:
        raise ValueError("event capacity exceeded")
    return tuple(rows) + (None,) * (nslots - len(rows))


def support(n, rows, bound):
    if len(rows) != len(set(rows)):
        raise ValueError("duplicate signed triples outside registered domain")
    if any(not (0 <= u <= v < n and max(map(abs, t)) <= bound) for u, v, t in rows):
        raise ValueError("outside slot domain")
    if tuple(sorted(rows)) != rows:
        raise ValueError("unstable order")


def replay_path(rows, nslots):
    x = padded(rows, nslots)
    yt = [MASK] * nslots
    for lo in range(0, nslots, 8):
        for i in range(lo, min(lo + 8, nslots)):
            assert yt[i] == MASK
            yt[i] = x[i]
    assert tuple(yt) == x


def audit():
    corpus = list(read_rows())
    trust = (OLD / "SHA256SUMS").read_text().splitlines()
    assert sha(ROWS) == next(line.split()[0] for line in trust if line.split()[-1] == "data/Certified_Gain_Graphs.jsonl.gz")
    assert len(corpus) == 24324
    max_nodes = max(len(r["atoms"]) for r in corpus)
    slots = max(len(r["native_edges"]) for r in corpus)
    elements = sorted({a for r in corpus for a in r["atoms"]})
    ix = {s: i + 1 for i, s in enumerate(elements)}
    # Spread shape is bounded by the maximum certified graph for each node count.
    # One static global tensor preserves every graph, including all absent slots.
    nodes = np.zeros((len(corpus), max_nodes), dtype=np.int16)
    raw = np.full((len(corpus), slots, 5), NULL, dtype=np.int16)
    wide = raw.copy()
    report, manifests, label_stats = [], [], Counter()
    composition_folds, cif_folds = {}, {}
    marked = Counter()
    for i, r in enumerate(corpus):
        atom = r["atoms"]
        n = len(atom)
        a = edges(r)
        assert a == signed(edges(r, "raw_edges")) and len(a) == len(r["raw_edges"])
        b, phi = expanded(n, a)
        support(n, a, 1)
        support(n, b, n)
        assert switch(b, [tuple(-x for x in q) for q in phi]) == a
        replay_path(a, slots)
        replay_path(b, slots)
        marked[r["split"]] += 1
        assert composition_folds.setdefault(r["composition"], r["split"]) == r["split"]
        assert cif_folds.setdefault(r["CIF_sha"], r["split"]) == r["split"]
        nodes[i,:n] = [ix[s] for s in atom]
        for arr, graph in ((raw, a), (wide, b)):
            if graph:
                arr[i,:len(graph)] = [(u,v,*t) for u,v,t in graph]
        largest = max((max(map(abs,t)) for _,_,t in b), default=0)
        label_stats[n, largest] += 1
        report.append(dict(id=r["id"], split=r["split"], n=n, edges=len(a), raw_cover=True,
                           expanded_cover=True, expanded_max=largest, rank=len(r["SNF"])))
        manifests.append(dict(row=i, id=r["id"], fold=r["split"], composition=r["composition"],
                              CIF_sha=r["CIF_sha"], token_sha=r["source_seq_sha"], tuple_sha=r["tuple_sha"]))
    assert marked == {"Train":19508,"Validation":2368,"Calibration":2448}
    assert len({r["id"] for r in corpus}) == len(corpus)
    write_csv(P180 / "P180_Reverse_Support_Tests.csv", report)
    write_csv(P180 / "P180_Label_Range_Statistics.csv", [dict(nodes=n, expanded_max=g, graphs=count) for (n,g),count in sorted(label_stats.items())])
    write_csv(ROOT / "data" / "split_manifest.csv", manifests)
    np.savez_compressed(ROOT / "data" / "graphs.npz", nodes=nodes, raw=raw, wide=wide)
    fold_ix = {}
    for split in ("Train", "Validation", "Calibration"):
        fold_ix[split] = [i for i,r in enumerate(corpus) if r["split"] == split]
    dump(ROOT / "data" / "domain.json", dict(counts=marked, nodes=max_nodes, slots=slots, observed_bound=max(g for n,g in label_stats),
         theoretical_bound=max_nodes, elements=elements, data_sha=sha(ROWS), tensor_sha=sha(ROOT / "data" / "graphs.npz"), indices=fold_ix))


if __name__ == "__main__":
    audit()
