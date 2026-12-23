"""Read-only official-release re-encoding and fixed-budget N05 replication."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from math import isfinite
import warnings

import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

from core158 import EXP, P, SEC, HD, identity, sha, table, save, csv_rows, gzip_rows
from codecs153 import safe_record
from prep116 import from_formula
from structures26 import comparator, encode_item, molecule, pair
from value_data153 import features

S=SEC[154]


def verified_group(entry):
    comp, rows=entry
    warnings.filterwarnings("ignore", module="pymatgen")
    skipped=[]
    good=[]
    structs=[]
    for row in rows:
        try:
            st=molecule(row["cif"])
            if from_formula(st.composition.reduced_formula)!=comp:
                raise ValueError("declared/CIF composition mismatch")
            if not 2<=len(st)<=20:
                raise ValueError("native node window")
            _,status,seq,_=encode_item((row["id"],st,None))
            if status!="PASS":
                raise ValueError(status)
            r=row|dict(seq=seq,seq_sha=identity(seq),composition=comp,system=SpacegroupAnalyzer(st,symprec=.1).get_crystal_system(),
                       prop=[float(row["formation_energy_per_atom"]),float(row["band_gap"])],split="P154")
            r=safe_record(r)
            if not all(map(isfinite,r["prop"])):
                raise ValueError("nonfinite source labels")
            if any(pair(comparator(),st,old)=="MATCH" for old in structs):
                raise ValueError("existing E3 representative")
            f=features(r)[1]
            good.append(dict(r,f=f.tolist(),source=row["source"],source_row=row["source_row"]))
            structs.append(st)
        except (ValueError, RuntimeError, KeyError, TypeError, AttributeError, ArithmeticError, IndexError) as exc:
            skipped.append(dict(comp=comp,id=row["id"],error=str(exc)))
    return comp,good,skipped


def verified():
    A=list(gzip_rows(HD/"dataset_A_snapshot.jsonl.gz"))
    historical={r["composition"] for r in A}
    ids={r["material"] for r in A}
    digests={r["cif_sha"] for r in A}
    hold={from_formula(r["composition"]) for r in csv_rows(P[116]/"manifests/target_admission_ledger.csv")
          if r["category"]=="B" and r["status"]=="PASS"}
    registry=list(csv_rows(P[116]/"manifests/historical_coverage.csv"))
    by=defaultdict(list)
    tally=Counter()
    release_root=EXP.parent
    for split in ("train","val","test"):
        rel=f"repositories/SLICES/data/mp20/{split}.csv"
        p=release_root/rel
        lock=next(r for r in registry if r["source"]==rel and "whole MP-20" in r["kind"])
        assert sha(p)==lock["sha256"]
        if split=="train":continue
        for j,r in enumerate(csv_rows(p)):
            c=from_formula(r["pretty_formula"])
            if c in historical or r["material_id"] in ids or identity(r["cif"]) in digests:
                tally["old_A_exposure"]+=1
                continue
            assert c not in hold,"P116 whole-release exclusion did not match raw composition"
            by[c].append(dict(r,id=f"P154:{split}:{j}:{r['material_id']}",material=r["material_id"],
                              source=rel,source_row=j,cif_sha=identity(r["cif"])))
    pools=[(k,rows) for k,rows in by.items() if len({r["cif_sha"] for r in rows})>=2]
    pools=sorted(pools,key=lambda z:identity("P154-LABEL-UNIVERSE|"+z[0]))[:512]
    tally["screened_groups"]=len(pools)
    accepted=[]
    rejects=[]
    with ProcessPoolExecutor(max_workers=18) as pool:
        for c,rows,errors in pool.map(verified_group,pools,chunksize=2):
            rejects.extend(errors)
            if len(rows)<2:continue
            rows.sort(key=lambda r:identity("N05 anchor|"+r["cif_sha"]))
            z=rows[0]
            d0=[r for r in rows[1:] if r["f"]!=z["f"]]
            if d0:accepted.append((c,z,d0))
    table(S/"Admission_Failures.csv",rejects,["comp","id","error"])
    split=int(len(accepted)*.7)
    manifest=[]
    t=[]
    for i,(c,a,rows) in enumerate(accepted):
        role="Acquire" if i<split else "Independent"
        for row in (a,*rows):
            manifest.append(dict(comp=c,role=role,id=row["id"],source=row["source"],source_row=row["source_row"],
                                 cif_sha=row["cif_sha"],seq_sha=row["seq_sha"],anchor=row is a))
        for r in rows:
            t.append(dict(comp=c,role=role,anchor=a["id"],candidate=r["id"],
                          x=(np.asarray(r["f"])-a["f"]).tolist(),
                          y=((np.asarray(r["prop"])-a["prop"])/[.35,.50]).tolist()))
    table(S/"Independent_Exact_Manifest.csv",manifest,["comp","role","id","source","source_row","cif_sha","seq_sha","anchor"])
    side=dict(screen=dict(tally),accepted=len(accepted),acquire_groups=split,independent_groups=len(accepted)-split,
              not_any_A_group=True,excluded_all_Alexandria_B=True,excluded_B_group_count=len(hold),
              acquire_pairs=sum(r["role"]=="Acquire" for r in t),independent_pairs=sum(r["role"]=="Independent" for r in t))
    save(S/"new_cohort_admission.json",side)
    save(S/"new_group_difference_features.json",t)
    print(side,flush=True)
    return t,side


def replication(t):
    tr=[r for r in t if r["role"]=="Acquire"]
    te=[r for r in t if r["role"]=="Independent"]
    norm=StandardScaler(with_mean=False).fit([r["x"] for r in tr])
    x=norm.transform([r["x"] for r in tr])
    y=np.asarray([r["y"] for r in tr])
    v=norm.transform([r["x"] for r in te])
    truth=np.asarray([r["y"] for r in te])
    gg=defaultdict(list)
    for i,r in enumerate(te):
        gg[r["comp"]].append(i)
    trace=[]
    metric=[]
    method=("A0","A1","A2","A3","A4","A5","A6","A7")
    score_grid={}
    for seed in (15351,15352,15353):
        tape=np.random.default_rng(seed).permutation(len(tr)).tolist()
        for arm in method:
            got=tape[:64].copy()
            for step in range(64,96):
                seen=set(got)
                ii=np.asarray([i for i in range(len(tr)) if i not in seen])
                seen_group=Counter(tr[i]["comp"] for i in got)
                counts=np.asarray([seen_group[tr[i]["comp"]] for i in ii])
                if arm=="A0":
                    choice=next(i for i in tape if i not in seen)
                elif arm=="A1":
                    choice=min(ii,key=lambda j:(seen_group[tr[j]["comp"]],identity(tr[j]["candidate"]+str(seed))))
                else:
                    sm=x[got]
                    mod=Ridge(alpha=10.,fit_intercept=False).fit(sm,y[got])
                    inv=np.linalg.inv(sm.T@sm+10*np.eye(x.shape[1]))
                    lev=np.einsum("ni,ij,nj->n",x[ii],inv,x[ii])
                    d=np.minimum(np.linalg.norm(x[ii,None]-sm[None,:,:],axis=2).min(axis=1),5.)
                    rank=np.abs(mod.predict(x[ii])).mean(axis=1)
                    if arm=="A2":score=lev
                    elif arm=="A3":score=d
                    elif arm=="A4":score=lev/(lev.mean()+1e-10)+d/(d.mean()+1e-10)
                    elif arm=="A5":score=(np.sqrt(lev)*(.2+rank)+.2*d)/(1+counts)
                    elif arm=="A6":score=(np.sqrt(lev)*.2+.2*d)/(1+counts)
                    else:score=(np.sqrt(lev)*(.2+np.abs(y[ii]).mean(axis=1))+.2*d)/(1+counts)
                    choice=ii[int(score.argmax())]
                got.append(int(choice))
                trace.append(dict(seed=seed,arm=arm,labels=step+1,id=tr[choice]["candidate"],group=tr[choice]["comp"]))
            assert len(set(got))==96
            m=Ridge(alpha=10.,fit_intercept=False).fit(x[got],y[got])
            err=np.abs(m.predict(v)-truth)
            per=np.array([err[i].mean() for i in gg.values()])
            metric.append(dict(seed=seed,arm=arm,labels=96,initial=64,new=32,heldout_groups=len(per),
                               normalized_mae=float(per.mean()),actual_eform_MAE_eV_atom=float(err[:,0].mean()*.35),
                               actual_bandgap_MAE_eV=float(err[:,1].mean()*.50),anchor_groups_acquire=len(set(r["comp"] for r in tr))))
            score_grid[seed,arm]=per
    table(S/"Acquisition_Trace.csv",trace)
    table(S/"Strong_Baseline_Comparison.csv",metric)
    boot=np.random.default_rng(15820261202).integers(len(gg),size=(20000,len(gg)))
    paired=[]
    a=np.array([score_grid[s,"A5"] for s in (15351,15352,15353)]).mean(axis=0)
    for ctr in ("A2","A4","A6"):
        b=np.array([score_grid[s,ctr] for s in (15351,15352,15353)]).mean(axis=0)
        effect=(b-a).mean()/b.mean()
        vals=(b-a)[boot].mean(axis=1)/b[boot].mean(axis=1)
        q=np.quantile(vals,[.025,.975,.05/6,1-.05/6])
        paired.append(dict(method="A5",baseline=ctr,independent_groups=len(gg),relative_reduction=float(effect),
            ci95_low=q[0],ci95_high=q[1],family_ci_low=q[2],family_ci_high=q[3],
            passed=(effect>=.05 if ctr=="A2" else effect>0) and q[2]>0))
    table(S/"Validation_Results.csv",paired)
    import json
    print(json.dumps(paired,default=str),flush=True)


if __name__=="__main__":
    rows,receipt=verified()
    if receipt["acquire_pairs"]>=128 and receipt["independent_groups"]>=32:
        replication(rows)
