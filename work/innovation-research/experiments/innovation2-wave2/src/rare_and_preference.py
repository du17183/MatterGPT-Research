"""Published WBM rare-event allocation and same-formula ranking pilots."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from sklearn.linear_model import LogisticRegression,Ridge

ELEMENT=re.compile("[A-Z][a-z]?")
SPACE=re.compile(r"_(\d+)_")
LABEL="e_above_hull_mp2020_corrected_ppd_mp"


def input_rows(path):
    with gzip.open(path,"rt") as f:
        for r in csv.DictReader(f):
            if not all(r[x] for x in ("bandgap_pbe",LABEL,"formula","n_sites","protostructure_spglib_initial_structure")):
                continue
            names=sorted(set(ELEMENT.findall(r["formula"])))
            n=len(names)
            proto=SPACE.search(r["protostructure_spglib_initial_structure"])
            if not proto:
                continue
            held=int(hashlib.sha256("-".join(names).encode()).hexdigest()[:8],16)%5==0
            space=int(proto[1])
            if not 1<=space<=230:
                continue
            yield (r["formula"],n,int(float(r["n_sites"])),space,float(r["bandgap_pbe"]),float(r[LABEL]),held)


def report(path,rows):
    with path.open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)


def rare_events(data,out):
    rng=np.random.default_rng(480981)
    yy=np.asarray([r[1:] for r in data])
    nc,nsite,sp,gap,hull,held=yy.T
    train=held==0
    event=(nc>=3)&(nsite<=20)&(gap>=3.)&(hull<=.025)
    frames=np.flatnonzero(held==1)
    all_steps=[nc>=3,nsite<=20]
    cheap=all_steps[0]&all_steps[1]
    candidates=frames[cheap[frames]]
    if not len(candidates):
        raise ValueError("No held-out candidates meet the cheap gates")
    pcheap=len(candidates)/len(frames)
    stratum=np.minimum(nc,5).astype(int)*4+np.minimum(nsite//8,3).astype(int)
    weight={int(g):max(.002,float(event[train&(stratum==g)].mean())) for g in np.unique(stratum[train])}
    q=np.asarray([weight.get(stratum[i],.002) for i in frames])
    q=q/q.sum()
    # Mix with uniform to guarantee support over every held-out material.
    q=.35*q+.65/len(frames)
    truth=event[frames].mean()
    draws=256
    repeats=400
    vals=defaultdict(list)
    for trial in range(repeats):
        idx=rng.integers(len(frames),size=draws)
        vals["uniform"].append(float(event[frames[idx]].mean()))
        ix=rng.integers(len(candidates),size=draws)
        vals["conditional_levels"].append(float(pcheap*event[candidates[ix]].mean()))
        ix=rng.choice(len(frames),size=draws,p=q)
        vals["importance_mixture"].append(float(np.mean(event[frames[ix]]/(len(frames)*q[ix]))))
    report(out/"081-082_offline_rare_event.csv",[dict(arm=k,heldout=len(frames),repeat_count=repeats,
        label_lookups_per_repeat=draws,truth=truth,est_mean=float(np.mean(v)),bias=float(np.mean(v)-truth),
        variance=float(np.var(v,ddof=1)),rmse=float(np.sqrt(np.mean((np.asarray(v)-truth)**2)))) for k,v in vals.items()])


def ranking(data,out):
    pairs=defaultdict(list)
    for r in data:
        if r[1]>=2 and 1<=r[2]<=80:
            pairs[r[0],r[-1]].append(r)
    def feature(r):
        a=np.zeros(233,np.float32)
        a[0]=r[1]
        a[1]=r[2]/12.
        a[r[3]+2]=1.
        return a
    train_diff=[]
    test_diff=[]
    real_features=[]
    real_hull=[]
    weights=[]
    for (formula,held),group in pairs.items():
        s=min(group,key=lambda r:r[5])
        q=max(group,key=lambda r:r[5])
        if q[5]-s[5]<.08 or (s[2],s[3])==(q[2],q[3]):
            continue
        sub=feature(s)-feature(q)
        if held:
            test_diff.append(sub)
        else:
            train_diff.append(sub)
            for r in (s,q):
                real_features.append(feature(r));real_hull.append(r[5])
                weights.append(np.exp((s[5]-r[5])/.16))
    X=np.asarray(train_diff)
    test=np.asarray(test_diff)
    y=np.r_[np.ones(len(X)),np.zeros(len(X))]
    bt=LogisticRegression(max_iter=200).fit(np.r_[X,-X],y)
    rf=np.asarray(real_features);ry=np.asarray(real_hull)
    mse=Ridge(alpha=2).fit(rf,ry)
    awr=Ridge(alpha=2).fit(rf,ry,sample_weight=weights)
    score=(("pair_logistic",bt.decision_function(test)),("ridge_mse",-test@mse.coef_),
           ("bounded_advantage_weighted_ridge",-test@awr.coef_))
    report(out/"093-094_proxy_pair_rank.csv",[dict(method=k,n_train_pairs=len(X),n_test_pairs=len(test),
         correctly_ranked=int(np.count_nonzero(v>1e-9)),ties=int(np.count_nonzero(abs(v)<=1e-9)),
         positive_ranking_fraction=float(np.mean(v>1e-9))) for k,v in score])


def main():
    p=ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True)
    data=list(input_rows(a.source))
    rare_events(data,a.out)
    ranking(data,a.out)
    (a.out/"scope.json").write_text(json.dumps(dict(
        variation="held-out chemical systems, observed public WBM labels",
        rarity="two cheap known cohort gates + published bandgap and hull energy event; no on-policy SLICES ancestor splitting",
        preferences="same-formula pair rankings using initial space group/site count; no official PLaID or MatterGPT training",
        cost="number of lookups into already computed true labels, not new DFT wall",
        units="energy per atom in eV. No generated candidate energy claim"),indent=2)+"\n")


if __name__=="__main__":
    main()
