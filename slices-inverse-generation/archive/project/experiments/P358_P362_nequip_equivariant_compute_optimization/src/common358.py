"""Helpers for profile, run identity and stage reports."""
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
P=ROOT.parents[1]
A,B,C,D,E=[next(ROOT.glob(f"P{i}_*")) for i in range(358,363)]
PREV=ROOT.parent/"P353_P357_gfnff_nequip_optimization"
ROSTER=ROOT/"manifests/reconstruction60.json"

def read(path):
    if path.suffix==".gz":
        with gzip.open(path,"rt") as f:return json.load(f)
    return json.loads(path.read_text())

def put(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text.strip()+"\n")

def write_csv(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    if not keys:raise ValueError(f"No data for {path}")
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="") as h:
        w=csv.DictWriter(h,fieldnames=keys);w.writeheader();w.writerows(rows)

def read_csv(path):
    with path.open(newline="") as f:return list(csv.DictReader(f))

def file_sha(path):
    h=sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def records():
    for r in read(ROSTER):
        x=A/"profile/cases"/r["case_id"]
        if (x/"timing_receipt.json").is_file():
            receipt=read(x/"timing_receipt.json")
        elif (x/"deadline.json").is_file():
            receipt={"result":read(x/"deadline.json"),"stages":{}}
        else:
            raise RuntimeError(f"Missing locked request {r['case_id']}")
        tape=read(x/"inputs.json.gz") if (x/"inputs.json.gz").exists() else {}
        yield r,receipt,tape

def run_frames():
    for r,receipt,tape in records():
        x=tape.get("states",[])
        if x:yield r,x

def timeit(f,*args,n=3):
    ns=[]
    for _ in range(n):
        begin=perf_counter_ns(); res=f(*args);ns.append(perf_counter_ns()-begin)
    return res,int(median(ns))
