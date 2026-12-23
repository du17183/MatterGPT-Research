"""Read frozen P96, P0, ALIGNN, structural metrics, and D2/D4 without mutating them."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path
from time import monotonic

from codec184 import dump, sha
from conditional import D


def read_lines(path):
    with path.open() as file:
        return list(map(json.loads,file))


GEOM_FAILED=dict(valid=False,parsed=False,cif=None,cif_sha256=None,
                 structure_json=None,structure_sha256=None,native_valid=False)


def run_geometry(tag,limit):
    from pymatgen.core import Structure
    from reconstruct_resume184 import ColdWarmup
    from replay95 import copies
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    dest=D/tag/"evaluation/work"
    dest.mkdir(parents=True,exist_ok=False)
    raw=read_lines(D/tag/"raw.jsonl")
    assert raw and len(raw)==len(set(r["row_id"] for r in raw))
    validate_receipt=json.loads((D/tag/"generation_receipt.json").read_text())
    assert validate_receipt["output_sha"]==sha(D/tag/"raw.jsonl")
    print(tag,"start",len(raw),flush=True)
    if tag=="p196_val":
        base=[r for r in raw if r["axis"]=="base"]
        grid=Counter((r["arm"],r["step"]) for r in base if r["status"]=="ACCEPTED")
        max_count={a:max(grid[a,k] for k in (3000,6000,12000)) for a in ("D0","D1")}
        retained={a:[k for k in (3000,6000,12000) if (max_count[a]-grid[a,k])/128<=.02+1e-10]
                  for a in ("D0","D1")}
        dump(D/tag/"structural_grid.json",dict(accepted={str(k):v for k,v in grid.items()},eligible=retained))
        raw=[r for r in raw if r["arm"]=="D1" and r["step"] in retained["D1"] and
             (r["axis"]!="base" or r["comp_group"] in {x["comp_group"] for x in raw if x["axis"]!="base"})]
        print(tag,"retained for property validation",retained,len(raw),flush=True)
    copies()
    holder={}
    lookup={}
    for r in raw:
        if r["status"]!="ACCEPTED":
            continue
        text=r["slices"]
        k=hashlib.sha256(f"{r['reconstruction_seed']}|{text}".encode()).hexdigest()
        holder[k]=r
        lookup[r["row_id"]]=k
    pool=[ColdWarmup(dest/"workers"/f"lane{i:02d}") for i in range(limit)] if holder else []
    started=monotonic()
    def lane(worker,chunk):
        out={}
        for j,(k,r) in enumerate(chunk,1):
            began=monotonic()
            folder=dest/"jobs"/k
            rec=worker.call(r["slices"],r["reconstruction_seed"],0,folder)
            elapsed=monotonic()-began
            loc=rec.get("cif")
            reason=rec.get("reason")
            result=dict(GEOM_FAILED,status=rec["status"],wall_s=elapsed,reason=reason)
            details=rec.get("diagnostics",{})
            result.update(relax_ran=details.get("relax_ran"),relax_converged=details.get("relax_converged"),
                          native_valid=rec.get("native_pass"))
            if loc:
                p=Path(loc)
                h=rec["cif_sha256"]
                assert sha(p)==h
                try:
                    structure=Structure.from_file(p)
                    detail=p.with_suffix(".json")
                    ok=bool(len(structure) and detail.is_file())
                    result.update(parsed=ok,cif=loc,cif_sha256=h,
                                  structure_json=str(detail) if ok else None,structure_sha256=sha(detail) if ok else None,
                                  valid=(rec["status"]=="UNIQUE_CIF" and ok))
                except (ValueError,RuntimeError,TypeError) as err:
                    result.update(status="PARSE_FAILED",reason=repr(err),cif=loc,cif_sha256=h)
            dump(folder/"delivery.json",result)
            out[k]=result
            if j%8==0:
                print(tag,worker.base.name,j,len(chunk),flush=True)
        return out
    outcomes={}
    arm_wall={}
    try:
        if pool:
            with ThreadPoolExecutor(max_workers=limit) as tasks:
                for i in range(0,limit,4):
                    list(tasks.map(lambda w:w.start(),pool[i:i+4]))
                warm_s=monotonic()-started
                print(tag,"PREWARM_READY",warm_s,len(holder),flush=True)
                groups=sorted({r["task"]+":"+r["arm"] for r in raw})
                for group in groups:
                    begin=monotonic()
                    keys={lookup[r["row_id"]] for r in raw if r["row_id"] in lookup and r["task"]+":"+r["arm"]==group}
                    ordered=sorted((k,holder[k]) for k in keys if k not in outcomes)
                    for f in [tasks.submit(lane,w,ordered[i::limit]) for i,w in enumerate(pool)]:
                        outcomes.update(f.result())
                    arm_wall[group]=dict(wall_s=monotonic()-begin,executed=len(ordered),
                                         requested_geometries=len(keys))
        else:
            warm_s=0.
    finally:
        for w in pool:
            w.stop()
    a=[dict(r,geometry=(outcomes[lookup[r["row_id"]]] if r["row_id"] in lookup
                        else dict(GEOM_FAILED,status=r["status"],wall_s=0.))) for r in raw]
    dump(dest/"endpoint_records.json",a)
    dump(dest/"geometry_receipt.json",dict(seconds=monotonic()-started,warm_s=warm_s,requests=len(raw),
         job_count=len(holder),workers=limit,arm_wall=arm_wall,statuses=dict(Counter(q["geometry"]["status"] for q in a)),
         cpu_worker_seconds=sum(q["wall_s"] for q in outcomes.values())))
    print(tag,"GEOMETRY",len(a),dict(Counter(q["geometry"]["status"] for q in a)),flush=True)


def proxy_job(r,kind):
    import property111
    before=monotonic()
    f=property111.p0 if kind=="p0" else property111.properties110.job
    return f(r)|dict(eval_wall_s=monotonic()-before)


def proxy(tag,kind):
    import property111
    from functools import partial
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    dest=D/tag/"evaluation/work"
    a=json.loads((dest/"endpoint_records.json").read_text())
    jobs={r["geometry"]["structure_sha256"]:r["geometry"] for r in a if r["geometry"]["valid"]}
    folder=dest/kind
    folder.mkdir()
    start=monotonic()
    n=0
    with (folder/"predictions.jsonl").open("x",buffering=1) as out:
        if jobs:
            with ProcessPoolExecutor(max_workers=6,initializer=property111.init,initargs=(kind,)) as pool:
                for r in pool.map(partial(proxy_job,kind=kind),jobs.values(),chunksize=1):
                    out.write(json.dumps(r,allow_nan=False)+"\n")
                    n+=1
                    if n%50==0:
                        print(tag,kind,n,len(jobs),monotonic()-start,flush=True)
    assert n==len(jobs)
    dump(folder/"receipt.json",dict(n=n,wall_s=monotonic()-start,sha=sha(folder/"predictions.jsonl")))
    print(tag,kind,"done",n,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("geometry","p0","alignn","metrics"))
    p.add_argument("tag")
    p.add_argument("--workers",type=int,default=12)
    a=p.parse_args()
    if a.stage=="geometry":run_geometry(a.tag,a.workers)
    elif a.stage in ("p0","alignn"):proxy(a.tag,a.stage)
    else:
        import metrics111
        metrics111.D=D
        metrics111.prepare(a.tag)
