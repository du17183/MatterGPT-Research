from collections import defaultdict
from pathlib import Path

from p141core import DATA as HIST_DATA, MAN as HIST_MAN, ROOT as HIST, P, V4, csv_rows, gzip_rows, identity, read, save, sha, table

ROOT=Path(__file__).resolve().parents[1]
MAN=ROOT/"manifests"
DATA=ROOT/"data"
SEC={name: next(ROOT.glob(f"P146{name}_*")) for name in "ABCDEFGH"}
INIT=read(HIST_MAN/"baseline_checkpoints.json")["dual"][0]


def ordered(rows, key):
    return sorted(rows,key=lambda r:identity(key+"|"+r["id"]))


def authentic():
    return list(gzip_rows(HIST_DATA/"dataset_A_snapshot.jsonl.gz"))


def rank_data(rows):
    x={r["id"]:r for r in rows}
    return [x[r["id"]]|r for r in gzip_rows(HIST_DATA/"T01_queries.jsonl.gz")]


def guarded(guard):
    guard.check()
