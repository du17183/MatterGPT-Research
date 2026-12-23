"""Regression for a rejected FG being mislabelled as optimizer caching."""
import gzip
import json
from pathlib import Path
from itertools import islice
import numpy as np
from scipy.optimize import fmin_l_bfgs_b
from slices.core import SLICES
from p400_common import OUT, table
from study import panel
from objective_budget_validated import run_fit, replay

def main():
    raw=OUT/"raw"/"cache_classification_regression_v3"
    raw.mkdir()
    counts=[]
    for folder in sorted((OUT/"raw/p403_witness").glob("*/*")):
        for trace in folder.glob("trace_*.json.gz"):
            with gzip.open(trace,"rt") as f:
                e=json.load(f)["budget"]
            previous=False
            corrected=[]
            for r in e:
                corrected.append(dict(r,cache=False) if r["event"]=="fg" and previous else r)
                previous=r["event"]=="denied"
            x=replay(e);y=replay(corrected)
            assert all(v==y[k] for k,v in x.items() if k!="cache_hits")
            counts.append(dict(source=str(trace),arm=folder.name,original=x["cache_hits"],corrected=y["cache_hits"],
                denied=y["rejected_complete_fg"],same_physical=y["physical_scalar_evaluations"],method="immutable replay"))
    row,t,c=next(islice(panel(),1,None))
    x=np.asarray(t["x0"],dtype=np.float64)
    d=SLICES(relax_model="none")
    opts=c.opt|dict(args=c.a)
    for idx,method in enumerate(("edge_serial","edge_ordered","native_ordered")):
        a,v,info,back=run_fit(d.func,x,opts,d,method,fmin_l_bfgs_b,row["case_id"],raw,True,idx)
        with gzip.open(raw/f"trace_{idx}.json.gz","rt") as f:
            e=json.load(f)["budget"]
        assert all(not r["cache"] for r in e if r["event"]=="fg" and not r["returned"])
        if method.startswith("edge"):
            assert back["cache_hits"]==1 and back["rejected_complete_fg"]==1, back
        counts.append(dict(source=str(raw/f"trace_{idx}.json.gz"),arm=method,corrected=back["cache_hits"],
            denied=back["rejected_complete_fg"],same_physical=back["physical_scalar_evaluations"],method="real new solver regression"))
    from kernel import Kernel
    old=Kernel.evaluate
    def fail(*args,**kwargs):
        raise OSError("synthetic backend interruption after block dispatch")
    Kernel.evaluate=fail
    try:
        with (raw/"backend_failure_durable.jsonl").open("x") as journal:
            _,_,_,record=run_fit(d.func,x,opts,d,"hard_ordered",fmin_l_bfgs_b,
                                 row["case_id"],raw,True,3,journal=journal)
    finally:
        Kernel.evaluate=old
    assert record["failure"] and record["failed_evaluations"]==len(x)
    assert record["physical_scalar_evaluations"]==len(x)+1 and record["physical_lower_bound"]==1
    with (raw/"backend_failure_durable.jsonl").open() as f:
        rows=[json.loads(line) for line in f]
    assert not any(x["event"]=="commit" for x in rows)
    assert replay(rows)["physical_scalar_evaluations"]==len(x)+1
    counts.append(dict(source=str(raw/"backend_failure_durable.jsonl"),arm="hard_ordered",
                      corrected=record["cache_hits"],denied=record["rejected_complete_fg"],
                      same_physical=record["physical_scalar_evaluations"],method="runtime injected backend exception"))
    table(OUT/"P403_physical_evaluation_budget/P403_Cache_Classification_Regression.csv",counts)
    print("retained raw + corrected cache replay, then three real FG paths validated")

if __name__=="__main__":
    main()
