"""Integer difference constraints and transactional append-only DBM for periodic gains."""
from collections import deque
import ctypes as C
from ctypes.util import find_library
from itertools import product
import re
import numpy as np

INF = 1 << 30


def arcs(rows, axis, radius):
    for i,(u,v,t) in enumerate(rows):
        yield v, u, radius-t[axis], i, "upper"
        yield u, v, radius+t[axis], i, "lower"


def bellman(n, rows, radius=1):
    offsets, scans = [], 0
    for axis in range(3):
        links = tuple(arcs(rows,axis,radius))
        dist = [0]*n
        parent = [None]*n
        for _ in range(n):
            changed = None
            for arc in links:
                u,v,w,*_ = arc
                if dist[u]+w < dist[v]:
                    dist[v] = dist[u]+w
                    parent[v] = arc
                    changed = v
                scans += 1
            if changed is None:
                break
        else:
            node = changed
            for _ in range(n):
                node = parent[node][0]
            ring, here = [], node
            while not ring or here != node:
                arc = parent[here]
                ring.append(arc)
                here = arc[0]
            ring.reverse()
            return None, {"axis":axis,"arcs":ring,"negative_weight":sum(a[2] for a in ring)}, scans
        offsets.append(dist)
    return tuple(zip(*offsets,strict=True)), None, scans


def verify_cycle(rows, cert, radius=1):
    ring = cert["arcs"]
    known = set(arcs(rows,cert["axis"],radius))
    return (all(tuple(a) in known for a in ring) and
            all(a[1] == b[0] for a,b in zip(ring,ring[1:]+ring[:1],strict=True)) and
            sum(a[2] for a in ring)==cert["negative_weight"] < 0)


class DBM:
    """D[axis,a,b] is the sharp upper bound on phi[b] - phi[a]."""
    def __init__(self, n, radius=1):
        self.d = np.full((3,n,n),INF,dtype=np.int64)
        self.d[:,np.arange(n), np.arange(n)] = 0
        self.radius = radius
        self.updates = 0

    def feasible(self, row):
        u,v,t = row
        r = self.radius
        # For one periodic event both upper bounds add a two-arc cycle of 2r.
        # A genuine new negative cycle must use one added arc, not both.
        return all(self.d[k,u,v]+r-tk >= 0 and self.d[k,v,u]+r+tk >= 0
                   for k,tk in enumerate(t))

    def add(self, row):
        if not self.feasible(row):
            return False
        u,v,t = row
        r = self.radius
        for k,tk in enumerate(t):
            d = self.d[k]
            for a,b,w in ((v,u,r-tk),(u,v,r+tk)):
                if w >= d[a,b]:
                    continue
                left = d[:,a,None]
                right = d[None,b,:]
                route = np.where((left==INF)|(right==INF), INF, left+w+right)
                np.minimum(d,route,out=d)
                self.updates += 1
        return True

    def witness(self):
        return tuple(map(tuple,self.d.min(axis=1).T.tolist()))


class OrdinaryIncremental:
    """Generic one-arc all-pairs closure, with transactional copies across axes."""
    def __init__(self,n,radius=1):
        self.state = DBM(n,radius)
        self.radius = radius

    def add(self,row):
        new = self.state.d.copy()
        u,v,t = row
        for axis,tk in enumerate(t):
            d = new[axis]
            for a,b,w in ((v,u,self.radius-tk),(u,v,self.radius+tk)):
                if d[b,a]+w < 0:
                    return False
                left,right = d[:,a,None],d[None,b,:]
                np.minimum(d, np.where((left==INF)|(right==INF),INF,left+w+right),out=d)
        self.state.d = new
        return True


def bounded_enumeration(n, rows, radius=1):
    """Exhaustive normalized potentials. Bound via at most n−1 edges on a simple path."""
    if n > 3:
        raise ValueError("enumeration only for small reference cases")
    links = [[] for _ in range(n)]
    for u,v,_ in rows:
        links[u].append(v)
        links[v].append(u)
    roots, visited = [], set()
    for k in range(n):
        if k in visited:
            continue
        roots.append(k)
        q = deque([k])
        visited.add(k)
        while q:
            for v in links[q.popleft()]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
    free = [i for i in range(n) if i not in roots]
    cols = []
    for axis in range(3):
        mx = max((abs(t[axis])+radius for _,_,t in rows),default=0)*(n-1)
        for values in product(range(-mx,mx+1),repeat=len(free)):
            p = [0]*n
            for i,x in zip(free,values,strict=True):
                p[i] = x
            if all(abs(t[axis]+p[u]-p[v])<=radius for u,v,t in rows):
                cols.append(p)
                break
        else:
            return None
    return tuple(zip(*cols,strict=True))


def smt_witness(n, rows, radius=1):
    """Independent generic Z3 SMT-LIB QF_IDL check + model. No Python bindings needed."""
    api = _z3()
    config = api.Z3_mk_config()
    ctx = api.Z3_mk_context(config)
    api.Z3_del_config(config)
    symbols = [f"g_{k}_{i}" for k in range(3) for i in range(n)]
    smt = ["(set-logic QF_IDL)"] + [f"(declare-fun {s} () Int)" for s in symbols]
    for k in range(3):
        for u,v,t in rows:
            a,b=f"g_{k}_{u}",f"g_{k}_{v}"
            smt.append(f"(assert (<= (- {a} {b}) {_smt_int(radius-t[k])}))")
            smt.append(f"(assert (<= (- {b} {a}) {_smt_int(radius+t[k])}))")
    try:
        reply = api.Z3_eval_smtlib2_string(ctx, ("\n".join(smt)+"\n(check-sat)").encode()).decode().strip()
        if reply == "unsat":
            return None
        if reply != "sat":
            raise RuntimeError(f"Z3 returned {reply!r}")
        response = api.Z3_eval_smtlib2_string(ctx, ("(get-value ("+" ".join(symbols)+"))").encode()).decode()
        vals = {k:int(v.replace("(","").replace(")","").replace(" ",""))
                for k,v in re.findall(r"\((g_\d+_\d+)\s+(-?\d+|\(-\s+\d+\))\)",response)}
        if set(vals)!=set(symbols):
            raise RuntimeError(f"Z3 incomplete model: {response[:200]}")
        return tuple(tuple(vals[f"g_{k}_{i}"] for k in range(3)) for i in range(n))
    finally:
        api.Z3_del_context(ctx)


def _smt_int(i):
    return str(i) if i>=0 else f"(- {-i})"


def _z3():
    if hasattr(_z3,"api"):
        return _z3.api
    path = find_library("z3")
    if not path:
        raise RuntimeError("system Z3 not available")
    api=C.CDLL(path)
    for name,result,types in (
        ("Z3_mk_config",C.c_void_p,[]),("Z3_del_config",None,[C.c_void_p]),
        ("Z3_mk_context",C.c_void_p,[C.c_void_p]),("Z3_del_context",None,[C.c_void_p]),
        ("Z3_eval_smtlib2_string",C.c_char_p,[C.c_void_p,C.c_char_p])):
        fn=getattr(api,name)
        fn.restype=result
        fn.argtypes=types
    _z3.api=api
    return api
