"""Bind frozen P96/P0/ALIGNN evaluation to this experiment's output scope."""
import argparse
import evaluation
from paths206 import D
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("cache","geometry","p0","alignn","metrics"))
    p.add_argument("tag")
    p.add_argument("--workers",type=int,default=24)
    a=p.parse_args()
    evaluation.D=D
    if a.stage=="cache":
        from replay95 import copies
        copies()
    elif a.stage=="geometry":evaluation.run_geometry(a.tag,a.workers)
    elif a.stage in ("p0","alignn"):evaluation.proxy(a.tag,a.stage)
    else:
        import metrics111
        metrics111.D=D
        metrics111.prepare(a.tag)
