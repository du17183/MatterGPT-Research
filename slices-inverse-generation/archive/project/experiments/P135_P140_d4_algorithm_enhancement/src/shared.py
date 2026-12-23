"""Locations and protected data helpers for P135–P140."""
from pathlib import Path
import csv
import gzip
import hashlib
import json
import os
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
PROJECT=EXP.parent
DATA=ROOT/"data"
DIRS={n:next(EXP.glob(f"P{n}_*")) for n in (111,112,113,114,115,116,117,118,119)}
sys.path[:0]=[str(DIRS[111]/"src")]
from select111 import measure,take
from io111 import sha

A={
    401:"adaptive_quality_set_optimization",402:"coverage_aware_selection",403:"uncertainty_robust_selection",
    404:"relaxation_consistent_metric",405:"multiview_representation",406:"set_transformer",
    407:"structure_event_decoding",408:"counterfactual_condition_training",
    409:"set_aware_preference_optimization",410:"set_marginal_credit_rl",
}


def arm(n):
    return ROOT/f"D{n}_{A[n]}"


def read(p):
    return json.loads(Path(p).read_text())


def dump(p,x):
    p=Path(p)
    if p.exists(): raise FileExistsError(p)
    tmp=p.with_suffix(p.suffix+".partial")
    with tmp.open("x") as f:
        json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")
    os.replace(tmp,p)


def csv_read(p):
    with p.open() as f:return list(csv.DictReader(f))


def csv_write(p,rows):
    rows=list(rows)
    with p.open("x",newline="") as f:
        keys=list(dict.fromkeys(k for r in rows for k in r))
        w=csv.DictWriter(f,keys)
        w.writeheader()
        w.writerows(rows)


def textsha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def emit_gzip(p,rows):
    with gzip.open(p,"xt") as f:
        for item in rows:
            f.write(json.dumps(item,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n")


def load_gzip(p):
    with gzip.open(p,"rt") as f:return [json.loads(l) for l in f]


def pg(path):
    return str(path.relative_to(PROJECT))
