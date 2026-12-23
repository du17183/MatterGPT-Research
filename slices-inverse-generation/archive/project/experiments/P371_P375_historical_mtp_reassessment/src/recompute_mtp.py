"""Rebuild reported MTP counts from archived endpoints and update ledgers."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import math

OUT=Path(__file__).resolve().parents[1]
EX=OUT.parent

def locate(stage):return next(EX.glob(f"P{stage}_*"))
def read(p):return json.loads(Path(p).read_text())
def csvr(p):
    with Path(p).open(newline="") as f:return list(csv.DictReader(f))
def jsonl(p):
    with Path(p).open() as f:return [json.loads(x) for x in f if x.strip()]
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for x in iter(lambda:f.read(1024**2),b""):h.update(x)
    return h.hexdigest()
def write(p,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with Path(p).open("w",newline="") as f:
        w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
def count_joint(rr,metric):
    later=[[] for _ in rr]
    for j,r in enumerate(rr):
        for i in r["assoc"]:
            later[i].append(j)
    remain=set(range(len(rr)))
    out=Counter()
    for i,r in enumerate(rr):
        if not r["reasonable"]:continue
        out["reasonable"]+=1
        pred=r[metric]
        if pred is not None and abs(pred-r["target"])<=.35:out["hits"]+=1
        if i not in remain:continue
        group={i,*later[i]} & remain
        remain-=group
        out["unique"]+=1
        if r["ref"]["common"] is None and "common" not in r["ref_unknown"]:
            out["novel"]+=1
            if any(rr[j]["reasonable"] and rr[j][metric] is not None and abs(rr[j][metric]-rr[j]["target"])<=.35 for j in group):
                out["joint"]+=1
    return out
def check_catalogue(path, n, metrics):
    a=read(path)
    assert len(a)==n and len({r["request"] for r in a})==n
    output=dict(request_ids=tuple(r["request"] for r in a),raw_n=n)
    for m in ("ALIGNN","P0"):
        counts=count_joint(a,m)
        for key in ("unique","novel","reasonable","joint","hits"):
            output[m+"_"+key]=counts[key]
            assert abs(100*counts[key]/n-metrics[m][key])<1e-7,(str(path),m,key,counts[key],metrics[m][key])
    return output
def p45():
    base=locate(45)
    summary=csvr(base/"reports/P45_experiment_summary.csv")
    vals,counts=[],[]
    expected_ids=None
    for r in summary:
        a,d=r["arm"],r["decode"]
        path=base/f"runs/{a}/{d}/outcomes.json"
        rr=read(path)
        ids=[x["request_id"] for x in rr]
        expected_ids = ids if expected_ids is None else expected_ids
        assert len(rr)==int(r["requests"])==300 and len(set(ids))==300 and ids==expected_ids
        for table,raw in (("reasonable","reasonable"),("unique","unique"),("novel","novel_unique"),("syntax","syntax_valid"),
                          ("parsed","parse_ok"),("graph","native_graph_ok")):
            assert int(r[table])==sum(bool(x[raw]) for x in rr),(a,d,table)
        vals.append(dict(r,source=str(path.relative_to(EX)),checkpoint_sha256=rr[0]["weight_sha"],
                         request_identity="PASS",endpoint_recompute="PASS"))
    for a in ("M0","M1","M2","M3","M3K2","M3F","M4"):
        folder=base/"runs"/("M3" if a=="M3F" else a)
        step=0 if a=="M0" else 1775 if a=="M3F" else 2000
        ups=jsonl(folder/"updates.jsonl")[:step] if step else []
        ck=folder/f"step_{step}"/"identities.json"
        proof=read(ck) if ck.is_file() else {}
        if a=="M0":proof={"model_sha":vals[0]["checkpoint_sha256"]}
        note="M3 intermediate same training run" if a=="M3F" else "independent arm on shared training order"
        sums={k:sum(q[k] for q in ups) for k in ("input_tokens","next_labels","future_labels","padded_input_tokens","estimated_train_flops","step_s")}
        assert len(ups)==step
        counts.append(dict(stage=45,seed=42,arm=a,budget="selected",steps=step,warm=0,main=sums["next_labels"],
                           auxiliary_joint=sums["future_labels"],exposures=step*32,estimate_flops=sums["estimated_train_flops"],
                           active_clock_s=sums["step_s"],checkpoint_sha=proof.get("model_sha"),
                           trace=str((folder/"updates.jsonl").relative_to(EX)),notes=note))
    return vals,counts

def exposure(stage, seed, method, logs, budget, sha_value, steps=None):
    data=jsonl(logs/"updates.jsonl") if (logs/"updates.jsonl").is_file() else []
    if (logs/"warmup.jsonl").is_file():
        warmed=jsonl(logs/"warmup.jsonl")
    else:warmed=[x for x in data if x.get("stage")=="warm"]
    train=[x for x in data if x.get("stage")!="warm" and (steps is None or x.get("step",0)<=steps)]
    main=sum(x.get("main_active_tokens",x.get("tokens",0)) for x in train)
    aux=sum(x.get("auxiliary_tokens",0) or 0 for x in train)
    spans=[sum(x.get("span_counts",[0,0])[i] for x in train) for i in range(2)]
    if any(spans):assert sum(spans)==aux
    return dict(stage=stage,seed=seed,arm=method,budget=budget,steps=len(train),warm=len(warmed),main=main,
                auxiliary_joint=aux,auxiliary_warm=sum(x.get("auxiliary_tokens",0) or 0 for x in warmed),
                t_plus_2=spans[0] if any(spans) else "",t_plus_3=spans[1] if any(spans) else "",
                active_clock_s=sum(x.get("gpu_event_s",x.get("cuda_s",0)) for x in train+warmed),
                checkpoint_sha=sha_value,trace=str((logs/"updates.jsonl").relative_to(EX)),
                notes="sum physical update clock includes warmup; excludes calibration and evaluation")

def main():
    vals,exposures=p45()
    write(OUT/"P373_P45_Results.csv",vals)
    base=locate(86)
    tab=[]
    seen=set()
    full=read(base/"test/analysis/metrics.json")
    ids=None
    for r in csvr(base/"reports/P86_experiment_summary.csv"):
        c=r["physical_case"]
        if r["budget"]=="selected" and c not in seen:
            raw=base/f"test/analysis/rows_{c}.json"
            q=check_catalogue(raw,int(r["n"]),full[c]["metrics"])
            seen.add(c)
            if ids is None:ids=q["request_ids"]
            assert ids==q["request_ids"]
            q.pop("request_ids")
            r.update(q,endpoint_recompute="PASS")
        tab.append(r)
        if r["method"] in ("MLE","K2","AdaMTP","SATFormer","MegaEMA","MTPCurriculumReverse") and r["budget"] in ("selected","tokens","clock","clock120"):
            exposures.append(exposure(86,8600,r["method"],base/"training"/r["method"],r["budget"],r["checkpoint_sha256"],int(r["step"])))
    write(OUT/"P373_P86_Results.csv",tab)
    p88=[];p89=[];identities=[]
    for stage, seed, root, selection in [(88,8801,locate(88),None)]+[
            (89,s,locate(89)/"runs"/str(s),"selected") for s in (8901,8902,8903)]:
        fold=root/"test"
        cfg=read(fold/"configs/cases.json")
        full=read(fold/"analysis/metrics.json")
        if stage==88:
            panels={k:v["method"] for k,v in cfg.items()}
        else:
            owners=read(root/"manifests/test_owners.json")
            panels={k:a for a,k in owners["selected"].items()}
        ids=None
        for case, method in panels.items():
            r=cfg[case]
            if stage==88 and method not in {"MLE","K2","AdaMTP","RandomMatched","TypeMatchedRandom","FixedCoverage","StructureAware"}:continue
            proof=read(fold/"generation"/case/"done.json")
            assert proof["weight_sha"]==r["sha256"] and proof["count"]==full[case]["n"]
            q=check_catalogue(fold/f"analysis/rows_{case}.json",proof["count"],full[case]["metrics"])
            if ids is None:ids=q["request_ids"]
            assert ids==q.pop("request_ids")
            out=dict(stage=stage,seed=seed,method=method,case=case,checkpoint_sha256=r["sha256"],
                     raw_source=str((fold/f"analysis/rows_{case}.json").relative_to(EX)),
                     reported_owner_step=r["step"],**q)
            (p88 if stage==88 else p89).append(out)
            if (root/"training"/method/"updates.jsonl").is_file():
                exposures.append(exposure(stage,seed,method,root/"training"/method,"selected",r["sha256"],int(r["step"])))
            if method in {"K2","AdaMTP","FixedCoverage"}:
                path=Path(r["path"])
                same=sha(path)==r["sha256"]
                assert same,path
                identities.append(dict(path=path,stage=stage,seed=seed,method=method,bytes=path.stat().st_size,sha256=r["sha256"],status="PASS"))
    write(OUT/"P373_Raw_P88_P89_Endpoints.csv",p88+p89)
    write(OUT/"P373_MTP_Token_Exposure.csv",exposures)
    write(OUT/"evidence/selected_weight_hashes.csv",identities)
    result={}
    for tag, kit, seeds0 in (("P88",p88,[8801]),("P89",p89,[8901,8902,8903])):
        for s in seeds0:
            rr={z["method"]:100*z["ALIGNN_joint"]/z["raw_n"] for z in kit if z["seed"]==s}
            result[f"{tag}:{s}"]=rr
    (OUT/"evidence/endpoint_recompute.json").write_text(json.dumps(result,indent=2))
    print("PASS: original P45 outcomes, P86 raw endpoint catalogue, P88/P89 raw joint endpoints, physical update ledgers",flush=True)
if __name__=="__main__":main()
