"""Single-edge edit representation and the unchanged SLICES/C2 gates."""
from collections import Counter
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from random import Random
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPS = ROOT.parent
REF = ROOT.parents[3] / "slices-inverse-generation"
ARCHIVE = ROOT.parents[1] / "archive/project/experiments"
sys.path[:0] = [str(EXPS / name / "src") for name in (
    "innovation2-routing-ablation", "innovation2-routing-diverse-select", "innovation2-wave8")]
sys.path.insert(0, str(REF / "local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src"))
from canonical_voltage import canonical
if "constraints" not in sys.modules:
    from check_c2 import Grammar, Masks, Prefix, snapshot
else:
    sys.path.insert(0, str(ARCHIVE / "P30_constrained_curriculum/src"))
    from constraints import Grammar
    from mask30 import Masks, Prefix
    snapshot = EXPS / "innovation2-wave8/config/c2-snapshot.json"
from pool_selection import structure
from rosters import key

STOI = json.loads(snapshot.read_bytes())["stoi"]
ITOS = {v: k for k, v in STOI.items()}
G = Grammar(STOI)
MASKS = Masks(G)
SHIFT = tuple("".join(w) for w in product("-o+", repeat=3))
NEGATE = str.maketrans("-+", "+-")
MAX_N = 20
SYSTEMS = ("triclinic", "monoclinic", "orthorhombic", "tetragonal", "trigonal", "hexagonal", "cubic")


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def reverse(shift):
    return shift.translate(NEGATE)


def orient(a, b, shift):
    return min((a, b, SHIFT.index(shift)), (b, a, SHIFT.index(reverse(shift))))


@dataclass(frozen=True)
class Graph:
    header: tuple
    nodes: tuple
    edges: tuple

    @classmethod
    def parse(cls, text):
        words = text.split()
        start = next(i for i, word in enumerate(words) if word.isdecimal())
        first = next(i for i, word in enumerate(words[:start]) if word[0].isupper() and len(word) <= 2)
        tail = words[start:]
        nodes = tuple(words[first:start])
        if len(tail) % 3 or not nodes or len(nodes) > MAX_N:
            raise ValueError("bad SLICES graph size")
        edges = tuple((int(a), int(b), SHIFT.index(w)) for a, b, w in zip(tail[::3], tail[1::3], tail[2::3], strict=True))
        if any(not (0 <= min(e[:2]) <= max(e[:2]) < len(nodes)) for e in edges):
            raise ValueError("invalid edge endpoint")
        return cls(tuple(words[:first]), nodes, edges)

    def edit(self, pos, edge):
        return Graph(self.header, self.nodes, (*self.edges[:pos], tuple(edge), *self.edges[pos+1:]))

    def slices(self):
        return " ".join((*self.header, *self.nodes, *(v for a,b,t in self.edges for v in (str(a),str(b),SHIFT[t]))))

    def shape(self):
        return structure(self.slices().split())

    def quotient(self):
        indexed, components, rank = self.shape()
        if components == 0:
            raise ValueError("invalid periodic multigraph")
        return canonical((self.nodes, indexed[1]))

    def normalized_edge(self, pos):
        a,b,t = self.edges[pos]
        return orient(a,b,SHIFT[t])


def c2(text, forced_initial=False):
    words = text.split()
    if not words or len(words) > 414:
        return False
    force = next((i for i,w in enumerate(words) if w.isdecimal()), len(words)) if forced_initial else -1
    if forced_initial and (force >= len(words) or words[force] != "0"):
        return False
    state = Prefix(G)
    for i, word in enumerate((*words, "<")):
        if i > force and STOI.get(word, -1) not in MASKS.allowed_ids(state, 415-i):
            return False
        state.append(word)
    return state.phase == "ended"


_NATIVE = None


def native(text):
    global _NATIVE
    if _NATIVE is None:
        from slices.core import SLICES
        _NATIVE = SLICES(relax_model="none")
    return bool(_NATIVE.check_SLICES(text, dupli_check=False, graph_rank_check=True))


def deploy_edge(graph, pos, edge):
    """Keep serialization stable, including the frozen prompted first source 0."""
    change = graph.edit(pos, edge)
    text = change.slices()
    return change if c2(text, forced_initial=True) and native(text) else None


def position(graph, seed):
    return Random(seed).randrange(1, len(graph.edges))


def allowed_edge(a,b,t):
    return a != b or (t != SHIFT.index("ooo") and t <= SHIFT.index(reverse(SHIFT[t])))


def alternate(graph, pos):
    """One-step neighbours preserve a full multigraph tuple and the site list."""
    a,b,t = graph.normalized_edge(pos)
    occupied = Counter(graph.normalized_edge(i) for i in range(len(graph.edges)) if i != pos)
    w = SHIFT[t]
    candidates = set()
    for i in range(3):
        for char in "-o+":
            if abs("-o+".index(char)-"-o+".index(w[i])) == 1:
                candidates.add(orient(a,b,w[:i]+char+w[i+1:]))
    for i in range(len(graph.nodes)):
        if i != a and graph.nodes[i] == graph.nodes[a]:
            candidates.add(orient(i,b,w))
        if i != b and graph.nodes[i] == graph.nodes[b]:
            candidates.add(orient(a,i,w))
    return sorted(edge for edge in candidates if edge != (a,b,t) and edge not in occupied and allowed_edge(*edge))


def features(graph, pos, energy, phase, task, observed=None):
    visible = [graph.normalized_edge(i) for i in range(len(graph.edges)) if i != pos]
    # Sort visible edges only. Target and original edge position do not influence their order.
    edges = [(a+1,b+1,t+1) for a,b,t in sorted(visible)]
    edges += [(0,0,0) if observed is None else (observed[0]+1,observed[1]+1,observed[2]+1)]
    return ([STOI[s]+1 for s in graph.nodes], edges, float(energy), SYSTEMS.index(phase), int(task))


def proposal_score(predicted, data):
    return {"edge": predicted == data, "endpoints": tuple(predicted[:2]) == tuple(data[:2]), "translation": predicted[2] == data[2]}
