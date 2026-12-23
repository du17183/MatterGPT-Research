"""Authenticated archival inputs and common output helpers."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import csv
import gzip
import hashlib
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
PROJ=EXP.parent
DXL=PROJ.parent
DATA=ROOT/"data"
MAN=ROOT/"manifests"
P={i:next((p for p in EXP.glob(f"P{i}_*") if p.is_dir()),None) for i in (73,75,96,107,108,109,110,111,113,115,116,119,120,123,124)}
P[147]=next(EXP.glob("P147_P153_*"))
P[154]=next(EXP.glob("P154_P158_*"))
P[159]=next(EXP.glob("P159_periodic_*"))
PS=EXP/"P159_supplementary_validation"
P10=DXL/"experiments/20261121_compute-1_mattergpt_p10"
sys.path.insert(0,str(P10/"src"))
COHORTS={
    "P115_C2_MLE":(P[113],"data/test","MLE"),
    "P116_C2":(P[116],"data/test","C2"),
    "P159S_BPE":(PS,"data/screen159501_E1C","E1C"),
    "P159S_PEAR":(PS,"data/screen159501_E2","E2"),
}

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as s:
        for b in iter(lambda:s.read(1024**2), b""):
            h.update(b)
    return h.hexdigest()

def stable(text):
    return hashlib.sha256(str(text).encode()).hexdigest()

def read(path):
    with Path(path).open() as s:
        return json.load(s)

def csv_rows(path):
    with Path(path).open(newline="") as s:
        return list(csv.DictReader(s))

def table(path, rows):
    rows=list(rows)
    names=list(dict.fromkeys(k for r in rows for k in r)) or ["status"]
    with Path(path).open("x",newline="") as out:
        w=csv.DictWriter(out,names)
        w.writeheader()
        w.writerows(rows)

def save(path, obj):
    with Path(path).open("x") as out:
        json.dump(obj,out,indent=2,ensure_ascii=False,allow_nan=False)
        out.write("\n")

@lru_cache(maxsize=24)
def entries(base):
    result={}
    for l in (base/"SHA256SUMS").read_text().splitlines():
        if re.match(r"^[0-9a-f]{64}  ",l):
            digest,p=l.split("  ",1)
            result[p.removeprefix("./")]=digest
    return result

def checked(base, relative):
    if any(s in str(relative).lower() for s in ("final_holdout","sealed_final","/final/","final_targets","final_roster")):
        raise ValueError("A sealed path cannot be opened")
    path=base/relative
    expected=entries(base).get(str(relative).removeprefix("./"))
    got=sha(path)
    if expected!=got:
        raise ValueError(f"Missing or divergent historical digest: {path} {expected} {got}")
    return path

def qualified(r):
    return bool(r["valid"] and r["joint"] and r["P0_error"] is not None and r["P0_error"]<=.35 and r["fingerprint"])

def cohort(name):
    base,rel,policy=COHORTS[name]
    g=read(checked(base,rel+"/generated.json"))
    p=read(checked(base,rel+"/pools.json"))
    g={z["record_id"]:z for z in g if z["policy"]==policy}
    p=[z for z in p if z["policy"]==policy]
    assert len(p)*8==len(g)==len({r["id"] for u in p for r in u["rows"]})
    for u in p:
        assert len(u["rows"])==8
        for r in u["rows"]:
            assert g[r["id"]]["target_id"]==u["target_id"]
    return g,p

def training_rows():
    with gzip.open(checked(P[147],"data/codec_rows.jsonl.gz"),"rt") as f:
        r=[json.loads(s) for s in f]
    manifest=read(checked(P[147],"manifests/codec_training_data_identity.json"))
    train=[z for z in r if z["split"]=="Train"]
    valid={z["id"]:z for z in r if z["split"]=="Validation"}
    valid=[valid[x] for x in manifest["val_id"]]
    assert len(train)==19508 and len(valid)==512 and not ({x["comp"] for x in train} & {x["comp"] for x in valid})
    return train,valid
