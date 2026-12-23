"""Reproducible CPU/GPU experiment files and model identities."""
from collections import Counter
import csv
import gzip
import hashlib
import json
from math import gcd, isfinite
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT.parent
PROJ = EXP.parent
DATA = ROOT / "data"
MAN = ROOT / "manifests"
SUB = {n:next(ROOT.glob(f"P{n}_*")) for n in range(141,146)}
P = {n:next(EXP.glob(f"P{n}_*")) for n in (26,30,76,81,93,111,115,116,135)}
V4 = PROJ / "repositories/SLICES-v4.0.2/MatterGPT/1_train_generate"
SOURCE_SPLIT = PROJ / "data/splits/split_manifest_v2.json"
SYSTEMS = ("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")
TOL = (.35, .50)
WINDOW = 415
csv.field_size_limit(sys.maxsize)


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    with Path(p).open("rb") as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1 << 20), b""):
            h.update(b)
        return h.hexdigest()


def identity(s):
    return hashlib.sha256(s.encode()).hexdigest()


def save(p, x):
    p=Path(p)
    tmp=p.with_suffix(p.suffix+".partial")
    if p.exists():
        raise FileExistsError(p)
    with tmp.open("x") as f:
        json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")
    tmp.replace(p)


def table(p, rows, fields=None):
    rows=list(rows)
    if fields is None:fields=list(dict.fromkeys(k for r in rows for k in r))
    with Path(p).open("x",newline="") as f:
        w=csv.DictWriter(f,fields)
        w.writeheader()
        w.writerows(rows)


def csv_rows(p):
    with Path(p).open(newline="") as f:
        yield from csv.DictReader(f)


def gzip_rows(p):
    with gzip.open(p,"rt") as f:
        yield from map(json.loads,f)


def emit_gzip(p, rows):
    with gzip.open(p,"xt") as f:
        for r in rows:
            f.write(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")


def composition(value):
    if isinstance(value, (list, tuple)):
        counts=Counter(value)
    elif isinstance(value, dict):
        counts=value
    elif ":" in value:
        counts=dict(x.split(":") for x in value.replace("|"," ").split())
    else:
        from pymatgen.core import Composition
        counts=Composition(value).get_el_amt_dict()
    z={}
    for e,n in counts.items():
        n=float(n)
        if not n.is_integer() or n<=0:raise ValueError(value)
        z[e]=int(n)
    if not z:raise ValueError(value)
    d=gcd(*z.values())
    return " ".join(f"{e}:{n//d}" for e,n in sorted(z.items()))


def fmt_composition(seq):
    return composition([x for x in seq.split() if re.fullmatch(r"[A-Z][a-z]?",x)])


def folds(comp):
    k=int(identity("P141-group-v1|"+comp)[:12],16)%100
    return "Train" if k<80 else "Validation" if k<90 else "Calibration"


def number(value):
    try:v=float(value)
    except (TypeError,ValueError):return None
    return v if isfinite(v) else None


def vocab():
    v=read(SOURCE_SPLIT)["vocab"]
    if isinstance(v,list):
        v={t:i for i,t in enumerate(v)}
    assert len(v)==183 and set(v.values())==set(range(183))
    return v


def dual_identity(seed):
    p=EXP/f"baseline_joint_seed{seed}"
    prov=read(p/"provenance.json")
    cfg=read(p/"config.yaml")
    assert prov["training_seed"]==seed and prov["objective"]=="joint"
    assert cfg["params"]["num_props"]==2
    assert sha(p/"baseline.pt")==prov["weight_sha256"]
    assert cfg["split_sha256"]==prov["split_manifest_sha256"]==sha(SOURCE_SPLIT)
    assert cfg["configuration"]["objectives"]["joint"]["labels"]==["formation_energy_per_atom","band_gap"]
    assert read(p/"vocab.json")["stoi"]==vocab()
    return {"seed":seed,"path":str(p/"baseline.pt"),"sha256":prov["weight_sha256"],
            "params":cfg["params"],"parameters":cfg["parameters"],"config_path":str(p/"config.yaml"),
            "config_sha256":sha(p/"config.yaml"),"vocab_sha256":sha(p/"vocab.json")}


def p116_identity():
    return read(P[116]/"manifests/experiment_lock.json")
