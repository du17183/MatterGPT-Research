"""Composition-disjoint conformal experiments on published Matbench Discovery WBM labels."""
from argparse import ArgumentParser
import csv
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np
from pymatgen.core.periodic_table import Element
from scipy.stats import beta
from sklearn.linear_model import Ridge

FORM=re.compile(r"([A-Z][a-z]?)\s*(\d+(?:\.\d+)?|\.\d+)?")
LABEL="e_above_hull_mp2020_corrected_ppd_mp"
THRESHOLD=.05
COVERAGE=.90


def fingerprint(formula):
    groups=FORM.findall(formula)
    if not groups:
        raise ValueError(formula)
    z=np.array([Element(e).Z for e,_ in groups],dtype=np.int64)
    a=np.array([float(n) if n else 1. for _,n in groups])
    f=np.zeros(118,np.float32)
    f[z-1]=a/a.sum()
    identity="-".join(map(str,sorted(set(z))))
    return f,identity,len(set(z))


def rq(res,alpha=.10):
    j=min(len(res)-1,math.ceil((len(res)+1)*(1-alpha))-1)
    return float(np.partition(res,j)[j])


def evaluate(f,y,groups,test_groups,cal,pred):
    error=y-pred
    abs_t=np.abs(error)
    base=rq(abs_t[cal])
    high=rq(error[cal])
    low=rq(-error[cal])
    rows=[]
    for kind in ("all",*sorted(set(groups))):
        subset=test_groups if kind=="all" else test_groups&(groups==kind)
        if not subset.any():
            continue
        cx=cal if kind=="all" else cal&(groups==kind)
        n=int(subset.sum())
        pooled=float(np.mean(abs_t[subset]<=base))
        specific=rq(abs_t[cx])
        lo=rq(-error[cx])
        hi=rq(error[cx])
        accept=(pred+hi<=THRESHOLD)&subset
        reject=(pred-lo>THRESHOLD)&subset
        out_of_coverage=(~accept&~reject)&subset
        baseline=(pred<=THRESHOLD)&subset
        rows.append(dict(elements=kind,n_test=n,n_calibration=int(cx.sum()),mae=float(abs_t[subset].mean()),
                         global_radius=base,mondrian_radius=specific,global_lower=low,global_upper=high,
                         assessable_global_coverage=pooled,mondrian_coverage=float(np.mean(abs_t[subset]<=specific)),
                         stable_truth=int(np.count_nonzero(y[subset]<=THRESHOLD)),point_selected=int(baseline.sum()),
                         point_incorrect=int(np.count_nonzero(baseline&(y>THRESHOLD))),safe_selected=int(accept.sum()),
                         safe_incorrect=int(np.count_nonzero(accept&(y>THRESHOLD))),
                         rejected=int(reject.sum()),abstained=int(out_of_coverage.sum())))
    return rows


def online_coverage(y,pred,cal,test,stage):
    residual=np.abs(y-pred)
    score_pool=np.sort(residual[cal])
    static=rq(residual[cal])
    alpha=.10
    records=defaultdict(list)
    for anchor in np.flatnonzero(test):
        index=int(np.clip(math.ceil((len(score_pool)+1)*(1-alpha))-1,0,len(score_pool)-1))
        radius=float(score_pool[index])
        error=float(residual[anchor]>radius)
        records[stage[anchor]].append((error,float(residual[anchor]>static),radius,alpha))
        alpha=float(np.clip(alpha+.005*(.10-error),.01,.40))
    return [dict(wbm_stage=key,test=len(obs),fixed_coverage=1-float(np.mean(np.asarray(obs)[:,1])),
                  adaptive_coverage=1-float(np.mean(np.asarray(obs)[:,0])),
                  adaptive_mean_radius=float(np.mean(np.asarray(obs)[:,2])),last_alpha=obs[-1][3])
            for key,obs in records.items()]


def risk_gate(y,pred,cal,test):
    trials=np.quantile(pred[cal],(.002,.005,.01,.02,.04,.06,.08,.12,.16,.20))
    rows=[]
    for cutoff in trials:
        s=cal&(pred<=cutoff)
        m=int(s.sum())
        k=int(np.count_nonzero(y[s]>THRESHOLD))
        upper=float(beta.ppf(1-.05/len(trials),k+1,m-k)) if k<m else 1.
        v=test&(pred<=cutoff)
        rows.append(dict(cutoff=float(cutoff),cal_selected=m,cal_incorrect=k,
                         simultaneous_risk_upper=upper,direct_risk_pass=upper<=.10,
                         test_selected=int(v.sum()),test_incorrect=int(np.count_nonzero(y[v]>THRESHOLD))))
    return rows


def main():
    p=ArgumentParser()
    p.add_argument("table",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True)
    comp_cache={}
    feat=[]
    groups=[]
    set_number=[]
    z=[]
    alt=[]
    stages=[]
    rejected=0
    with gzip.open(a.table,"rt") as stream:
        for r in csv.DictReader(stream):
            if not r[LABEL]:
                rejected+=1
                continue
            old=r["e_above_hull_wbm"]
            if not old:
                rejected+=1
                continue
            form=r["formula"]
            if form not in comp_cache:
                comp_cache[form]=fingerprint(form)
            f,key,n=comp_cache[form]
            split=int(hashlib.sha256(key.encode()).hexdigest()[:8],16)%10
            feat.append(f)
            groups.append(n)
            set_number.append(split)
            z.append(float(r[LABEL]))
            alt.append(float(old))
            stages.append(int(r["material_id"].split("-")[1]))
    x=np.stack(feat)
    y=np.array(z)
    older=np.array(alt)
    groups=np.array(groups)
    split=np.array(set_number)
    tr=split<6
    ca=(split>=6)&(split<8)
    test=split>=8
    predict=Ridge(alpha=5).fit(x[tr],y[tr]).predict(x)
    rows=evaluate(x,y,groups,test,ca,predict)
    with (a.out/"084-085-087_calibration.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    legacy=[dict(elements=k,materials=int(n.sum()),same_threshold=int(np.count_nonzero((y[n]<=THRESHOLD)==(older[n]<=THRESHOLD))),
                 mean_abs_difference_eV_atom=float(np.mean(abs(y[n]-older[n]))))
            for k,n in [("all",test),*((k,test&(groups==k)) for k in sorted(set(groups)) if (test&(groups==k)).any())]]
    with (a.out/"089_hull_column_agreement.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(legacy[0]),lineterminator="\n");w.writeheader();w.writerows(legacy)
    adaptive=online_coverage(y,predict,ca,test,stages)
    with (a.out/"083_online_coverage.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(adaptive[0]),lineterminator="\n");w.writeheader();w.writerows(adaptive)
    risks=risk_gate(y,predict,ca,test)
    with (a.out/"075_simultaneous_risk_gate.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(risks[0]),lineterminator="\n");w.writeheader();w.writerows(risks)
    (a.out/"scope.json").write_text(json.dumps(dict(train=int(tr.sum()),calibration=int(ca.sum()),test=int(test.sum()),missing=rejected,
        units="eV/atom",table_sha256=hashlib.sha256(a.table.read_bytes()).hexdigest(),feature="elemental fractions alone, ridge alpha=5",
        groups="SHA split by exact element set, Mondrian bins by number of elements",
        coverage=COVERAGE,threshold=THRESHOLD,assessment="Published WBM DFT benchmark labels. These tests do not evaluate the project's own generated candidates or models.",
        legacy="Diagnostic comparison of two published hull columns. No old/new values combined as a single energy label."),
        indent=2)+"\n")


if __name__=="__main__":
    main()
