"""Seed-safe historical prefix discrimination, retrieval and active acquisition diagnostics."""
from collections import Counter,defaultdict
from itertools import combinations
import json
from pathlib import Path
from time import monotonic
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score,brier_score_loss
from sklearn.preprocessing import StandardScaler
from core153 import *
from codecs153 import TOKENS,INDEX,EOS,C2,raw
from train_codec153 import SYSTEMS

BOOT=15320261202
TOL=np.asarray([.35,.50])

def features(r):
    c=r["comp"]
    counts={x.split(":")[0]:int(x.split(":")[1]) for x in c.split()}
    t=r["tokens"]
    j=next(j for j,x in enumerate(t) if x in INDEX)
    a=[TOKENS[x] for x in t[:j] if TOKENS[x] in C2.elements]
    td=[list(t[k:k+3]) for k in range(j,len(t)-1,3)]
    u=Counter([int(TOKENS[z]) for e in td for z in e[:2]])
    du=[u.get(i,0) for i in range(len(a))]
    xyz=[[c!="o" for c in TOKENS[e[2]]] for e in td]
    group_stats=[len(a),len(td),len(td)/len(a),np.std(du),max(du),
        sum(e[0]==e[1] for e in td)/len(td),len({tuple(e[:2]) for e in td})/len(td),
        np.asarray(xyz).sum(1).mean(),*[float(v) for v in np.asarray(xyz).mean(0)]]
    return counts,np.asarray(group_stats+list(np.eye(len(SYSTEMS))[SYSTEMS.index(r["system"])]),dtype=np.float64)

def prog_prefix(row,partial):
    words=[TOKENS[x] for x in partial]
    first=next((j for j,x in enumerate(partial) if x in INDEX),len(partial))
    elems=words[:first]
    e=[words[i:i+3] for i in range(first,len(partial)-2,3) if all(x in INDEX for x in partial[i:i+2])]
    nodes=len([w for w in elems if w in C2.elements])
    covered={a for q in e for a in q[:2]}
    comp=Counter(tuple(q) for q in e)
    subs=(sum(q[0]==q[1] for q in e),len(comp),len(e),len(covered),nodes, len(partial)-(first+len(e)*3))
    imgs=[q[2] for q in e]
    pbc=sum(x!="ooo" for x in imgs)
    repeated=len(e)-len(comp)
    sh=[len({q[i] for q in e}) for i in (0,1,2)]
    return list(subs)+[pbc,repeated,*sh,len(partial)]

def n03():
    root=P[116]/"data/test"
    rj=read(root/"generated.json")
    pools=read(root/"pools.json")
    labels={q["id"]:(bool(q["valid"] and q["joint"]),bool(q["valid"]),bool(q["joint"])) for r in pools if r["policy"]=="C2" for q in r["rows"]}
    g=[r for r in rj if r["record_id"] in labels]
    assert len(g)==len(labels)
    comps=sorted({r["composition"] for r in g},key=lambda k:identity("N03 hidden|"+k))
    valid=set(comps[64:])
    groups=[]
    rawx=[]
    for r in g:
        keys=sorted(r["composition"].split())
        b=[len(r["atom_symbols"]),len(keys),float(r["condition"]["formation_energy_per_atom"]),float(r["reference_gap"]), SYSTEMS.index(r["target_system"])]
        t=r["token_ids"];stop=r["first_eos"]
        for k in (24,48,72):
            lim=len(r["prompt"])+k
            if len(t)<lim or (stop is not None and stop<lim):continue
            rawx.append(dict(id=r["record_id"],target=r["target_id"],comp=r["composition"],training_seed=r["training_seed"],scope="Discovery" if r["composition"] in valid else "Train",
                prefix_size=k,valid_joint=labels[r["record_id"]][0],length_now=lim,features=b+prog_prefix(r,t[:lim])))
    ft=[];summ=[]
    for cutoff in (24,48,72):
        rr=[r for r in rawx if r["prefix_size"]==cutoff]
        h=np.array([r["features"] for r in rr]);y=np.array([r["valid_joint"] for r in rr])
        bo=np.asarray([r["scope"]=="Discovery" for r in rr])
        pred=[]
        for nb in (5,h.shape[1]):
            model=HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=7,min_samples_leaf=25,l2_regularization=1.0,random_state=153)
            model.fit(h[~bo,:nb],y[~bo])
            pred.append(model.predict_proba(h[bo,:nb])[:,1])
        cnt=defaultdict(list)
        for i,a in enumerate(x for x in rr if x["scope"]=="Discovery"):
            cnt[a["comp"]].append(i)
        ar=list(cnt.values());pt=y[bo]
        win=[]
        primary=roc_auc_score(pt,pred[1])-roc_auc_score(pt,pred[0])
        if len(ar):
            rng=np.random.default_rng(BOOT)
            for z in rng.integers(len(ar),size=(1000,len(ar))):
                ix=np.concatenate([ar[k] for k in z]);yy=pt[ix]
                if np.unique(yy).size<=1:continue
                win.append(roc_auc_score(yy,pred[1][ix])-roc_auc_score(yy,pred[0][ix]))
        lb,ub=np.quantile(win,[.025,.975])
        summ.append(dict(cutoff=cutoff,train_samples=int((~bo).sum()),test_samples=int(bo.sum()),test_groups=len(ar),
              base_AUC=roc_auc_score(pt,pred[0]),prefix_AUC=roc_auc_score(pt,pred[1]),delta_AUC=primary,lo=lb,hi=ub,
              base_brier=brier_score_loss(pt,pred[0]),prefix_brier=brier_score_loss(pt,pred[1]),pre_gate=(cutoff==24 and primary>=.03 and lb>0),
              source_total=len(g),absorbed_excluded=len(g)-len(rr)))
        ft.extend(dict(id=q["id"],target=q["target"],comp=q["comp"],cutoff=cutoff,truth=q["valid_joint"],
                    base=float(pred[0][i]),prefix=float(pred[1][i])) for i,q in enumerate(r for r in rr if r["scope"]=="Discovery"))
    out=SEC[3]
    table(out/"Data_Manifest.csv",[{k:v for k,v in a.items() if k!="features"} for a in rawx])
    table(out/"Strong_Baseline_Comparison.csv",summ)
    table(out/"prefix_predictions.csv",ft)
    save(out/"preflight.json",dict(raw_sha=sha(root/"generated.json"),label_sha=sha(root/"pools.json"),
               all_prefixes_grouped=True,primary_step=24,n_boot_AUC=1000,no_SMC_measured=True))
    print("N03",summ,flush=True)

def group_data(rows):
    a=defaultdict(list)
    for r in rows:
        _,f=features(r)
        a[r["split"],r["comp"]].append(r|{"f":f})
    return a

def n05(rows):
    a=group_data(rows)
    build=[]
    for (split,c),rows0 in a.items():
        if len(rows0)<2:continue
        rr=sorted(rows0,key=lambda x:identity("N05 anchor|"+x["cif_sha"]))
        a0=rr[0]
        for t in rr[1:]:
            if t["cif_sha"]==a0["cif_sha"]:continue
            d=(t["f"]-a0["f"])
            if np.linalg.norm(d)==0.:continue
            build.append(dict(d=d,act=a0["prop"],y=(np.asarray(t["prop"])-a0["prop"])/TOL,comp=c,split=split,
                id=t["id"],anchor=a0["id"],atomdiff=d[:4].tolist()))
    tr=[r for r in build if r["split"]=="Train"]
    te=[r for r in build if r["split"]=="Calibration"]
    va=[r for r in build if r["split"]=="Validation"]
    x=np.asarray([r["d"] for r in tr]);yt=np.asarray([r["y"] for r in tr])
    sc=StandardScaler(with_mean=False).fit(x)
    x=sc.transform(x);vx=sc.transform([r["d"] for r in va]);tx=sc.transform([r["d"] for r in te])
    base=np.asarray([r["y"] for r in va]);test=np.asarray([r["y"] for r in te])
    rg=defaultdict(list)
    for i,g in enumerate(te):rg[g["comp"]].append(i)
    gr=list(rg.values())
    configurations=["random","group_balanced","core_set","uncertainty","diversity_uncertainty","identifiability"]
    methods=[]
    evaluations=[]
    for seed in (15351,15352,15353):
        rng=np.random.default_rng(seed)
        source=rng.permutation(len(tr))
        tape=source[:64].tolist()
        for method in configurations:
            got=tape.copy();picked=set(got)
            for cap in (96,128,192,320):
                while len(got)<cap:
                    q=len(got)
                    cnt=Counter(tr[i]["comp"] for i in got)
                    p=set(range(len(tr)))-picked
                    ids=np.asarray(sorted(p))
                    if method=="random":idx=next(int(i) for i in source if int(i) in p)
                    elif method=="group_balanced":idx=int(min(ids,key=lambda j:(cnt[tr[j]["comp"]],identity(tr[j]["id"]+str(seed)))))
                    else:
                        ss=x[got]
                        light=Ridge(alpha=10.,fit_intercept=False).fit(ss,yt[got])
                        inv=np.linalg.inv(ss.T@ss+10*np.eye(x.shape[1]))
                        lev=np.einsum("ni,ij,nj->n",x[ids],inv,x[ids])
                        d=np.minimum(np.linalg.norm(x[ids,None]-ss[None,:],axis=-1).min(1),5.)
                        penalty=np.array([cnt[tr[i]["comp"]] for i in ids])
                        # Only prediction, fixed reference features and already revealed labels.
                        rank=np.abs(light.predict(x[ids])).mean(1)
                        if method=="core_set":v=d
                        elif method=="uncertainty":v=lev
                        elif method=="diversity_uncertainty":v=lev/(lev.mean()+1e-10)+d/(d.mean()+1e-10)
                        else:v=(np.sqrt(lev)*(.2+rank)+.2*d)/(1+penalty)
                        idx=int(ids[v.argmax()])
                    picked.add(idx);got.append(idx)
                mdl=Ridge(alpha=10.,fit_intercept=False).fit(x[got],yt[got])
                vp=mdl.predict(vx);tp=mdl.predict(tx)
                by=np.array([np.abs(tp[k]-test[k]).mean() for k in gr])
                row=dict(method=method,seed=seed,labels=cap,new_labels=cap-64,validation_mae=float(np.abs(vp-base).mean()),
                         heldout_group_MAE=float(by.mean()),heldout_eform=float(np.abs(tp[:,0]-test[:,0]).mean()),
                         heldout_gap=float(np.abs(tp[:,1]-test[:,1]).mean()),selected_groups=len({tr[i]["comp"] for i in got}))
                methods.append(row)
                evaluations.append((method,seed,cap,by.copy()))
    o=SEC[5]
    table(o/"Data_Manifest.csv",[{k:r[k] for k in ("id","anchor","comp","split")} for r in build])
    table(o/"Strong_Baseline_Comparison.csv",methods)
    base0=[x for x in methods if x["method"]!="identifiability"]
    rr=[]
    for cap in (96,128,192,320):
        reference=min(configurations[:-1],key=lambda k:np.mean([x["validation_mae"] for x in base0 if x["method"]==k and x["labels"]==cap]))
        a=np.mean([v for m,s,c,v in evaluations if m==reference and c==cap],axis=0)
        b=np.mean([v for m,s,c,v in evaluations if m=="identifiability" and c==cap],axis=0)
        rng=np.random.default_rng(BOOT);ix=rng.integers(len(a),size=(20000,len(a)))
        dd=(a-b)[ix].mean(1)/a[ix].mean(1)
        rr.append(dict(labels=cap,development_selected_standard=reference,test_groups=len(gr),error_reduction=float((a-b).mean()/a.mean()),lo=float(np.quantile(dd,.025)),
              hi=float(np.quantile(dd,.975)),positive_gate=float((a-b).mean()/a.mean())>=.05 and float(np.quantile(dd,.025))>0))
    table(o/"paired_label_efficiency.csv",rr)
    print("N05",rr,flush=True)

def n04(rows):
    training=[r for r in rows if r["split"]=="Train"]
    panel=read(P146/"manifests/discovery64.json")
    els=sorted({u.split(":")[0] for r in rows for u in r["comp"].split()})
    def simplex(x):
        w={a.split(":")[0]:float(a.split(":")[1]) for a in x.split()}
        return np.array([w.get(e,0)/sum(w.values()) for e in els])
    x=np.asarray([simplex(r["comp"]) for r in training])
    y=np.array([r["prop"] for r in training])
    comp_classes={r["comp"] for r in training}
    recall=[]
    for rt in panel:
        cp=rt["composition"];t=(float(rt["target"]),float(rt["reference_gap"]))
        dist=np.abs(x-simplex(cp)).sum(1)
        off=abs(y-t)/TOL
        rng=np.random.default_rng(int(identity("N04|"+rt["target_id"])[:13],16))
        for m in ("random","composition","property","mixed"):
            if m=="random":z=int(rng.integers(len(x)))
            elif m=="composition":z=int(dist.argmin())
            elif m=="property":z=int(off.mean(1).argmin())
            else:z=int(np.argmin(dist+off.mean(1)))
            recall.append(dict(target=rt["target_id"],comp=cp,method=m,train_prototype=training[z]["id"],prototype_comp=training[z]["comp"],
                     comp_disp=float(dist[z]),e_norm=float(off[z,0]),g_norm=float(off[z,1]),
                     eligible_fixed_composition=cp in comp_classes,exact_comp=cp==training[z]["comp"],label_hit=bool((off[z]<=1).all()),
                     direct_copy=True,new_structure=False))
    table(SEC[4]/"Strong_Baseline_Comparison.csv",recall)
    save(SEC[4]/"retrieval_gate.json",dict(known_train_only=len(training),targets=len(panel),equal_composition_candidates=sum(r["composition"] in comp_classes for r in panel),
           exact_train_cif_overlap_detected=None,guard="P146 archived development panel deliberately disjoint from A by composition; direct retrieval always a copy",
           training_asset_scope="P141 certified snapshot, downloaded 0, no query use of true structure fingerprint"))

def n06(rows):
    from pathlib import Path
    hist=next(EXP.glob("P81_*"))/"manifests/P81_supervised_data_manifest.csv"
    q=list(csv_rows(hist))
    # enumerate candidate columns from the actual headers; only finite literals are labels.
    cols=list(q[0])
    ee=[c for c in cols if c.lower() in ("formation_energy_per_atom","eform","target_formation_energy")]
    gg=[c for c in cols if c.lower() in ("band_gap","gap","band_gap_ev")]
    def finite(v):
        try:return bool(np.isfinite(float(v)))
        except (TypeError,ValueError):return False
    fields=dict(recovered_rows=len(q),columns=cols,eform_columns=ee,gap_columns=gg,sha256=sha(hist))
    if len(ee)==len(gg)==1:
        fields["label_presence"]=dict(Counter(f"{int(finite(r[ee[0]]))}{int(finite(r[gg[0]]))}" for r in q))
    admiss=Counter(f"{int(finite(r['prop'][0]))}{int(finite(r['prop'][1]))}" for r in rows)
    # Verify that observing 0 and not observing it are distinct inputs.
    def pack(value,present,task):
        return tuple(float(z) if m else 0. for z,m in zip(value,present,strict=True))+tuple(int(x) for x in present)+tuple(int(x) for x in task)
    assert pack((-.5,0.),(1,1),(1,1))!=pack((-.5,0.),(1,0),(1,1))
    assert pack((-.5,0.),(1,0),(1,1))!=pack((-.5,0.),(1,0),(1,0))
    save(SEC[6]/"missingness_audit.json",dict(admitted_A_presence=admiss,logged_zero_gap=sum(float(r["prop"][1])==0 for r in rows),
               P81=fields,guard="No authenticated partial A rows; P76R independent energy-only verification excluded from training. Need additional protocol-compatible signed roster",
               zero_vs_unspecified_vs_disabled="PASS",synthetic_test_only=True))

if __name__=="__main__":
    import sys
    todo=sys.argv[1:]
    package=list(gzip_rows(DATA/"codec_rows.jsonl.gz")) if set(todo)-{"n03"} else None
    for key in todo:
        if key=="n03":n03()
        else:locals()[key](package)
