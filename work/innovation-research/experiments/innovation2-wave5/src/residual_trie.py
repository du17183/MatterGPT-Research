"""Conditional sampling over finite excluded token paths."""
from dataclasses import dataclass, field
from itertools import permutations, product
import math
from collections import Counter


@dataclass
class Node:
    terminal: bool = False
    blocked: float = 0.
    children: dict = field(default_factory=dict)

    def insert(self, tokens, probabilities):
        if not tokens or len(tokens) != len(probabilities):
            raise ValueError("A path needs one base probability per token")
        if any(not 0. < p <= 1. for p in probabilities):
            raise ValueError("Excluded path is outside the base support")
        node, trail = self, [self]
        for token, probability in zip(tokens, probabilities, strict=True):
            if node.terminal:
                raise ValueError("A terminal path cannot be a prefix")
            if token not in node.children:
                node.children[token] = (probability, Node())
            previous, node = node.children[token]
            if not math.isclose(previous, probability, rel_tol=3e-4, abs_tol=3e-6):
                raise ValueError(f"Frozen-model probability drift at token {token}: {previous} vs {probability}")
            trail.append(node)
        if node.children:
            raise ValueError("Existing path extends excluded terminal")
        if node.terminal:
            return False
        node.terminal, node.blocked = True, 1.
        for node in reversed(trail[:-1]):
            node.blocked = min(1., math.fsum(p*child.blocked for p, child in node.children.values()))
        return True

    def factors(self):
        return {token: (0. if 1-child.blocked < 2e-9 else 1-child.blocked)
                for token, (_, child) in self.children.items()
                if child.blocked > 0.}

    def step(self, token):
        pair = self.children.get(token)
        return None if pair is None else pair[1]


SIGN_AXES = tuple(product(permutations(range(3)), product((-1, 1), repeat=3)))
VALUES = {"-":-1,"o":0,"+":1}
LETTERS = "-o+"


def parse(words):
    i = next((i for i, t in enumerate(words) if t.isdecimal()), len(words))
    tail = words[i:]
    if not tail or len(tail)%3:
        return tuple(words), ()
    try:
        edges = tuple((int(tail[k]), int(tail[k+1]), tuple(VALUES[x] for x in tail[k+2]))
                      for k in range(0, len(tail), 3))
    except (KeyError, ValueError):
        return tuple(words), ()
    return tuple(words[:i]), edges


def orient(a, b, image):
    flip = tuple(-x for x in image)
    if a > b:
        return b, a, flip
    return a, b, min(image,flip) if a==b else image


def image_transform(w, matrix):
    axis, sign = matrix
    return tuple(w[i]*s for i,s in zip(axis,sign,strict=True))


def graph_key(words, method):
    if method == "token":
        return tuple(words)
    header, edges = parse(words)
    if not edges:
        return tuple(words)
    if method == "incidence":
        return header, tuple(sorted(Counter((min(a,b),max(a,b)) for a,b,_ in edges).items()))
    if method == "axes":
        edge_key = min(tuple(sorted(orient(a,b,image_transform(w,m)) for a,b,w in edges)) for m in SIGN_AXES)
    else:
        edge_key = tuple(sorted(orient(a,b,w) for a,b,w in edges))
    return header, edge_key


def variants(words, limit):
    """Bounded witnesses obtained by reordering tail edge events."""
    prefix, edges = parse(words)
    if len(edges)<2 or not limit:
        return ()
    emitted=[]
    for order in permutations(edges[-3:]):
        graph = (*edges[:-len(order)],*order)
        text = tuple(prefix)+tuple(t for a,b,w in graph for t in
                                   (str(a),str(b),"".join(LETTERS[x+1] for x in w)))
        if text != tuple(words) and text not in emitted:
            emitted.append(text)
            if len(emitted)==limit:
                break
    return tuple(emitted)
