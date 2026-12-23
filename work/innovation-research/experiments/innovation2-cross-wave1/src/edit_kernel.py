"""Pure graph operations used by CPU replay and live generation."""
from collections import Counter
from hashlib import sha256
from heapq import nsmallest
from itertools import combinations
from pathlib import Path
import sys

EXPERIMENTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(EXPERIMENTS / name / 'src') for name in (
    'innovation2-routing-ablation', 'innovation2-routing-diverse-select')]
from pool_selection import structure
from canonical_voltage import canonical

POSITIONS = {'-': -1, 'o': 0, '+': 1}
REVERSE = str.maketrans('-+', '+-')


def edge_key(edge):
    a, b, shift = edge
    return min(edge, (b, a, shift.translate(REVERSE)))


def edges_only(words):
    offset = next(i for i, word in enumerate(words) if word.isdecimal())
    tail = words[offset:]
    edges = [(int(a), int(b), s) for a, b, s in zip(tail[::3], tail[1::3], tail[2::3], strict=True)]
    return words[:offset], edges


def degree(edges):
    return Counter(node for a, b, _ in edges for node in (a, b))


def neighbors(edges, species):
    return Counter((node, species[other]) for a, b, _ in edges for node, other in ((a, b), (b, a)))


def exchange(edges, species, arm, seed):
    """Yield two-edge replacements in deterministic order, without changing the graph-size budget."""
    counts = Counter(map(edge_key, edges))
    for i, j in combinations(range(len(edges)), 2):
        a, b, u = edges[i]
        c, d, v = edges[j]
        if arm == 'voltage':
            if (a, b) == (c, d) or u == v:
                continue
            new = ((a, b, v), (c, d, u))
            cost = sum(abs(POSITIONS[x] - POSITIONS[y]) for x, y in zip(u, v, strict=True))
        else:
            if len({a, b, c, d}) < 4 or (arm == 'typed' and
                    (species[a] != species[c] or species[b] != species[d])):
                continue
            new = ((a, d, u), (c, b, v))
            cost = (species[a] != species[c]) + sum(POSITIONS[x] != POSITIONS[y] for x, y in zip(u, v, strict=True))
        newkeys = tuple(map(edge_key, new))
        removed = Counter((edge_key(edges[i]), edge_key(edges[j])))
        if newkeys[0] == newkeys[1] or Counter(newkeys) == removed:
            continue
        if any(counts[k] > removed[k] for k in newkeys) or any(x == y and s == 'ooo' for x,y,s in new):
            continue
        tie = sha256(f'{seed}:{i}:{j}:{new!r}'.encode()).digest()
        yield (cost, tie), i, j, new


def summarize(rows):
    signatures = []
    for row in rows:
        key, components, rank = structure(row['slices'].split())
        good = row['native_parse'] and components == 1 and rank == 3
        signatures.append((canonical(key) if good else None,
                           good))
    return signatures


def choose_source(records, selected):
    """Choose a replaceable lane using only the six proposals and the fixed selector."""
    if any(not records[i][1] for i in selected):
        return None  # Isolate diversity from the failure-only experiment.
    keys = [records[i][0] for i in selected]
    for position in range(len(selected)-1, -1, -1):
        if keys.count(keys[position]) > 1:
            return selected[position]
    return None


def legal_edits(row, arm, species, forced, known, grammar, masks, c2_check, bounded=False):
    head, edges = edges_only(row['slices'].split())
    candidates = []
    seen = set()
    possibilities = exchange(edges, species, arm, row['sampling_seed'])
    ranking = nsmallest(96, possibilities) if bounded else sorted(possibilities)[:96]
    inspected = 0
    for _, i, j, new in ranking:
        inspected += 1
        revised = edges.copy()
        revised[i], revised[j] = new
        assert degree(edges) == degree(revised)
        if arm == 'typed':
            assert neighbors(edges, species) == neighbors(revised, species)
        revised.sort(key=lambda edge: edge[0] != 0)
        words = head + [str(token) for edge in revised for token in edge]
        if not c2_check(words, forced, grammar, masks):
            continue
        key, components, rank = structure(words)
        if components != 1 or rank != 3:
            continue
        signature = canonical(key)
        if signature in known or signature in seen:
            continue
        seen.add(signature)
        candidates.append(dict(text=' '.join(words), removed=[edges[i],edges[j]], added=new,
                               role_degrees_preserved=neighbors(edges,species)==neighbors(revised,species),
                               edits=2, token_count=len(words)))
        if len(candidates) == 3:
            break
    return candidates, inspected


