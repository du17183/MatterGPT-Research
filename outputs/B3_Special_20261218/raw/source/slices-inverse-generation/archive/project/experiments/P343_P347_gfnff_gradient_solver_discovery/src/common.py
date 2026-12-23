"""Frozen input and report helpers for isolated CPU experiments."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
import csv,gzip,json
import numpy as np
R=Path(__file__).resolve().parents[1]
OLD=R.parent/"P338_P342_p96_dependency_solver_optimization"
PRE=R.parent/"P314_P337_p96_reconstruction_optimization"
A=R/"P343_gfnff_source_audit"
B=R/"P344_numerical_gradient_profiling"
C=R/"P345_twenty_algorithm_directions"
D=R/"P346_twenty_direction_pilots"
E=R/"P347_final_confirmation"
P6=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6")
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def jd(p):
    if p.suffix==".gz":
        with gzip.open(p,"rt") as f:return json.load(f)
    return json.loads(p.read_text())
def out(p,rs):
    fields=list(dict.fromkeys(k for r in rs for k in r))
    if not fields:raise ValueError(f"No columns for {p}")
    with p.open("w",newline="") as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rs)
def md(p,s):p.write_text(s.strip()+"\n")
def sh(p):
    h=sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def safe(x):
    x=float(x)
    return x if np.isfinite(x) else None
def dump(p,o):
    tmp=p.with_suffix(".pending")
    tmp.write_text(json.dumps(o,ensure_ascii=False,allow_nan=False,default=lambda x:x.tolist())+"\n")
    tmp.replace(p)
def args(t):
    a=list(t["args"])
    for i in (2,5,6,15,20):a[i]=np.asarray(a[i],dtype=np.float64)
    return a
def states():
    p=OLD/"P338_d01_p6_fair_comparison/replays"
    for row in jd(OLD/"manifests/development.json"):
        t=p/row["case_id"]/"cold/B0/solver_trace.json.gz"
        if t.is_file():yield row,jd(t)
def bit(a,b):
    return np.array_equal(np.asarray(a,dtype=np.float64).view(np.uint64),np.asarray(b,dtype=np.float64).view(np.uint64))
def error(a,b):
    a,b=np.asarray(a),np.asarray(b)
    er=np.asarray(a-b,dtype=float)
    denom=np.linalg.norm(b)
    dot=np.linalg.norm(a)*denom
    return dict(relative_l2=safe(np.linalg.norm(er)/max(denom,1e-30)),
                max_abs=safe(np.max(np.abs(er),initial=0.)),
                cosine=safe(np.clip(np.dot(a.ravel(),b.ravel())/dot,-1.,1.)) if dot else None)
def bootstrap(a,b,groups,n=20000):
    pairs=defaultdict(list)
    for x,y,z in zip(a,b,groups,strict=True):pairs[z].append((x,y))
    rnd=Random(343347)
    def treatment(s):return 1-sum(x for x,y in s)/sum(y for x,y in s)
    dist=[treatment([z for g in pairs.values() for z in rnd.choices(g,k=len(g))]) for _ in range(n)]
    return dict(reduction=treatment(list(zip(a,b))),lo=float(np.quantile(dist,.025)),hi=float(np.quantile(dist,.975)))
