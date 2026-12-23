"""Invoke frozen CPU backends from an isolated experiment root."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parent/"P225_P246_twenty_algorithm_discovery"

def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        while block:=f.read(1048576):
            h.update(block)
    return h.hexdigest()

def main(name,phase):
    locked=json.loads((OLD/"P225_shared_audit/frozen_eval_lock.json").read_text())
    for p,h in locked.items():
        assert sha(p)==h
    import evaluation
    evaluation.D=ROOT/"data"/name
    if phase=="geometry":
        evaluation.run_geometry("discovery",8)
    elif phase in ("p0","alignn"):
        evaluation.proxy("discovery",phase)
    elif phase=="metrics":
        import metrics111
        metrics111.D=evaluation.D
        metrics111.prepare("discovery")
    else:
        raise ValueError(phase)
if __name__=="__main__":
    main(*sys.argv[1:])
