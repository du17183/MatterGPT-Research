"""Split and hash target-only panels and verified parent input artifacts."""
from collections import Counter
import csv
import json
from pathlib import Path
import numpy as np
from data189 import D as PMD, dump, read_rows, sha, stable
R=Path(__file__).resolve().parents[1]
D=R/"data"
OLD=R.parent/"P195_P199_property_conditioned_diffusion"


def read(f):
    return json.loads(f.read_text())


def key(y):
    return tuple(round(float(v),9) for v in y)


def main():
    # Historical files are consumed only by exact identity. Never enumerate P146.
    p=OLD/"SHA256SUMS"
    locked={k.removeprefix("./"):h for (h,k) in (line.split(maxsplit=1) for line in p.read_text().splitlines())}
    required=("src/ar.py","src/conditional.py","src/generation.py","src/evaluation.py",
              "src/analyze.py","data/generation_checkpoint_lock.json","data/generation_panels.json",
              "data/data_receipt.json","data/labels.npz","data/p197_ar/raw.jsonl","data/p197_diff/raw.jsonl",
              "data/p197_ar/evaluation/work/endpoint_records.json","data/p197_diff/evaluation/work/endpoint_records.json",
              "data/P197_MatterGPT_Fair_Comparison_pool_stats.json",
              "reports/P197_Comparison_Readout.md","reports/P199_GO_STOP_Decision.md",
              "reports/P199_Property_Response_Analysis.md","reports/P199_Compute_Cost_Summary.md",
              "reports/P199_Claim_Evidence_Matrix.md","data/training/D1/step12000.pt",
              "data/training/composition/step6000.pt","data/training/AR/step3000.pt",
              "data/training/AR/learning.jsonl","data/training/D1/learning.jsonl",
              "data/training/composition/learning.jsonl","data/historical_assets.json")
    evidence={}
    for k in required:
        v=sha(OLD/k)
        assert v==locked[k],k
        evidence[k]=v
    dump(D/"frozen_parent.json",evidence)
    history=read(OLD/"data/generation_panels.json")
    cohort=list(read_rows())
    labels=np.load(OLD/"data/labels.npz")
    y=labels["y"]
    train=labels["Train"]
    c=np.array([r["composition"] for r in cohort])
    IDs={r["id"]:i for i,r in enumerate(cohort)}
    past=set()
    past_targets=set()
    def include(composition,ys):
        past.add(composition)
        if ys is not None:
            past_targets.add(key(ys))
    for panel in history.values():
        for q in panel:
            include(q["composition"],[q["e"],q["b"]])
            for z in q.get("properties",[]):
                include(q["composition"],[z["e"],z["b"]])
    ex=R.parent
    oldp=(ex/"P180_P184_gauge_feasible_discrete_diffusion/P184_independent_generation/P184_Discovery_Targets.csv",
          ex/"P185_P189_periodic_multiedge_diffusion/data/panel_manifest.csv",
          ex/"P190_P194_node_coverage_constrained_diffusion/data/P190_All_Request_Join.csv",
          ex/"P190_P194_node_coverage_constrained_diffusion/P190_failure_attribution/P190_B1_Calibration_Per_Structure.csv")
    for file in oldp:
        for v in csv.DictReader(file.open()):
            i=IDs.get(v.get("id",v.get("target","")))
            include(v["composition"],y[i] if i is not None else None)
    # Exclude target values of all records sharing any previously used constituent composition.
    for i,s in enumerate(c):
        if s in past:
            past_targets.add(key(y[i]))
    p198=set(q["composition"] for q in history["selection"])
    train_val_comp=set(c[train])
    mean=labels["loc"];scale=labels["scale"]
    ztrain=(y[train]-mean)/scale
    minv=np.quantile(y[train],.01,axis=0)
    maxv=np.quantile(y[train],.99,axis=0)
    rlo,rhi=np.min(y[train],axis=0),np.max(y[train],axis=0)
    def support(v):
        scaled=(np.array(v)-mean)/scale
        dx=np.linalg.norm(ztrain-scaled,axis=1)
        count=int((dx<=.25).sum())
        dist=float(np.partition(dx,63)[63])
        v=np.array(v)
        out=bool(np.any((v<rlo)|(v>rhi))) or dist>1.0
        edge=bool(np.any((v<minv)|(v>maxv)))
        level="exterior" if out else "sparse" if count<8 else "boundary" if edge or count<32 else "interpolation"
        return dict(category=level,neighbors_r025=count,d64=dist,mean_scaled_distance=float(dx.min()))
    used_comp=set(past)
    used_y=set(past_targets)
    def select(split,n,tag):
        out=[]
        for i in sorted(labels[split],key=lambda i:stable("P200 frozen target order",tag,cohort[i]["id"])):
            v=key(y[i])
            if c[i] in used_comp or c[i] in train_val_comp or v in used_y:
                continue
            co=cohort[i]
            out.append(dict(id=co["id"],e=float(y[i,0]),b=float(y[i,1]),
                            support=support(y[i]),cohort=split,composition_audit_sha=stable("heldout identity",co["composition"])))
            used_comp.add(c[i]);used_y.add(v)
            if len(out)==n:
                break
        assert len(out)==n,split
        return out
    factorial=select("Calibration",32,"P200 independent")
    v=select("Validation",12,"P201 fresh Validation")
    independent=select("Calibration",12,"P201 independent")
    def responses(items):
        shuffled=items[3:]+items[:3]
        result=[]
        for q,other in zip(items,shuffled,strict=True):
            e,b=q["e"],q["b"]
            # Determine direction using the empirical train center only.
            e1=e+(.35 if e<=mean[0] else -.35)
            b1=b+(.50 if b<=mean[1] or b<.50 else -.50)
            yrows={
                "correct":[e,b], "energy":[float(e1),b], "gap":[e,float(b1)],
                "joint":[float(e1),float(b1)],"rng_only":[e,b],
                "shuffle":[other["e"],other["b"]],"mean":mean.tolist()}
            mixes=[]
            for j in range(8):
                local=int(stable("p201 marginal y",q["id"],j)[:13],16)%len(train)
                mixes.append(y[train[local]].tolist())
            result.append(q|dict(interventions={k:dict(y=t,support=support(t)) for k,t in yrows.items()},
                                 no_target_mixture=mixes,
                                 shuffle_source=other["id"]))
        return result
    out=dict(factorial=factorial,response=responses(v)+responses(independent),
             historical_replay=[{k:p[k] for k in ("id","e","b")} for p in history["fair"]])
    dump(D/"targets.json",out)
    dump(D/"targets_receipt.json",dict(sha=sha(D/"targets.json"),parent_proofs=evidence,
        historical_exclusion_sources={str(q):sha(q) for q in oldp},used_historical_compositions=len(past),
        used_historical_exact_y=len(past_targets),factorial_n=len(factorial),response_n=len(v)+len(independent),
        composition_fields_visible_to_model=False,training_count=len(train),
        support_policy="Train z-score property space, radius .25; exterior=d64>1 or axis beyond train extrema; sparse=<8 neighbors; boundary=<32 or beyond P1-P99; else interpolation.",
        strata={k:dict(Counter(x.get("support",{}).get("category","historic") for x in vals)) for k,vals in out.items()}))
    print("TARGET LOCK",len(factorial),len(v),len(independent),sha(D/"targets.json"),flush=True)


if __name__=="__main__":
    main()
