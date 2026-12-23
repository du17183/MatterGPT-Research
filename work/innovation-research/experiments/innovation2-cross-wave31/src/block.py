"""Graph cohorts and multi-token couplings of six frozen decoder streams."""
from collections import Counter
from itertools import combinations

import numpy as np

POINTS = (32, 56, 80, 104)
SIGNALS = {
    "indexed": ("edges", .60, 1),
    "indexed_high": ("edges", .80, 1),
    "indexed_persistent": ("edges", .55, 2),
    "quotient": ("quotient", .65, 1),
    "quotient_high": ("quotient", .85, 1),
    "quotient_persistent": ("quotient", .60, 2),
    "typed": ("typed", .80, 1),
    "typed_persistent": ("typed", .75, 2),
    "translated": ("translated", .66, 1),
    "translated_persistent": ("translated", .60, 2),
}
DESIGNS = ("lattice08", "latin16", "lattice24", "latin24", "walsh24")
INVERSE = str.maketrans("+-", "-+")


def describe(words, n, translated_key=False):
    """Use completed edge triples only. Gauge offsets come from a deterministic forest."""
    start = next((i for i, w in enumerate(words) if w.isdecimal()), len(words))
    species = words[start-n:start]
    graph = words[start:]
    graph = graph[:len(graph)//3*3]
    rows = []
    for x, y, z in zip(graph[::3], graph[1::3], graph[2::3], strict=True):
        if len(z) != 3 or any(c not in '+-o' for c in z):
            continue
        u, v = int(x), int(y)
        rows.append(min((u, v, z), (v, u, z.translate(INVERSE))))
    edges = Counter(rows)
    quotient = Counter((u, v) for u, v, z in rows)
    typed = Counter((tuple(sorted((species[u], species[v]))), z.count('o')) for u,v,z in rows)
    if not translated_key:
        return dict(edges=edges, quotient=quotient, typed=typed)
    offsets = {}
    adj = [[] for _ in range(n)]
    for u, v, z in sorted(edges):
        s = np.fromiter(({'o':0,'+':1,'-':-1}[c] for c in z), dtype=np.int8)
        adj[u].append((v,s))
        adj[v].append((u,-s))
    for root in range(n):
        if root in offsets:
            continue
        offsets[root] = np.zeros(3,dtype=np.int16)
        stack = [root]
        for u in stack:
            for v, shift in adj[u]:
                if v not in offsets:
                    offsets[v] = offsets[u] + shift
                    stack.append(v)
    translated = Counter()
    for u,v,z in rows:
        s = offsets[u] - offsets[v] + np.array([{'o':0,'+':1,'-':-1}[c] for c in z])
        translated[min((u,v,*s),(v,u,*-s))] += 1
    return dict(edges=edges, quotient=quotient, typed=typed, translated=translated)


def similarity(a,b):
    return (a & b).total() / max(1, (a | b).total())


def partition(now, previous, rule):
    metric, threshold, epochs = SIGNALS[rule]
    good = set()
    for a,b in combinations(now,2):
        score = similarity(now[a][metric], now[b][metric])
        evidence = epochs==1 or not previous or (
            a in previous and b in previous and
            similarity(previous[a][metric],previous[b][metric])>=threshold)
        if score >= threshold and evidence:
            good.add((a,b))
    groups = []
    for lane in sorted(now):
        for group in groups:
            if all((member,lane) in good for member in group):
                group.append(lane)
                break
        else:
            groups.append([lane])
    return [group for group in groups if len(group)>1]


def coordinate(tape, group, start, design):
    """Condition on the observed prefix. All random inputs here are future draws."""
    span = int(design[-2:])
    block = tape[group, start:start+span]
    k, width = block.shape
    rank = np.arange(k)[:,None]
    time = np.arange(width)[None,:]
    if design.startswith('latin'):
        # Assign cyclically rotated strata across entire blocks, with lane-specific jitter.
        # The shared shift supplies uniform strata without introducing a phase bias.
        phase = np.floor(k*block[:1]).astype(int)
        jitter = block.copy()
        jitter[0] = (block[0]*k)%1
        return ((rank+time+phase)%k+jitter)/k
    if design.startswith('walsh'):
        # Anchor stays unchanged. Nonanchors follow complementary phase codes across
        # complete edge triples, with no screen-then-resample in the same GPU block.
        offset = np.broadcast_to(rank/k,(k,width)).copy()
        flip = ((rank & (1 << ((time//3)%3)))!=0)
        offset[flip] = (1-offset)[flip]
        # Distinct code phases can collide by design, unlike the Latin treatment.
        return (block[:1] + offset) % 1
    # Edge-phase rotation keeps strata distinct and anchor unchanged throughout.
    sign = np.where((time//3)%2==0,1,-1)
    return (block[:1] + sign*rank/k) % 1
