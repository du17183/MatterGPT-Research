"""Reference-error scale in the exact windows used by the frozen evaluator."""
from collections import defaultdict
import json
import numpy as np
from p146 import *

def stats(y,p):
    v=np.asarray(p)-y
    return dict(n=len(v),MAE=float(np.abs(v).mean()),RMSE=float(np.sqrt((v*v).mean())),
                bias=float(v.mean()),p90=float(np.quantile(np.abs(v),.9)))

def main():
    dd=SEC["G"]
    local=list(csv_rows(dd/"reference_item_energy.csv"))
    for r in local:
        label=float(r["reference"])
        r["window"]="<-2" if label<-2 else "[-2,-1)" if label<-1 else "[-1,-.3)" if label<-.3 else ">=-.3"
    z=[]
    vv=defaultdict(list)
    for r in local:vv[r["cohort"],r["window"]].append(r)
    for (scope,window),r in sorted(vv.items()):
        for j in ("P0","ALIGNN"):
            z.append(dict(cohort=scope,property="eform",evaluator=j,window=window,**stats(
                np.asarray([float(a["reference"]) for a in r]),[float(a[j]) for a in r])))
    f=next(ROOT.parent.glob("P76_*"))/"evaluators/alignn_rows.jsonl"
    refs=defaultdict(list)
    for r in map(json.loads,f.open()):
        if r.get("gap_target") is None or r.get("ALIGNN_gap") is None:continue
        label=float(r["gap_target"])
        cat="=0" if label==0 else "(0,.5)" if label<.5 else "[.5,1.5)" if label<1.5 else "[1.5,3.5]" if label<=3.5 else ">3.5"
        refs[r["panel"],cat].append((label,r["ALIGNN_gap"]))
    for (cohort,window),r in sorted(refs.items()):
        a,b=map(np.asarray,zip(*r))
        z.append(dict(cohort=cohort,property="gap",evaluator="ALIGNN",window=window,**stats(a,b)))
    table(dd/"calibration_property_windows.csv",z)
if __name__=="__main__":main()
