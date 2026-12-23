"""Fit a small robust log-cost model on real, historical B3 receipts."""
from hashlib import sha256
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr
from cost import features
from pool_selection import structure

EXP=Path(__file__).resolve().parents[1]
PARENT=EXP.parent
SOURCES=(
    ("innovation2-236-fixed","independent-*-fixed"),
    ("innovation2-diverse-pools","independent-*-proposed"),
    ("innovation2-periodic-quotient-routing","independent-*-proposed"),
    ("innovation2-r3","confirm-*-shared"),
    ("innovation2-r3","refined-*-shared"),
)


def read(path):
    return json.loads(path.read_bytes())


def ridge(x,y):
    penalty=np.diag([0]+[.75]*(x.shape[1]-1))
    weights=np.ones(len(y))
    for _ in range(6):
        coef=np.linalg.solve((x.T*weights)@x+penalty,(x.T*weights)@y)
        err=np.abs(y-x@coef)
        weights=np.minimum(1,.45/np.maximum(err,1e-12))
    return coef


def paired_score(pred,y,groups):
    pairs=[]
    for name in sorted(set(groups)):
        indices=np.flatnonzero(groups==name)
        for a,b in itertools.combinations(indices,2):
            if abs(y[a]-y[b])>.01:
                pairs.append(np.sign(pred[a]-pred[b])==np.sign(y[a]-y[b]))
    return float(np.mean(pairs)),len(pairs)


def main():
    sources={}
    collected={}
    for name,pattern in SOURCES:
        count=0
        for run in sorted((PARENT/name/"raw").glob(pattern)):
            for folder in sorted(run.glob("pool_*")):
                file=folder/"queue.json"
                if not file.is_file():
                    continue
                for i,row in enumerate(read(file)):
                    receipt=folder/f"draw-{i:03d}"/"receipt.json"
                    if not receipt.is_file():
                        continue
                    r=read(receipt)
                    if r["result"]["status"]!="UNIQUE_CIF" or not r.get("python_cpu_s",0)>0:
                        continue
                    ident=(row["target_id"],row["slices"])
                    key,n,rank=structure(row["slices"].split())
                    if n!=1 or rank!=3 or ident in collected:
                        continue
                    collected[ident]=(features(key),r["python_cpu_s"],row["target_id"],
                                     str(receipt.relative_to(PARENT)),sha256(receipt.read_bytes()).hexdigest())
                    count+=1
        sources[f"{name}/{pattern}"]=count
    data=list(collected.values())
    assert len(data)>150
    x=np.asarray([r[0] for r in data])
    y=np.log([r[1] for r in data])
    groups=np.asarray([r[2] for r in data])
    folds=np.asarray([int(sha256(r[2].encode()).hexdigest()[:8],16)%5 for r in data])
    tentative=np.zeros(len(y))
    for k in range(5):
        fold=folds==k
        tentative[fold]=x[fold]@ridge(x[~fold],y[~fold])
    out=dict(n=len(data),groups=len(set(groups)),sources=sources,coefficients=ridge(x,y).tolist(),
       grouped_cv_spearman=float(spearmanr(tentative,y).statistic),
       within_target_pair_order_acc=paired_score(tentative,y,groups),
       baseline_edges_pair_order_acc=paired_score(x[:,2],y,groups),
       cv_median_absolute_log_error=float(np.median(np.abs(tentative-y))),
       training_receipts=[dict(path=r[3],sha256=r[4]) for r in data])
    (EXP/"config/cost-model.json").write_text(json.dumps(out,indent=2)+"\n")
    print({k:v for k,v in out.items() if k!="training_receipts"})


if __name__=="__main__":
    main()
