"""Replay the historical sampler with an observation hook, and use Train-only residual fits."""
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import json
import numpy as np
import torch
from conditional import R,D,PMD,load_inputs
from data189 import OLD,dump,read_rows,sha,seed,write_csv
from pmd189 import group_ids
from sample189 import dense_generate, model_for
import sample184


def history():
    torch.set_num_threads(2)
    # Frozen runtime contains two unnecessary CUDA barriers in this pure CPU math function.
    # Clone its source and remove only those barriers, avoiding a global monkeypatch.
    import inspect
    src = inspect.getsource(dense_generate).replace("        torch.cuda.synchronize()\n", "")
    scope = dict(inspect.unwrap(dense_generate).__globals__)
    exec(compile(src, "<sample189 CPU barriers removed>", "exec"),scope)
    dense_cpu=scope["dense_generate"]
    panel=json.loads((D/"panels.json").read_text())["validation"]
    labels=np.load(D/"labels.npz")
    aa=np.load(PMD/"channels.npz")["atoms"]
    historical=np.load(OLD/"data/graphs.npz")["raw"]
    outcomes,trace,refs=[],[],[]
    begin=perf_counter()
    for arm,step in [("B1_historical",2000),("M0",24000),("C1",24000),("C2_random",24000)]:
        model,digest=model_for(arm,step,"cpu")
        for t in panel:
            idx=t["row"]
            atom=aa[idx][aa[idx]>0].tolist()
            if arm in ("B1_historical","M0"):
                # The hook calls only the linear presence readout on detached hidden states.
                # Forward state and RNG are unchanged. No sampling or replacement output in hook.
                def observe(mod,inputs,h):
                    (a,x,r)=inputs
                    hidden=x[...,0].eq(-2)
                    probs=mod.present(h).softmax(-1)[...,1]
                    for j in range(len(x)):
                        trace.append(dict(arm=arm,target=t["id"],draw=j,noise=float(r[j]),
                                          positive=int(x[j,:,0].ge(0).sum()),null=int(x[j,:,0].eq(-1).sum()),
                                          masked=int(hidden[j].sum()),
                                          positive_mass=float(probs[j,hidden[j]].mean())))
                hook=model.register_forward_hook(observe)
                try:
                    preds=sample184.generate(model,atom,"P195-"+t["id"],8,"B1",4)
                finally:
                    hook.remove()
                with torch.inference_mode():
                    a=torch.tensor(aa[idx:idx+1]).long()
                    x=torch.tensor(historical[idx:idx+1]).long()
                    g=torch.Generator().manual_seed(seed("p195 reference tape",t["id"]))
                    u=torch.rand(x.shape[:-1],generator=g)
                    for q in range(8,0,-1):
                        r=q/8
                        mask=u<r
                        xt=torch.where(mask.unsqueeze(-1),-2,x)
                        h=model(a,xt,torch.tensor([r]))
                        probs=model.present(h).softmax(-1)[...,1]
                        refs.append(dict(arm=arm,target=t["id"],draw=0,noise=r,
                            positive=int(xt[...,0].ge(0).sum()),null=int(xt[...,0].eq(-1).sum()),masked=int(mask.sum()),
                            positive_mass=float(probs[mask].mean()),brier=float((probs[mask]-x[...,0].ge(0)[mask].float()).square().mean())))
            else:
                preds=dense_cpu(model,atom,"P195-"+t["id"],8,arm,4)
            for rec in preds:
                outcomes.append(dict(arm=arm,sha=digest,target=t["id"],nodes=len(atom),seed=rec["sampling_seed"],
                    status=rec["status"],count=len(rec["graph"]),proposals=rec["proposals"],duplicates=rec["reject_dup"],
                    coverage=len({int(i) for u,v,_ in rec["graph"] for i in (u,v)}),forwards=rec["physical_batch_forwards"]))
    write_csv(D/"P195_requests.csv",outcomes)
    write_csv(D/"P195_reverse_states.csv",trace)
    write_csv(D/"P195_corrupted_states.csv",refs)
    dump(D/"P195_receipt.json",dict(wall_s=perf_counter()-begin,requests=len(outcomes),reference_rows=len(refs),
                                  dense_code_sha=sha(Path(inspect.getsourcefile(inspect.unwrap(dense_generate)))),
                                  slots=129,proposals=8,steps=8))

def residual():
    from scipy.stats import spearmanr
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import GroupKFold
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    rows=list(read_rows())
    label=np.load(D/"labels.npz")
    y=label["y"]
    tr,va=label["Train"],label["Validation"]
    atoms=np.load(PMD/"channels.npz")["atoms"]
    maxa=atoms.max()+1
    fractions=np.stack([np.bincount(a[a>0],minlength=maxa) for a in atoms]).astype(float)
    n=fractions.sum(1,keepdims=True)
    fractions/=n
    cs=np.array([r["composition"] for r in rows])
    from sklearn.preprocessing import PolynomialFeatures
    # Composition-only pairwise fractions. Fixed alpha; held-out groups split before fitting.
    composition=np.column_stack([fractions[:,1:],n])
    def composition_model(xx,yy):
        return make_pipeline(PolynomialFeatures(2,include_bias=False), Ridge(alpha=4.)).fit(xx,yy)
    fhat=np.full(y.shape,np.nan)
    for train,test in GroupKFold(5).split(tr,groups=cs[tr]):
        fhat[tr[test]]=composition_model(composition[tr[train]],y[tr[train]]).predict(composition[tr[test]])
    fhat[va]=composition_model(composition[tr],y[tr]).predict(composition[va])
    assert np.isfinite(fhat[np.r_[tr,va]]).all()
    graphs=[]
    for r in rows:
        ed=r["native_edges"]
        ns=len(r["atoms"])
        deg=np.bincount([v for u,w,t in ed for v in (u,w)],minlength=ns)
        edge=np.array([np.count_nonzero(t) for _,_,t in ed])
        ga=np.bincount(edge,minlength=4)/max(len(ed),1)
        chemistry=np.zeros((maxa,4))
        for u,v,t in ed:
            j=np.count_nonzero(t)
            for k in (u,v):
                chemistry[atoms[len(graphs),k],j]+= 1/ns
        graphs.append(np.r_[len(ed)/ns,deg.mean(),deg.std(),deg.min(),deg.max(),ga,chemistry.ravel()])
    features=np.array(graphs)
    rg=make_pipeline(StandardScaler(),Ridge(alpha=12.)).fit(features[tr],(y-fhat)[tr])
    val_prediction=rg.predict(features[va])
    np.savez_compressed(D/"residual_train_validation.npz", index=np.r_[tr,va],
                        fhat=fhat[np.r_[tr,va]],validation_prediction=val_prediction)
    reports={}
    seen=defaultdict(list)
    for j,v in enumerate(va):
        seen[cs[v]].append(j)
    pairs=[]
    # Exactly one fixed SHA-selected pair per repeated composition prevents multiplicity weighting.
    for grp,index in seen.items():
        if len(index)>=2:
            j,k=sorted(index,key=lambda i:seed("p198 repeat",rows[va[i]]["id"]))[:2]
            pairs.append(dict(composition=grp, y=(y[va[j]]-y[va[k]]).tolist(),
                              pred=(val_prediction[j]-val_prediction[k]).tolist(),a=rows[va[j]]["id"],b=rows[va[k]]["id"]))
    assert len(pairs)>0
    yy,pp=np.array([p["y"] for p in pairs]),np.array([p["pred"] for p in pairs])
    u=np.random.default_rng(195199).integers(0,len(pairs),(20000,len(pairs)))
    for j,name in enumerate(("energy","bandgap")):
        null=yy[:,j]**2
        diff=null-(yy[:,j]-pp[:,j])**2
        r2=diff.mean()/null.mean()
        rho=spearmanr(yy[:,j],pp[:,j])
        reports[name]=dict(
            composition_validation_explained=1-np.mean((y[va,j]-fhat[va,j])**2)/np.var(y[va,j]),
            paired_observed_mean_absolute=float(np.abs(yy[:,j]).mean()),pair_count=len(pairs),
            within_pair_r2=float(r2),mse_reduction_ci=np.quantile(diff[u].mean(1),[.025,.975]).tolist(),
            within_pair_spearman=float(rho.statistic),within_pair_spearman_p=float(rho.pvalue))
    dump(D/"P198_residual_receipt.json",dict(metrics=reports,fit="composition fractions quadratic ridge grouped 5-fold; topology linear ridge on OOF residual",
            features="degree, growth gain-count histogram, chemically attributed incident edge gains",
            gate=any(v["within_pair_r2"]>0 and v["mse_reduction_ci"][0]>0 and v["within_pair_spearman"]>0
                     for v in reports.values())))
    dump(D/"P198_residual_pairs.json",pairs)


if __name__=="__main__":
    import sys
    {"history":history,"residual":residual}[sys.argv[1]]()
