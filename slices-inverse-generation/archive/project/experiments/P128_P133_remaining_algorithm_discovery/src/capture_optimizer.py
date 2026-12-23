"""Recover fresh native Stage2 solver inputs without re-running the optimization."""
from contextlib import redirect_stdout,redirect_stderr
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import io
import json
import os
import signal
import tempfile
import time

import numpy as np

from common import HOME, digest, dump, append, journal, roster, rng_key, write_csv, receipt
from prep125 import clean_cell
from geometry import GeometryObjective


class SavedBoundary(BaseException):
    pass


class Deadline(BaseException):
    pass


def limit(signum, frame):
    raise Deadline()


def simplify(x):
    if isinstance(x,np.ndarray):
        return x.tolist()
    if isinstance(x,np.generic):
        return x.item()
    if isinstance(x,(tuple,list)):
        return [simplify(v) for v in x]
    if isinstance(x,dict):
        return {k:simplify(v) for k,v in x.items()}
    return x


def init():
    from slices import core
    global native, CACHE
    dir_=HOME/"logs/optimizer_workers"
    dir_.mkdir(exist_ok=True)
    os.chdir(tempfile.mkdtemp(prefix="worker_",dir=dir_))
    native=core.SLICES(graph_method="econnn",relax_model="none")
    CACHE={}
    loc=native.get_coordinates
    def coordinates(*args, **kwargs):
        ans=loc(*args,**kwargs)
        CACHE["f0"]=np.asarray(ans)
        return ans
    def interrupt(func,x,**kwargs):
        CACHE["x"]=x
        CACHE["kwargs"]=kwargs
        raise SavedBoundary()
    def no_opt(st):
        raise SavedBoundary()
    native.get_coordinates=coordinates
    core.fmin_l_bfgs_b=interrupt
    native.relax=native.relax_large_cell1=native.relax_large_cell2=no_opt
    signal.signal(signal.SIGALRM,limit)


def run(task):
    selected,raw=task
    begin=time.perf_counter()
    trace=io.StringIO()
    CACHE.clear()
    signal.alarm(20)
    try:
        with redirect_stdout(trace),redirect_stderr(trace):
            np.random.seed(int(selected["raw_sha"][:8],16))
            native.unstable_graph=False
            native.from_SLICES(raw,strategy=4,fix_duplicate_edge=True)
            try:
                native.to_structures()
            except SavedBoundary:
                pass
        if "kwargs" not in CACHE:
            raise ValueError("no Stage 2 L-BFGS-B optimization variables")
        assert np.max(abs(CACHE["f0"]-np.asarray(selected["F0"])))<=1e-8
        kw=CACHE["kwargs"]
        np.testing.assert_allclose(kw["args"][15],selected["H0"],atol=1e-8,rtol=0)
        m=GeometryObjective(kw["args"])
        if m.nv!=len(CACHE["x"]):
            raise ValueError("solver dimensions did not match")
        return dict(id=selected["id"],fold=selected["fold"],status="ADMITTED",native_setup_s=time.perf_counter()-begin,
                    x=simplify(CACHE["x"]),kwargs=simplify(kw))
    except (Exception,Deadline) as exc:
        return dict(id=selected["id"],fold=selected["fold"],status="FAILED",error=repr(exc),tail=trace.getvalue()[-800:],
                    native_setup_s=time.perf_counter()-begin)
    finally:
        signal.alarm(0)


def main():
    start=time.perf_counter()
    panel=journal(HOME/"data/B_pairs.jsonl")
    rows=[r for r in panel if r["origin"]=="P120" and len(r["symbols"])>1]
    by=defaultdict(list)
    for r in rows:by[r["fold"]].append(r)
    cap={"train":144,"validation":36,"discovery":64}
    frozen=[r for k,v in sorted(by.items()) for r in sorted(v,key=lambda r:rng_key("P128.solver/v1/"+r["e2"]))[:cap[k]]]
    write_csv(HOME/"data/optimizer_panel.csv",[{k:r[k] for k in ("id","e2","fold","raw_sha","cif_sha")} for r in frozen])
    p=HOME/"data/optimizer_panel.csv"
    (HOME/"manifests/optimizer_panel.sha256").write_text(receipt(p)+"  data/optimizer_panel.csv\n")
    refs,_=roster()
    lookup={(r["id"],r["raw_sha"]):r["raw"] for r in refs}
    c=Counter()
    with ProcessPoolExecutor(max_workers=12,initializer=init) as pool, \
         gzip.open(HOME/"data/solver_inputs.jsonl.gz","xt") as f:
        for i, r in enumerate(pool.map(run,((r,lookup[r["id"],r["raw_sha"]]) for r in frozen),chunksize=2),1):
            append(f,r)
            c[r["fold"]+"_"+r["status"]]+=1
            if i%32==0:print(i,dict(c),flush=True)
    dump(HOME/"data/solver_capture_receipt.json",dict(counts=c,wall_s=time.perf_counter()-start))


if __name__=="__main__":
    main()
