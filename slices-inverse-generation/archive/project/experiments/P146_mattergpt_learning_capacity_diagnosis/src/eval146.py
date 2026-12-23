"""Frozen CPU reconstruction, scoring and D2/D4 integration for P146."""
import os
import sys
from collections import Counter, defaultdict

from p146 import *
import eval141

def prepare(stage):
    q=DATA/stage
    pcs=[]
    for f in sorted(q.glob("*_outputs.json")):
        a=read(f)
        h=read(f.with_name(f.name.replace("_outputs.json","_receipt.json")))
        assert len(a)==h["requests"] and {r["policy"] for r in a}=={h["arm"]}
        assert all(r["checkpoint_sha256"]==h["weight"] for r in a)
        pcs.extend(a)
    assert pcs and len({r["record_id"] for r in pcs})==len(pcs)
    groups=defaultdict(set)
    for r in pcs:groups[r["policy"]].add((r["request_id"],r["tape_sha256"]))
    if stage!="memory":assert len({frozenset(x) for x in groups.values()})==1
    save(q/"generated.json",pcs)
    save(q/"assembly_receipt.json",dict(n=len(pcs),policies={k:len(v) for k,v in groups.items()},
         paired=len({frozenset(x) for x in groups.values()})==1))

def main(stage, mode):
    eval141.DATA=DATA
    if mode=="assemble":prepare(stage)
    else:eval141.main(stage,mode)

if __name__=="__main__":main(*sys.argv[1:])
