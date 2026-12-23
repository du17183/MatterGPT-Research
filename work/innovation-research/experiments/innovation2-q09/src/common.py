import csv
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
REF=ROOT.parents[3]/'slices-inverse-generation'
PROJECT=REF/'archive/project'
ARCHIVE=PROJECT/'experiments'
ASSETS=REF/'local_runs/run-fetch-resumed/assets'
TRAIN=ARCHIVE/'P81_supervised_data_scaling/manifests'
Q08=EXP/'innovation2-q08'
Q07=EXP/'innovation2-q07'


def read(p):
    return json.loads(p.read_bytes())


def csv_rows(p):
    with p.open(newline='') as s:
        return list(csv.DictReader(s))


def formatted(records):
    return json.dumps(records,ensure_ascii=False,indent=2,allow_nan=False)+'\n'


def save(p, records):
    p.write_text(formatted(records))


def text_sha(value):
    return sha256(value.encode()).hexdigest()


def sha(path):
    content=sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1<<20),b''):
            content.update(block)
    return content.hexdigest()
