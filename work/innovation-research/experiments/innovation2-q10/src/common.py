import csv
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
REF=ROOT.parents[3]/'slices-inverse-generation'
ARCHIVE=REF/'archive/project/experiments'
Q09=EXP/'innovation2-q09'
Q08=EXP/'innovation2-q08'
P141=ARCHIVE/'P141_P145_transformer_property_learning'
P97=ARCHIVE/'P97_multitarget_pra_k2_validation'
P81=ARCHIVE/'P81_supervised_data_scaling/manifests'
E_WINDOW=.35
G_WINDOW=.5


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def save(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def key(value):
    return sha256(str(value).encode()).hexdigest()
