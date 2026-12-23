"""Repair the exported size-stratum membership without changing any timings or predictors."""
from collections import defaultdict
from math import sqrt
from shutil import copyfile
from statistics import mean, median

from common_s01 import PR, csvrows, csvwrite


def quantile(values, q):
    z=sorted(values)
    at=(len(z)-1)*q
    i=int(at)
    return z[i] + (at-i)*(z[min(i+1,len(z)-1)]-z[i])


def main():
    key_names=("split","stage","model")
    inputs=csvrows(PR/"P381_Cost_Prediction_Results.csv")
    groups=defaultdict(list)
    for x in inputs:
        if not x["actual"] or not x["pred"] or x["split"] not in ("val","test","benchmark"):
            continue
        size="n<=8" if float(x["scale"])<=8 else "n>8"
        groups[tuple(x[k] for k in key_names)+(size,)].append(float(x["pred"])-float(x["actual"]))
    path=PR/"P381_Prediction_Error.csv"
    archived=PR/"P381_Prediction_Error_pre_size_audit.csv"
    if not archived.exists():
        copyfile(path,archived)
    fixed=[]
    for x in csvrows(archived):
        if x["structure_size"]=="all":
            k=tuple(x[key] for key in key_names)
            parts=[groups.get(k+(size,),[]) for size in ("n<=8","n>8")]
            assert int(x["n"])==sum(map(len,parts))
            fixed.append(x)
            continue
        k=tuple(x[key] for key in key_names)+(x["structure_size"],)
        deltas=groups.get(k)
        if not deltas:
            continue
        ae=list(map(abs,deltas))
        fixed.append(x|dict(n=len(deltas),mae=mean(ae),rmse=sqrt(mean(d*d for d in deltas)),
                            median_ae=median(ae),p90=quantile(ae,.9),p95=quantile(ae,.95),
                            under=mean(d<0 for d in deltas),over=mean(d>0 for d in deltas),
                            one_sided_error_p80=quantile([max(-d,0) for d in deltas],.8)))
    assert {tuple(x[k] for k in key_names)+(x["structure_size"],) for x in fixed if x["structure_size"]!="all"}==set(groups)
    csvwrite(path,fixed)
    print("PASS grouped size membership",len(groups),"strata. Original saved",archived.name)


if __name__=="__main__":
    main()
