from pathlib import Path
import csv, hashlib, json

OUT=Path(__file__).resolve().parents[1]
EX=OUT.parent
PROJECT=EX.parent
P113=EX/"P113_pra_k2_d4_triple_combination"
P370=EX/"P363_P370_historical_reassessment"
P386=EX/"P381_P386_workload_aware_heterogeneous_scheduling"

def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""):
            h.update(block)
    return h.hexdigest()

def key(value):
    return hashlib.sha256(str(value).encode()).hexdigest()

def read(p):
    return Path(p).read_text() if str(p).endswith(".md") else json.loads(Path(p).read_text())

def put(p,obj):
    p=Path(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("x") as f:
        json.dump(obj,f,indent=2,allow_nan=False)
        f.write("\n")

def table(p,rows):
    rows=list(rows)
    p=Path(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("w",newline="") as f:
        fields=list(dict.fromkeys(k for r in rows for k in r))
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def csvrows(p):
    with Path(p).open() as f:
        return list(csv.DictReader(f))
