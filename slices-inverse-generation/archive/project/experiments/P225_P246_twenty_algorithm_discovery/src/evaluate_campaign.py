"""Use the frozen evaluation entry points on this campaign's endpoints."""
import sys
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]

def main(phase, subdir=None):
    lock=json.loads((ROOT/"P225_shared_audit/frozen_eval_lock.json").read_text())
    from codec184 import sha
    for p,h in lock.items():
        if sha(Path(p))!=h:
            raise ValueError(f"Frozen evaluation identity mismatch: {p}")
    import evaluation
    evaluation.D=ROOT/"data"/(subdir or "")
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
    main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None)
