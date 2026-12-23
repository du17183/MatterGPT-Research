"""P174–P179 paths and immutable input contracts."""
from pathlib import Path
import csv
import gzip
import json
import sys
import os
from core166 import checked,read,save,table,sha,csv_rows,stable,entries

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
PROJ=EXP.parent
DXL=PROJ.parent
DATA=ROOT/"data"
MAN=ROOT/"manifests"
PHASE={d:next(ROOT.glob(f"P{d}_*")) for d in range(174,180)}
OLD=next(EXP.glob("P167_P173_*"))
V166=next(EXP.glob("P160_P166_*"))

def prior(i):
    return next(x for x in EXP.glob(f"P{i}_*") if x.is_dir())

def cpu():
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""

def md(p,t):
    with Path(p).open("x") as f:
        f.write(t.strip()+"\n")
