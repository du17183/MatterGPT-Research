from collections import Counter,defaultdict
from pathlib import Path
from p141core import P, DATA as HIST_DATA, MAN as HIST_MAN, ROOT as HIST, V4, WINDOW, SYSTEMS
from p141core import read, save, table, sha, identity, vocab, csv_rows, gzip_rows, composition
ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
DATA=ROOT/"data"
MAN=ROOT/"manifests"
SEC={i:next(ROOT.glob(f"N{i:02d}_*")) for i in range(1,11)}
P146=next(EXP.glob("P146_*"))
INIT=read(HIST_MAN/"baseline_checkpoints.json")["dual"][0]
def authentic():
    return list(gzip_rows(HIST_DATA/"dataset_A_snapshot.jsonl.gz"))
