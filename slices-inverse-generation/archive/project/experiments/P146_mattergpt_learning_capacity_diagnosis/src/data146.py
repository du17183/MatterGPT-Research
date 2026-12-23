"""Freeze the target panel and measure composition/structure support in the authentic corpus."""
from collections import Counter, defaultdict
import csv
import itertools
import math

import numpy as np
from scipy.stats import norm
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from p146 import *

def panel():
    p116=P[116]
    bad={r["target_id"] for r in read(HIST_MAN/"validation_targets.json")+read(HIST_MAN/"discovery_targets.json")[:12]}
    hist=defaultdict(lambda:defaultdict(list))
    for r in read(p116/"data/test/pools.json"):
        hist[r["target_id"]][r["policy"]].extend(r["rows"])
    out=defaultdict(list)
    diff=[]
    for r in read(p116/"manifests/test_targets.json"):
        t=r["target_id"]; h=hist[t]
        e,g,j=[float(np.mean([a[k] for a in h["C2"]])) for k in ("eform_hit","gap_hit","joint")]
        other=float(np.mean([a["joint"] for a in h["C0"]]))
        assert len(h["C0"])==len(h["C2"])==24
        diff.append(j-other)
        if t in bad:continue
        kind=("joint_difficult" if e<.80 and g<.80 else "eform_difficult" if e+.08<g else "gap_difficult" if g+.08<e else "usual")
        out[kind].append(r|dict(difficulty=kind,historical_C2_eform=e,historical_C2_gap=g,historical_C2_joint=j,
             cohort="archived P116 test, excludes P141 validation and P145 actual Pilot IDs"))
    for g in out.values():g.sort(key=lambda v:identity("P146-F|"+v["target_id"]))
    x=[]
    while len(x)<64:
        for k in sorted(out):
            if out[k] and len(x)<64:x.append(out[k].pop(0))
    assert len(set(r["composition"] for r in x))==64
    a=SEC["F"]
    save(MAN/"discovery64.json",x)
    table(a/"P146F_Discovery_Target_Manifest.csv",[{k:r[k] for k in ("target_id","composition","system","target","reference_gap","source_file",
         "prompt_sha256","cif_sha256","difficulty","historical_C2_eform","historical_C2_gap","historical_C2_joint","cohort")} for r in x])
    sd=float(np.std(diff,ddof=1))
    crit=norm.ppf(1-.05/(2*3))
    powtab=[]
    for nn in (12,32,64,128,192,256):
        for factor in (1,.75,.5):
            z=.03*np.sqrt(nn)/(sd*factor)
            powtab.append(dict(groups=nn,requests_per_model=nn*8,R3_slots=nn*3,
                    historical_ratio=factor,historical_sd=sd,assumed_sd=sd*factor,MDE80=(crit+norm.ppf(.8))*sd*factor/np.sqrt(nn),
                    normal_power_3pp=norm.cdf(z-crit)+norm.cdf(-z-crit)))
    table(a/"power.csv",powtab)
    save(a/"panel_receipt.json",dict(n=len(x),difficulty=Counter(r["difficulty"] for r in x),historical_pair_SD=sd,
         matched_same_policy_not_assumed=True,exclude_requested_targets=len(bad),source_test_sha=sha(p116/"manifests/test_targets.json"),
         archived_test_targets_opened=True,final_holdout_opened=False))

def feature(r,els,systems):
    parts=r["seq"].split()
    at=next(i for i,x in enumerate(parts) if x.isdigit())
    atom_n=sum(s[0].isupper() and s[1:].islower() or (len(s)==1 and s.isupper()) for s in parts[:at] if s in els)
    edges=[(a,b,im) for a,b,im in zip(parts[at::3],parts[at+1::3],parts[at+2::3]) if a.isdigit() and b.isdigit() and len(im)==3]
    if not atom_n or not edges:raise ValueError(r["id"])
    deg=Counter(v for a,b,_ in edges for v in (a,b))
    degree=list(deg.values())+[0]*max(0,atom_n-len(deg))
    sy=systems.index(r["system"])
    geom=[atom_n,len(edges),len(edges)/atom_n,np.std(degree),max(degree),
          sum(a==b for a,b,im in edges)/len(edges),
          sum(im!="ooo" for a,b,im in edges)/len(edges),
          np.mean([sum(c!="o" for c in im) for a,b,im in edges]),
          len({(a,b) for a,b,im in edges})/len(edges),
          *[int(j==sy) for j in range(len(systems))]]
    y={k:int(n) for k,n in (s.split(":") for s in r["composition"].split())}
    total=sum(y.values())
    return [y.get(k,0)/total for k in els],geom

def support():
    from p141core import SYSTEMS
    rows=authentic(); y=np.array([r["prop"] for r in rows])
    by=defaultdict(list)
    for i,r in enumerate(rows):by[r["split"],r["composition"]].append(i)
    group_rows=[]
    for (split,cmp),pts in sorted(by.items()):
        v=y[pts];a,b=v.min(0);c,d=v.max(0)
        group_rows.append(dict(split=split,composition=cmp,n=len(pts),distinct_structures=len({rows[i]["cif_sha"] for i in pts}),
         eform_range=c-a,gap_range=d-b,eform_var_pop=float(v[:,0].var()),gap_var_pop=float(v[:,1].var()),
         eform_half_tol=(c-a)>=.175,gap_half_tol=(d-b)>=.25,
         same_pair_both_half_tol=any(abs(y[i,0]-y[j,0])>=.175 and abs(y[i,1]-y[j,1])>=.25 for i,j in itertools.combinations(pts,2))))
    out=SEC["C"]
    table(out/"composition_label_support.csv",group_rows)
    bins=[]
    for s in ("Train","Validation","Calibration"):
        mask=np.array([r["split"]==s for r in rows])
        stat=y[mask]
        for a in np.arange(-4.,2.,.5):
            for b in np.arange(0.,8.,.5):
                u=stat[(stat[:,0]>=a)&(stat[:,0]<a+.5)&(stat[:,1]>=b)&(stat[:,1]<b+.5)]
                bins.append(dict(split=s,eform_low=a,gap_low=b,count=len(u)))
    table(out/"joint_label_bins.csv",bins)
    e=sorted({a.split(":")[0] for t in rows for a in t["composition"].split()})
    u,v=map(np.asarray,zip(*(feature(r,e,SYSTEMS) for r in rows),strict=True))
    desc={"P0_comp":u,"P1_comp_graph":np.concatenate((u,v),axis=1),"P2_graph":v}
    splits=np.array([r["split"] for r in rows]);t=splits=="Train"
    scores=[];preds=[]
    for key,x in desc.items():
        mdl=make_pipeline(StandardScaler(),Ridge(alpha=10)).fit(x[t],y[t])
        guess=mdl.predict(x)
        for split in ("Validation","Calibration"):
            ss=splits==split
            a=y[ss];b=guess[ss]; ds=a-b
            for j,attr in enumerate(("eform","gap")):
                ww=[]
                for (ff,cmp),pts in by.items():
                    if split!=ff or len(pts)<2:continue
                    ac=y[pts,j];bc=guess[pts,j]
                    ww.extend((ac-ac.mean())-(bc-bc.mean()))
                scores.append(dict(model=key,split=split,attribute=attr,rows=int(ss.sum()),MAE=float(abs(ds[:,j]).mean()),
                      RMSE=float(np.sqrt(np.mean(ds[:,j]**2))),R2=1-np.sum(ds[:,j]**2)/np.sum((a[:,j]-a[:,j].mean())**2),
                      same_comp_centered_n=len(ww),same_comp_centered_MAE=float(abs(np.asarray(ww)).mean())))
            preds.extend(dict(model=key,id=rows[i]["id"],split=split,comp=rows[i]["composition"],pred_eform=guess[i,0],pred_gap=guess[i,1],
                label_eform=y[i,0],label_gap=y[i,1]) for i in np.where(ss)[0])
    table(out/"property_heldout_ridge_scores.csv",scores)
    table(out/"property_heldout_ridge_predictions.csv",preds)
    ncompare=[]
    for split in ("Train","Validation","Calibration"):
        bb=[r for r in group_rows if r["split"]==split]
        q=[r for r in bb if r["distinct_structures"]>1]
        yy=y[splits==split]
        ncompare.append(dict(split=split,groups=len(bb),structures=len(yy),multi_structure_groups=len(q),
              e_sensitive_groups=sum(r["eform_half_tol"] for r in q),g_sensitive_groups=sum(r["gap_half_tol"] for r in q),
              both_sensitive_groups=sum(r["same_pair_both_half_tol"] for r in q),
              within_e_var_fraction=sum(r["n"]*r["eform_var_pop"] for r in bb)/len(yy)/yy[:,0].var(),
              within_g_var_fraction=sum(r["n"]*r["gap_var_pop"] for r in bb)/len(yy)/yy[:,1].var(),
              e_min=float(yy[:,0].min()),e_max=float(yy[:,0].max()),g_min=float(yy[:,1].min()),g_max=float(yy[:,1].max())))
    table(out/"support_summary.csv",ncompare)
    assert len(rows)==24324
    save(out/"corpus_identity.json",dict(exact_rows=24324,dual_finite_rows=len(y),single_label_rows=0,
        labels="CDVAE MP-20 historical DFT CSV captured by P81 with CIF provenance, unknown per-task functional/thermodynamic corrections",
        source_sha256=sha(HIST_DATA/"dataset_A_snapshot.jsonl.gz"),roles="P141 group by reduced composition, no Final accessed",
        conditioning_units="unstandardized eV/atom and eV; historical T01 distance scaled by locus, endpoint selection uses .35/.50 tolerance"))
    print("property support complete",ncompare,flush=True)

if __name__=="__main__":
    panel()
    support()
