from collections import defaultdict
import sys
from core153 import *
import eval141

def main(stage,job):
    eval141.DATA=DATA
    d=DATA/stage
    if job!="assemble":
        eval141.main(stage,job)
        return
    rows=[]
    groups=defaultdict(set)
    for p in sorted(d.glob("*_outputs.json")):
        q=read(p)
        r=read(p.with_name(p.name.replace("_outputs","_receipt")))
        assert len(q)==r["requests"]
        assert {x["checkpoint_sha256"] for x in q}=={r["weight"]}
        for x in q:
            groups[x["policy"]].add((x["request_id"],x["tape_sha256"]))
        rows.extend(q)
    assert len({r["record_id"] for r in rows})==len(rows)
    assert len(set(map(frozenset,groups.values())))==1
    save(d/"generated.json",rows)
    save(d/"assembly_receipt.json",dict(rows=len(rows),counts={k:len(v) for k,v in groups.items()}))
if __name__=="__main__":main(*sys.argv[1:])
