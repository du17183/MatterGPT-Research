"""Local paths and immutable artifact handling."""
from pathlib import Path
from hashlib import sha256
import csv,json,os

R=Path(__file__).resolve().parents[1]
EX=R.parent
PROJECT=EX.parent
FROZEN=EX/'P401_P406_ordered_fp64_algorithm_refinement'
P437=EX/'P416_P437_b3_algorithm_enhancement_discovery'
P410=EX/'P407_P410_final_system_integration_and_thesis_freeze'
P415=EX/'P411_P415_B3_adaptive_D4_joint_optimization'
D={i:next(R.glob(f'P{i}_*')) for i in range(438,443)}


def digest(file):
    h=sha256()
    with Path(file).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def key(s):return sha256(s.encode()).hexdigest()


def read(p):return json.loads(Path(p).read_text())


def put(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    temporary=p.with_suffix(p.suffix+'.pending')
    temporary.write_text(json.dumps(value,allow_nan=False,indent=2,default=lambda x:x.tolist())+'\n')
    temporary.replace(p)


def csvs(p):
    with Path(p).open(newline='') as f:return list(csv.DictReader(f))


def table(p,rows):
    rows=list(rows)
    if not rows:raise ValueError(p)
    names=list(dict.fromkeys(k for row in rows for k in row))
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,names,lineterminator='\n');w.writeheader();w.writerows(rows)
