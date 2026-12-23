from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
ARCHIVE=ROOT.parents[1]/"archive/project/experiments"
REF=ROOT.parents[3]/"slices-inverse-generation"
W41=EXPS/"innovation2-graph-edit-wave41"
sys.path.insert(0,str(W41/"src"))


def read(path):
    return json.loads(path.read_bytes())


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
