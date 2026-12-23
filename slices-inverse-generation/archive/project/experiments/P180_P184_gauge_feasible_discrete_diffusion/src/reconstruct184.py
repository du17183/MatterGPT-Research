"""P96 readout using its frozen pipeline, one homogeneous arm at a time."""
from pathlib import Path
import hashlib
import json
import os
import sys
from codec184 import ROOT, dump, write_csv


def run(arm):
    import geometry110
    parent = ROOT/"P184_independent_generation"
    path = parent/f"{arm}_raw.jsonl"
    items = [json.loads(line) for line in path.open()]
    assert len(items)==512 and len({r["request"] for r in items})==512
    d=parent/"p96"/arm
    q=d/"work"
    q.mkdir(parents=True)
    good=sum(r["status"]=="ACCEPTED" for r in items)
    records=[dict(r,row_id=r["request"],target_id=r["target_id"],policy=arm,
                  terminal="NATURAL_EOS" if r["status"]=="ACCEPTED" else "GRAPH_FAILED",
                  readout_status="OK" if r["status"]=="ACCEPTED" else r["status"],
                  reconstruction_seed=int(hashlib.sha256(r["request"].encode()).hexdigest()[:7],16)) for r in items]
    dump(q/"generated.json",records)
    dump(q/"generation_receipt.json",dict(records=len(records),eligible=good))
    if not good:
        dump(q/"endpoint_records.json",[dict(r,geometry=dict(status=r["status"],valid=False,parsed=False,cif=None)) for r in records])
        dump(q/"geometry_receipt.json",dict(input=len(records),unique_jobs=0,workers=0,seconds=0.0,status="ZERO_ELIGIBLE"))
        return
    geometry110.D=d
    geometry110.main("work")


if __name__=="__main__":
    run(sys.argv[1])
