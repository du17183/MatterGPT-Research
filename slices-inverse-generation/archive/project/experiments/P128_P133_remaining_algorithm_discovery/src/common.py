"""Locations and read-only imports shared by the P128-P133 campaign."""
from pathlib import Path
from collections import defaultdict
import csv
import hashlib
import json
import sys

import numpy as np

HOME = Path(__file__).resolve().parents[1]
EXP = HOME.parent
P125 = EXP/"P125_i02_multiedge_neural_learning"
P127 = EXP/"P127_i04_topology_sparse_attention"
sys.path.insert(0, str(P125/"src"))
from prep125 import digest, journal, append, certify, init_worker, roster, make_matcher, pair, equivalent, Graph
import prep125

FOLDS = ("train", "validation", "discovery", "final")
QUOTAS = dict(zip(FOLDS, (360, 56, 72, 72), strict=True))
SEED = 12801


def read_csv(p, **kw):
    with p.open() as f:
        return list(csv.DictReader(f, **kw))


def dump(p, val):
    with p.open("x") as f:
        json.dump(val, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def write_csv(path, rows):
    with path.open("x", newline="") as f:
        keys = list(dict.fromkeys(k for r in rows for k in r))
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)


def receipt(path):
    return hashlib.file_digest(path.open("rb"), "sha256").hexdigest() if sys.version_info >= (3,11) else digest(path.read_bytes())


def rng_key(s):
    return int(digest(s)[:12], 16)


def init_native():
    prep125.ROOT = HOME
    init_worker()
