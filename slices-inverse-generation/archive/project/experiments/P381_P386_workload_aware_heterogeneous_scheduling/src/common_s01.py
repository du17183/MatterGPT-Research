"""Paths, serialization and input identities for the S01 experiment."""
from pathlib import Path
import csv
import hashlib
import json

OUT=Path(__file__).resolve().parents[1]
EX=OUT.parent
PROJECT=EX.parent
P370=EX/"P363_P370_historical_reassessment"
P351=EX/"P348_P352_structure_aware_differentiation"
PR=OUT/"P381_workload_cost_model"
MAN=OUT/"manifests"
RT=OUT/"runtime"
CACHED=EX/"P96_component_aware_backend_repair/runtime/cache/nequip"
ELEMENTS=set("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split())


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest() if hasattr(hashlib,"file_digest") else chunk_sha(f)


def chunk_sha(f):
    h=hashlib.sha256()
    for b in iter(lambda:f.read(1<<20),b""):
        h.update(b)
    return h.hexdigest()


def key(s):
    return hashlib.sha256(str(s).encode()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def dump(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")


def csvrows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def csvwrite(path,rows):
    names=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,names)
        w.writeheader()
        w.writerows(rows)


def input_comp(raw):
    from math import gcd
    from functools import reduce
    from collections import Counter
    w=raw.split()
    first=next(i for i,t in enumerate(w) if t.isdecimal())
    el=Counter(s for s in w[:first] if s in ELEMENTS)
    divisor=reduce(gcd,el.values())
    return ",".join(f"{a}:{n//divisor}" for a,n in sorted(el.items()))
