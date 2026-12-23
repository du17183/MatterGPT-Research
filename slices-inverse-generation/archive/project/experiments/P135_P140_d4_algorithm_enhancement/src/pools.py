"""Join frozen raw requests to metrics, preserve each distinct K=8 cohort."""
from collections import Counter,defaultdict
from math import gcd
from pathlib import Path
from time import perf_counter

from shared import DATA,ROOT,DIRS,read,dump,csv_write,emit_gzip,sha,textsha,arm,A


def comp_key(s):
    a=[]
    for item in s.replace("|"," ").split():
        e,n=item.split(":")
        a.append((e,int(n)))
    div=gcd(*(n for _,n in a))
    return "|".join(f"{e}:{n//div}" for e,n in sorted(a))


def exact_condition(row):
    return "|".join([comp_key(row["composition"]),row["system"],float(row["target"]).hex(),
                     float(row["reference_gap"]).hex()])


def classify(n,stage,policy):
    if n in (115,116):
        return policy,"MLE"
    if n==111:
        return "C2","MLE-P111"
    return "C2",policy


def make():
    start=perf_counter()
    for n in A:arm(n).mkdir(exist_ok=True)
    paths=[]
    all_=[]
    meta=[]
    checkpoints=[]
    for no in (111,112,113,115,116):
        for l in (DIRS[no]/"manifests").glob("*lock.json"):
            d=read(l)
            for x in d.get("models",[]):
                if isinstance(x,dict) and "sha256" in x: checkpoints.append({"source":str(l),"model":x})
        for p in sorted((DIRS[no]/"data").glob("*/pools.json")):
            stage=p.parent.name
            cohort=f"P{no}/{stage}"
            pool=read(p)
            src=p.parent/"generated.json"
            if not src.is_file():
                paths.append(dict(cohort=cohort,state="NO_RAW_GENERATED",path=str(p),pools=len(pool)))
                continue
            gen=read(src)
            g={}
            for r in gen:
                k=r.get("record_id",r.get("request_id"))
                if k in g:raise ValueError(("repeated raw ID",cohort,k))
                g[k]=r
            eligible=[a for a in pool if len(a["rows"])==8]
            paths.append(dict(cohort=cohort,path=str(p),pool_sha=sha(p),raw=str(src),raw_sha=sha(src),pools_all=len(pool),
                 pools_K8=len(eligible),raw_records=len(gen),alias="P115 C2 conceptual arm resolved to P113 MLE" if no in (113,115) else ""))
            for q in eligible:
                decode,model=classify(no,stage,q["policy"])
                key=(cohort,decode,model,q["target_id"],q["seed"])
                rs=q["rows"]
                assert all(r["target_id"]==q["target_id"] and int(r["draw"])==i for i,r in enumerate(rs))
                comp=comp_key(rs[0]["composition"])
                cond=exact_condition(rs[0])
                assert len(q["distance"])==len(q["angle_distance"])==8
                for i,a in enumerate(rs):
                    src_=g[a["id"]]
                    assert src_["target_id"]==q["target_id"] and src_["draw_index"]==i and src_["sampling_seed"]==q["seed"],(key,i)
                    a |= dict(slices_tokens=src_["token_ids"],slices=src_["slices"],prompt=src_["prompt"],
                              request_id=src_["request_id"],rng=src_["rng"],tape_sha256=src_.get("tape_sha256"),
                              generation_cost=src_.get("completion_s"),physical_evaluation_status="NOT_LINKED")
                idx=textsha(repr(key))[:24]
                out=q | dict(pool_id=idx,cohort=cohort,decode=decode,model=model,condition_key=cond,comp_key=comp)
                all_.append(out)
    phys={r["candidate"]:r for r in __import__("shared").csv_read(DIRS[117]/"P117_Relaxation_Results.csv")}
    discovery={q["comp_key"] for q in all_ if q["cohort"]=="P116/test" and q["decode"]=="C2"}
    unique_ids=set()
    for q in all_:
        key=q["pool_id"]
        if key in unique_ids:raise ValueError(("duplicate pool",key))
        unique_ids.add(key)
        cohort,model=q["cohort"],q["model"]
        comp=q["comp_key"]
        if cohort=="P116/test":
            fold="discovery"
        elif comp in discovery:
            fold="historical_excluded_for_overlap"
        elif int(textsha("P135|calibration|"+comp)[:12],16)%10<2:
            fold="calibration"
        else:
            fold="train"
        q["fold"]=fold
        for r in q["rows"]:
            p=phys.get(r["id"])
            if p:
                assert p["cif_sha256"]==r["cif_sha"], r["id"]
                r["physical_evaluation_status"]=p["status"]
        meta.append(dict(pool_id=key,cohort=cohort,model=model,decode=q["decode"],target_id=q["target_id"],
                         seed=q["seed"],condition_key=q["condition_key"],composition=comp,fold=fold,
                         ids=[r["id"] for r in q["rows"]],valid=sum(r["valid"] for r in q["rows"]),
                         fingerprint=sum(bool(r["fingerprint"]) for r in q["rows"])))
    by_fold=defaultdict(set)
    by_cond=defaultdict(set)
    for q in all_:
        if not q["fold"].startswith("historical_excluded"):
            by_fold[q["fold"]].add(q["comp_key"])
            by_cond[q["fold"]].add(q["condition_key"])
    for k in by_fold:
        for j in by_fold:
            if j!=k:
                assert not (by_fold[k] & by_fold[j] or by_cond[k] & by_cond[j])
    csv_write(DATA/"pool_manifest.csv",meta)
    emit_gzip(DATA/"authenticated_pools.jsonl.gz",all_)
    dump(DATA/"pool_sources.json",dict(inputs=paths,models=checkpoints,stats={str(k):v for k,v in Counter((r["cohort"],r["decode"],r["model"],r["fold"]) for r in all_).items()},
        count=len(all_),requests=8*len(all_),cpu_wall_s=perf_counter()-start,final="UNPOPULATED, candidates require a separately locked unseen target panel"))
    print("POOL JOIN",len(all_),8*len(all_),{k:len(v) for k,v in by_fold.items()},flush=True)


if __name__=="__main__":
    make()
