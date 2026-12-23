"""Compare incremental action state with an independent graph rebuild."""
from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import Path
from random import Random

from action_residual import OnlineGraph, add, sub


def determinant(u, v, w):
    return (u[0]*(v[1]*w[2]-v[2]*w[1])-u[1]*(v[0]*w[2]-v[2]*w[0])
            +u[2]*(v[0]*w[1]-v[1]*w[0]))


def recompute(n, edges):
    adjacency = [[] for _ in range(n)]
    degrees = [0]*n
    for a, b, shift in edges:
        adjacency[a].append((b, shift))
        adjacency[b].append((a, tuple(-x for x in shift)))
        degrees[a] += 1
        degrees[b] += 1
    potential = {}
    components = {}
    count = 0
    for a in range(n):
        if a in potential:
            continue
        potential[a] = (0,0,0)
        components[a] = a
        count += 1
        visit = [a]
        while visit:
            u = visit.pop()
            for v, w in adjacency[u]:
                if v not in potential:
                    potential[v] = add(potential[u], w)
                    components[v] = a
                    visit.append(v)
    cycles = [sub(add(potential[a], w), potential[b]) for a, b, w in edges]
    rows = [w for w in cycles if any(w)]
    rank = 0
    if rows:
        rank = 1
        p = rows[0]
        q = next((q for q in rows if any(p[i]*q[j]!=p[j]*q[i]
                                          for i, j in combinations(range(3), 2))), None)
        if q is not None:
            rank = 3 if any(determinant(p,q,r) for r in rows) else 2
    return count, rank, degrees, components, potential


def state(graph, a, b, w):
    ra, xa = graph.lookup(a)
    rb, xb = graph.lookup(b)
    return int(ra != rb), int(ra == rb and graph.independent(sub(add(xa,w),xb)))


def main():
    ap = ArgumentParser()
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    rand = Random(282031)
    count = 0
    for _ in range(200):
        n = rand.randint(1,20)
        graph = OnlineGraph(n)
        perm = list(range(n))
        rand.shuffle(perm)
        gauge = [tuple(rand.randint(-3,3) for _ in range(3)) for _ in range(n)]
        transformed = OnlineGraph(n)
        edges = []
        for _ in range(48):
            a, b = rand.randrange(n), rand.randrange(n)
            w = tuple(rand.randint(-1,1) for _ in range(3))
            z = add(w,sub(gauge[a],gauge[b]))
            joined_before, rank_before, *_ = recompute(n, edges)
            edges.append((a,b,w))
            joined, rank, degrees, *_ = recompute(n, edges)
            truth = (joined_before-joined, rank-rank_before)
            assert state(graph,a,b,w) == state(transformed,perm[a],perm[b],z) == truth
            graph.add_edge(a,b,w)
            transformed.add_edge(perm[a],perm[b],z)
            assert n-graph.joins == n-transformed.joins == joined
            assert graph.rank == transformed.rank == rank
            assert graph.degree == degrees == [transformed.degree[perm[i]] for i in range(n)]
            count += 1
    args.out.write_text(json.dumps(dict(seed=282031, graphs=200, updates=count,
                                      invariants=["component count","cycle-shift rank","degree","action effects"]),
                                   indent=2)+"\n")


if __name__ == "__main__":
    main()
