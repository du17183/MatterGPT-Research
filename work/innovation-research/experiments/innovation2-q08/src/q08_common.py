import csv
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT.parent
REF = ROOT.parents[3] / 'slices-inverse-generation'
ARCHIVE = REF / 'archive/project/experiments'
RESTORED = REF / 'recovery_assets/restored'


def read(path):
    return json.loads(path.read_bytes())


def csv_rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def digest(path):
    result = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            result.update(block)
    return result.hexdigest()


def key(value):
    return sha256(repr(value).encode()).hexdigest()


def save(path, receipt):
    path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
