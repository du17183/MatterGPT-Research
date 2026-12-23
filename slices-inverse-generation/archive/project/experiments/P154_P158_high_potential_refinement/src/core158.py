from collections import Counter,defaultdict
from pathlib import Path
from p141core import P, DATA as HD, MAN as HM, ROOT as P141, V4, WINDOW, SYSTEMS
from p141core import read, save, table, sha, identity, vocab, csv_rows, gzip_rows, composition
ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
DATA=ROOT/"data"
MAN=ROOT/"manifests"
SEC={i:next(ROOT.glob(f"P{i}_*")) for i in range(154,159)}
P146=next(EXP.glob("P146_*"))
P153=next(EXP.glob("P147_P153_*"))
INIT=read(HM/"baseline_checkpoints.json")["dual"][0]
