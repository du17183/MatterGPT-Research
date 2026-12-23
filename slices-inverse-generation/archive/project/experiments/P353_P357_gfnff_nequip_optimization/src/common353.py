"""Shared result and measurement helpers for the P353–P357 run."""
from collections import defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import time

ROOT=Path(__file__).resolve().parents[1]
EX=ROOT.parent
PROJECT=EX.parent
A,B,C,D,E=[next(ROOT.glob(key+"_*")) for key in ("P353","P354","P355","P356","P357")]
CASE_DIR=A/"profile/cases"

def read(path):
    if path.suffix==".gz":
        with gzip.open(path,"rt") as h:return json.load(h)
    return json.loads(path.read_text())

def csvread(path):
    with path.open(newline="") as h:return list(csv.DictReader(h))

def put(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text.strip()+"\n")

def csvout(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",newline="") as h:
        wr=csv.DictWriter(h,fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)

def hashfile(path):
    h=sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()

def roster():
    return read(ROOT/"manifests/development60.json")

def captured(field):
    for item in roster():
        p=CASE_DIR/item["case_id"]/"inputs.json.gz"
        if p.exists():
            data=read(p)
            if field in data:
                yield item,data

def bench(fn,*args,repeat=3):
    from statistics import median
    seq=[]
    for _ in range(repeat):
        t=time.perf_counter_ns(); result=fn(*args); seq.append(time.perf_counter_ns()-t)
    return result,int(median(seq))

def paired(rows,base,candidate,seed=353357):
    import numpy as np
    rng=np.random.default_rng(seed)
    samples=defaultdict(list)
    for r in rows:samples[r["stratum"]].append((float(r[base]),float(r[candidate])))
    sums=np.zeros((20000,2))
    for v in samples.values():
        q=np.array(v)
        inds=rng.integers(0,len(q),size=(len(sums),len(q)))
        sums+=q[inds].sum(1)
    good=sums[:,0]>0
    ratios=1-sums[good,1]/sums[good,0]
    total=np.array([(r[base],r[candidate]) for r in rows],dtype=float).sum(0)
    return dict(n=len(rows),baseline_s=total[0],candidate_s=total[1],reduction=1-total[1]/total[0],
                lo=float(np.quantile(ratios,.025)),hi=float(np.quantile(ratios,.975)))
