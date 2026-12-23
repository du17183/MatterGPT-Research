"""Use the frozen evaluation routines on newly generated CPU endpoints."""
import sys
import json
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/"data"
P225=ROOT.parent/"P225_P246_twenty_algorithm_discovery"
def sha(path):
    h=sha256()
    with path.open("rb") as f:
        while buf:=f.read(1<<20):
            h.update(buf)
    return h.hexdigest()
def load(path):
    return json.loads(path.read_text())

def main(phase):
    locks=load(P225/"P225_shared_audit/frozen_eval_lock.json")
    from pathlib import Path
    for f,h in locks.items():
        assert sha(Path(f))==h
    import evaluation
    evaluation.D=D/"eaml"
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
    main(sys.argv[1])
