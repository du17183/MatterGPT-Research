"""Run frozen CPU evaluators in the new experiment directory only."""
import argparse
from branch import ROOT,sha
from assets import read
import evaluation

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase", choices=("geometry","p0","alignn","metrics"))
    parser.add_argument("scope")
    parser.add_argument("--workers", type=int, default=24)
    args=parser.parse_args()
    phase,scope=args.phase,args.scope
    for p,digest in read(ROOT/"manifests/frozen_eval_lock.json").items():
        if sha(p)!=digest:
            raise ValueError(f"Frozen evaluation asset changed: {p}")
    evaluation.D=ROOT/"data"
    if phase=="geometry":
        evaluation.run_geometry(scope,args.workers)
    elif phase in ("p0","alignn"):
        evaluation.proxy(scope,phase)
    elif phase=="metrics":
        import metrics111
        metrics111.D=evaluation.D
        metrics111.prepare(scope)
    else:
        raise ValueError(phase)
