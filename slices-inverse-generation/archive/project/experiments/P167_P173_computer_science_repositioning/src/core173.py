"""Only the newly scoped directory can receive output."""
from pathlib import Path
from functools import lru_cache
from core166 import read, save, table, checked, sha, csv_rows, cohort, training_rows
import os
import sys

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
DATA=ROOT/"data"
MAN=ROOT/"manifests"
F=next(ROOT.glob("P168_*"))
T=next(ROOT.glob("P169_*"))
S=next(ROOT.glob("P170_*"))
OLD=next(E.glob("P160_P166_*"))
PS=E/"P159_supplementary_validation"

def phase(number):
    return next(p for p in E.glob(f"P{number}_*") if p.is_dir())

def pinned(base,path):
    glob=checked(base,path)
    assert glob.is_file()
    return glob

def md(dest,text):
    with Path(dest).open("x") as out:
        out.write(text.strip()+"\n")

def assert_cpu():
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""

def gt(name,data):
    save(DATA/(name+".json"),data)
