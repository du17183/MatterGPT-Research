"""Check dual proxies on original CIF identity without reconstructing references."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
A=ROOT/"P225_shared_audit"
OUT=ROOT/"data/reference_calibration"
SNAPSHOT=E/"P141_P145_transformer_property_learning/data/dataset_A_snapshot.jsonl.gz"

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        while block:=f.read(1<<20):
            h.update(block)
    return h.hexdigest()

def write(path,content):
    with path.open("x") as f:
        json.dump(content,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")

def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def prepare():
    from pymatgen.core import Structure
    assert digest(SNAPSHOT)=="295da570b19d8a62632af7e82c96b8fbda0022029178ec54ace99e750ef16484"
    manifest = {row["material_id"]:(tier,row) for tier in ("Train","Validation") for row in rows(A/f"{tier}_manifest.csv")}
    entries=defaultdict(list)
    with gzip.open(SNAPSHOT,"rt") as f:
        for q in map(json.loads,f):
            if q["id"] in manifest:
                tier,m = manifest[q["id"]]
                if q["cif_sha"]!=m["cif_sha256"] or not q.get("source_cif_path") or q.get("source_cif_row") is None:
                    raise ValueError(f"Missing trusted source identity for {q['id']}")
                entries[tier].append((q,m))
    chosen={}
    for tier,count in (("Train",192),("Validation",96)):
        limits={False:count-count*2//5,True:count*2//5}
        seen=set()
        picked=[]
        for q,m in sorted(entries[tier],key=lambda a:hashlib.sha256(("p225-cif-reference-v1"+a[0]["id"]).encode()).hexdigest()):
            g=bool(q["prop"][1]>.2)
            if m["reduced_composition_identity"] in seen or not limits[g]:
                continue
            seen.add(m["reduced_composition_identity"])
            limits[g]-=1
            picked.append(q)
        assert len(picked)==count
        chosen[tier]=picked
    wanted=defaultdict(dict)
    for tier,qq in chosen.items():
        for q in qq:
            wanted[q["source_cif_path"]][int(q["source_cif_row"])]=(tier,q)
    OUT.mkdir()
    loc=OUT/"original_cif"
    loc.mkdir()
    status=[]
    paths={}
    for f,source in wanted.items():
        p=E.parent/f
        assert p.resolve().is_relative_to(E.parent)
        paths[str(p)]=digest(p)
        offsets=set(source)
        with p.open(newline="") as h:
            for i,r in enumerate(csv.DictReader(h)):
                if i not in source:
                    continue
                offsets.remove(i)
                tier,q=source[i]
                assert str(r["material_id"])==str(q["material"])
                assert abs(float(r["formation_energy_per_atom"])-q["prop"][0])<1e-10
                assert abs(float(r["band_gap"])-q["prop"][1])<1e-10
                assert hashlib.sha256(r["cif"].encode()).hexdigest()==q["cif_sha"]
                cp=loc/(q["id"]+".cif")
                with cp.open("x",newline="") as out:
                    out.write(r["cif"])
                assert digest(cp)==q["cif_sha"]
                out=dict(id=q["id"],tier=tier,composition=manifest[q["id"]][1]["reduced_composition_identity"],
                    source_cif=f,source_cif_row=i,cif=str(cp),cif_sha256=q["cif_sha"],reference=q["prop"])
                try:
                    model=Structure.from_file(cp)
                    sj=cp.with_suffix(".json")
                    write(sj,model.as_dict())
                    out.update(structure_json=str(sj),structure_sha256=digest(sj),status="READY")
                except (ValueError,RuntimeError,TypeError,KeyError,IndexError) as exc:
                    out.update(status="PARSE_FAILED",error=repr(exc))
                status.append(out)
        assert not offsets
    assert len(status)==288 and len({r["composition"] for r in status})==288
    write(OUT/"manifest.json",dict(rows=status,source_csv_sha=paths,snapshot_sha=digest(SNAPSHOT)))

def predict():
    import os
    import properties110
    assert os.environ.get("CUDA_VISIBLE_DEVICES")==""
    manifest=json.loads((OUT/"manifest.json").read_text())
    tasks=[r for r in manifest["rows"] if r["status"]=="READY"]
    began=perf_counter()
    with (OUT/"predictions.jsonl").open("x",buffering=1) as f:
        with ProcessPoolExecutor(max_workers=4,initializer=properties110.setup) as p:
            for r,out in zip(tasks,p.map(properties110.job,tasks,chunksize=1),strict=True):
                f.write(json.dumps(out|{"id":r["id"]},allow_nan=False)+"\n")
    write(OUT/"predict_receipt.json",dict(seconds=perf_counter()-began,n=len(tasks),workers=4,
         sha=digest(OUT/"predictions.jsonl")))

def analyze():
    import numpy as np
    from sklearn.linear_model import Ridge,HuberRegressor
    from sklearn.neural_network import MLPRegressor
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import KFold
    from sklearn.pipeline import make_pipeline
    manifest=json.loads((OUT/"manifest.json").read_text())["rows"]
    predictions={r["id"]:r for r in map(json.loads,(OUT/"predictions.jsonl").open())}
    keep={k:[] for k in ("Train","Validation")}
    failed=[]
    for r in manifest:
        p=predictions.get(r["id"],{})
        if p.get("eform") is None or p.get("gap") is None:
            failed.append(r|dict(prediction=p))
            continue
        assert p["cif_sha256"]==r["cif_sha256"] and p["structure_sha256"]==r["structure_sha256"]
        keep[r["tier"]].append((r,p))
    train,val=keep.values()
    xt=np.array([[p["eform"],p["gap"]] for r,p in train])
    xv=np.array([[p["eform"],p["gap"]] for r,p in val])
    yt=np.array([r["reference"] for r,p in train])
    yv=np.array([r["reference"] for r,p in val])
    result={"raw":xv}
    rng=np.random.default_rng(225246)
    indices=rng.integers(0,len(yv),size=(20000,len(yv)))
    cv=KFold(n_splits=5,shuffle=True,random_state=225246)
    oof=np.empty_like(yt)
    for ii,jj in cv.split(xt):
        fit=make_pipeline(StandardScaler(),Ridge(alpha=3)).fit(xt[ii],yt[ii])
        oof[jj]=fit.predict(xt[jj])
    residual=yt-oof
    heter=np.column_stack([np.maximum(.02,np.exp(make_pipeline(StandardScaler(),Ridge(alpha=3)).fit(
        xt,np.log(np.abs(residual[:,j])+.02)[:,None]).predict(xv).ravel())) for j in range(2)])
    interval={}
    for name in ("linear","huber","mlp","weighted_linear"):
        aa=[]
        for j in range(2):
            if name=="huber":
                f=make_pipeline(StandardScaler(),HuberRegressor(epsilon=1.35,alpha=.01,max_iter=300))
            elif name=="mlp":
                f=make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(16,),alpha=.01,
                    max_iter=400,solver="lbfgs",random_state=22501+j))
            else:
                f=make_pipeline(StandardScaler(),Ridge(alpha=3))
            if name=="weighted_linear":
                hs=make_pipeline(StandardScaler(),Ridge(alpha=3)).fit(xt,np.log(abs(residual[:,j])+.02))
                inv=1/np.exp(np.clip(hs.predict(xt),-4,2))**2
                w=np.clip(inv/np.median(inv),.25,4.)
                f.fit(xt,yt[:,j],ridge__sample_weight=w)
            else:
                f.fit(xt,yt[:,j])
            aa.append(f.predict(xv))
        result[name]=np.column_stack(aa)
    metrics={}
    for label,p in result.items():
        diff=np.abs(xv-yv)-np.abs(p-yv)
        stat=diff[indices].mean(1)
        metrics[label]=dict(mae=np.abs(p-yv).mean(0).tolist(),improvement=diff.mean(0).tolist(),
            ci=np.quantile(stat,[.025,.975],axis=0).T.tolist(),
            relative_improvement=(diff.mean(0)/abs(xv-yv).mean(0)).tolist(),
            near_window=(abs(p-yv)<=np.array([.35,.50])).all(1).sum().item()/96)
    cov=np.cov(residual.T)
    for j,n in enumerate(("eform","gap")):
        u=np.abs((result["linear"]-yv)[:,j])/heter[:,j]
        interval[n]=dict(mean_scale=float(heter[:,j].mean()),within_2_scale=float((u<=2).mean()))
    write(OUT/"calibration.json",dict(trained=192,validation=96,n_train_finite=len(train),n_val_finite=len(val),
      failed=len(failed),metrics=metrics,conditional_scale_diagnostic=interval,oof_residual_covariance=cov.tolist(),
      inference_overlap_to_ALIGNN_training="unknown",not_generated=True))
    write(OUT/"failures.json",failed)

if __name__=="__main__":
    {"prepare":prepare,"predict":predict,"analyze":analyze}[sys.argv[1]]()
