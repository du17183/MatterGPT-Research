"""Incremental selection with the frozen D4 ordering and a reveal-only state."""
from bisect import insort
from dataclasses import dataclass, field
from itertools import combinations
from time import perf_counter

from select111 import take as frozen_take

SLOTS=3

def greedy_classes(indices, matched):
    classes={}
    reps=[]
    for i in indices:
        cl=next((j for j,k in enumerate(reps) if matched(i,k)),None)
        if cl is None:
            cl=len(reps)
            reps.append(i)
        classes[i]=cl
    return classes

def d4_ref(rows, distances, seed=0, target=""):
    orders=sorted(rows)
    if not orders:
        return ()
    data=[rows[i] for i in orders]
    d=[[distances[i,j] for j in orders] for i in orders]
    choices,_=frozen_take(data,d,"D4",min(SLOTS,len(rows)),seed,target)
    return tuple(orders[j] for j in choices)

def rank(row, index):
    return (not row["valid"],row["score"] is None,-(row["score"] or 0),index)

def admitted(row):
    return bool(row["valid"] and row["score"] is not None and row["fingerprint"] and row["P0_error"]<=.35)

@dataclass
class State:
    """Only completed structure data and relations; public tokens live separately."""
    rows: dict = field(default_factory=dict)
    distance: dict = field(default_factory=dict)
    matched: dict = field(default_factory=dict)
    ranked: list = field(default_factory=list)
    good: list = field(default_factory=list)

    def reveal(self, i, row, new_relations):
        if i in self.rows:
            raise ValueError(f"repeated reveal {i}")
        if new_relations.keys()!=self.rows.keys():
            raise ValueError("Only and all completed endpoints may be compared")
        self.rows[i]=row
        self.distance[i,i]=0.
        self.matched[i,i]=bool(row["valid"])
        for j,(d,eq) in new_relations.items():
            self.distance[i,j]=self.distance[j,i]=d
            self.matched[i,j]=self.matched[j,i]=eq
        order=rank(row,i)
        insort(self.ranked,order)
        if admitted(row):
            insort(self.good,order)

    def classes(self):
        return greedy_classes((i for i in sorted(self.rows) if self.rows[i]["valid"]),
                              lambda a,b:self.matched[a,b])

    def select(self):
        if not self.ranked:
            return ()
        ordered=[r[-1] for r in self.ranked]
        good=[r[-1] for r in self.good]
        result=good[:1]
        while len(result)<min(SLOTS,len(ordered)):
            options=[i for i in good if i not in result]
            if options:
                best=max(options,key=lambda i:(min(self.distance[i,j] for j in result),self.rows[i]["score"],-i))
            else:
                best=next(i for i in ordered if i not in result)
            result.append(best)
        return tuple(result)

    def metrics(self, selected=None):
        slots=tuple(self.select() if selected is None else selected)
        if any(i not in self.rows for i in slots):
            raise ValueError("Evaluation of unrevealed candidate")
        c=self.classes()
        rec=[self.rows[i] for i in slots]
        good=[i for i in slots if self.rows[i]["valid"]]
        return dict(selected=list(slots), valid=len(good), unique=len({c[i] for i in good}),
                    joint=sum(r["joint"] for r in rec),eform=sum(r["eform_hit"] for r in rec),
                    gap=sum(r["gap_hit"] for r in rec),
                    geom=sum(self.distance[a,b] for a,b in combinations(slots,2))/3,
                    p0=sum(r["score"] or 0 for r in rec)/SLOTS,
                    eform_mae=(sum(r["eform_error"] for r in rec if r.get("eform_error") is not None)/
                               len([r for r in rec if r.get("eform_error") is not None]) if any(
                                   r.get("eform_error") is not None for r in rec) else None))

class HistoricalEvaluator:
    """Sealed endpoint store. The policy receives only Public candidates and State."""
    def __init__(self, pool):
        self.pool=pool

    def reveal(self, index, state):
        pool=self.pool
        row=pool["outcomes"][index]
        outcome={k:row[k] for k in ("valid","score","P0_error","fingerprint","eform_hit","gap_hit","joint")}
        if row["eform"] is not None:
            outcome["eform_error"]=abs(row["eform"]-pool["target_eform"])
        match_s=0.
        actual={}
        for j,r in state.rows.items():
            pair=pool["pair_known"][index][j]
            actual[j]=(pool["distance"][index][j],pair[0])
            match_s+=pair[1]
        state.reveal(index,outcome,actual)
        return match_s

    def state_for(self, indices):
        state=State()
        for i in sorted(indices):
            self.reveal(i,state)
        return state
