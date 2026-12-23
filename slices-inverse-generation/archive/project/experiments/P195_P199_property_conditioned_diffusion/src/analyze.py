"""Identified candidate joins, frozen choices, and target-level paired intervals."""
from collections import defaultdict, Counter
from time import monotonic
from itertools import combinations
import argparse
import csv
import json
import math
import numpy as np

from conditional import D,R
from data189 import dump,sha,write_csv

REPORT=R/"reports"


def read(p):
    return json.loads(p.read_text())


def rows(p):
    return [json.loads(line) for line in p.open()]


def interval(values, seed=195199):
    a=np.array(values,dtype=float)
    a=a[np.isfinite(a)]
    if not len(a):
        return None,None,None,0
    g=np.random.default_rng(seed)
    if len(a)<2:
        return float(a.mean()),None,None,len(a)
    repl=a[g.integers(0,len(a),(20000,len(a)))].mean(1)
    lo,hi=np.quantile(repl,[.025,.975])
    return float(a.mean()),float(lo),float(hi),len(a)


def estimate(where,field):
    return np.mean([q[field] for q in where if q[field] is not None]) if any(
           q[field] is not None for q in where) else None


def property_rows(tag):
    d=D/tag/"evaluation/work"
    pr={r["structure_sha256"]:r for r in rows(d/"alignn/predictions.jsonl")}
    output=[]
    for r in read(d/"endpoint_records.json"):
        g=r["geometry"]
        rr=pr[g["structure_sha256"]] if g["valid"] else {}
        output.append(dict(r,eform=rr.get("eform"),gap=rr.get("gap")))
    return output


def slopes(tag):
    v=property_rows(tag)
    group=defaultdict(dict)
    for r in v:
        group[(r["arm"],r["step"],r["task"],r["comp_group"],r["draw_index"])][r["axis"],r["phase"]]=r
    effects=defaultdict(list)
    for (arm,step,task,comp,draw),pred in group.items():
        base=pred.get(("base",None))
        if base is None:
            continue
        for (axis,phase),r in pred.items():
            if axis not in ("E","B"):
                continue
            change=r["condition"]["formation_energy_per_atom"]-base["condition"]["formation_energy_per_atom"] if axis=="E" else r["reference_gap"]-base["reference_gap"]
            assert change!=0
            field="eform" if axis=="E" else "gap"
            other="gap" if axis=="E" else "eform"
            own=(r[field]-base[field])/change if r[field] is not None and base[field] is not None else None
            cross=(r[other]-base[other])/change if r[other] is not None and base[other] is not None else None
            key=arm,step,task,comp,axis,phase
            effects[key].append(dict(own=own,cross=cross,support=r["support"],
                                    kept=bool(r["geometry"]["valid"]),base_kept=bool(base["geometry"]["valid"]),
                                    draw_index=draw))
    out=[]
    for (arm,step,task,comp,axis,phase),res in effects.items():
        if not len(res)==8:
            raise ValueError(f"incomplete pool {arm,step,comp,axis,phase}")
        out.append(dict(arm=arm,step=step,task=task,comp=comp,axis=axis,phase=phase,
            support=res[0]["support"],own=estimate(res,"own"),cross=estimate(res,"cross"),
            pair_count=sum(q["own"] is not None for q in res),valid=sum(q["kept"] for q in res)/len(res),
            base_valid=sum(q["base_kept"] for q in res)/len(res)))
    write_csv(D/tag/"target_slopes.csv",out)
    return out


def checkpoint_choice():
    tag="p196_val"
    v=slopes(tag)
    locked=read(D/tag/"structural_grid.json")
    selections={"D0":min(locked["eligible"]["D0"]),"AR":read(D/"p197_ar_choice.json")["AR"]}
    components=defaultdict(list)
    for r in v:
        components[(r["step"],r["axis"])].append(r["own"])
    summary=[]
    for step in locked["eligible"]["D1"]:
        e=interval([x for x in components[(step,"E")] if x is not None])
        b=interval([x for x in components[(step,"B")] if x is not None])
        score=float(np.mean([e[0],b[0]])) if min(e[3],b[3])>=4 else None
        summary.append(dict(step=step,E=e,B=b,score=score))
    expected=[q for q in summary if q["score"] is not None and q["score"]>0]
    selections["D1"]=max(expected,key=lambda v:(v["score"],-v["step"]))["step"] if expected else min(locked["eligible"]["D1"])
    dump(D/"generation_checkpoint_lock.json",dict(selections=selections,measured=summary,structure_grid=locked,
        response_used=bool(expected),alternatives="P196 validated frozen P96+ALIGNN; earliest structurally eligible if no positive response or property coverage inadequate",
        source_sha=sha(D/tag/"target_slopes.csv")))
    print(selections,"scores",summary,flush=True)


def summary_univariate(pool,raw,ids):
    from select111 import measure
    q=measure(pool,ids,len(raw))
    retained=[pool["rows"][i] for i in ids]
    q["qualified_unique"]= len({v["e3"] for v in retained if v["valid"] and v["joint"]})/len(ids)
    # Report matching-geometry only within an identical generated composition,
    # deduplicated by frozen structure-matcher IDs.
    d=pool["distance"]
    ds=[]
    ii=[i for i in ids if pool["rows"][i]["valid"] and pool["rows"][i]["fingerprint"]]
    for j,k in combinations(ii,2):
        a,b=pool["rows"][j],pool["rows"][k]
        if a["composition"]==b["composition"] and a["e3"]!=b["e3"]:
            ds.append(d[j][k])
    q["within_composition_diversity"]=float(np.mean(ds)) if ds else None
    q["within_composition_pairs"]=len(ds)
    return q


FIELDS=("valid","parsed","native","relax","eform_hit","gap_hit","joint","unique_ratio","qualified_unique",
        "eform_mae","gap_mae","within_composition_diversity","eform_hit_if_valid","gap_hit_if_valid","joint_hit_if_valid")


def study(tags,file):
    from select111 import take
    summaries=[]
    operations=[]
    chosen=[]
    compute=[]
    for tag in tags:
        q=D/tag
        endpoint=read(q/"evaluation/work/endpoint_records.json")
        pools=read(q/"pools.json")
        by={}
        for k in endpoint:
            by.setdefault(k["target_id"],[]).append(k)
        receipt=read(q/"evaluation/work/geometry_receipt.json")
        timing={k:read(q/f"evaluation/work/{k}/receipt.json")["wall_s"] for k in ("p0","alignn")}
        proxy_cost={}
        for k in timing:
            proxy_cost[k]={r["structure_sha256"]:r["eval_wall_s"] for r in rows(q/f"evaluation/work/{k}/predictions.jsonl")}
        met=read(q/"metric_receipt.json")
        meta={}
        selector=defaultdict(float)
        for p in pools:
            orig=sorted(by[p["target_id"]],key=lambda v:v["draw_index"])
            assert len(orig)==8 and all(r["row_id"]==k["id"] for r,k in zip(orig,p["rows"],strict=True))
            first=orig[0]
            grp=(first["task"],first["arm"])
            m=meta.setdefault(grp,dict(model_s=0.,generation_secs=0.,comp_s=0.,proxy_s=defaultdict(float),
                                      forward=0,physical_comp=0,requests=0,pools=0))
            for r in orig:
                m["model_s"]+=r["generation_share_s"]
                m["generation_secs"]+=r["completion_s"]
                m["comp_s"]+=r["composition_share_s"]
                m["requests"]+=1
                sid=r["geometry"]["structure_sha256"]
                if sid is not None and r["geometry"]["valid"]:
                    for k in timing:
                        m["proxy_s"][k]+=proxy_cost[k][sid]
            m["forward"]+=first["forward_calls"]
            m["physical_comp"]+=first["physical_comp_forwards"]
            m["pools"]+=1
            for mode in ("RAW","D2","D4"):
                t=monotonic()
                if mode=="RAW":
                    ids=list(range(8));why=[]
                else:
                    ids,why=take(p["rows"],p["distance"],mode,3,p["seed"],p["target_id"])
                selector[(grp,mode)]+=monotonic()-t
                v=summary_univariate(p,orig,ids)
                info={k:first[k] for k in ("arm","task","step","axis","phase","support","comp_group")}
                operations.append(info|{k:v[k] for k in FIELDS}|dict(selection=mode,n_out=len(ids),
                    unique_n=v["e3_unique"],qualified_unique_n=round(v["qualified_unique"]*len(ids)),
                    within_composition_pairs=v["within_composition_pairs"],actual_target=p["target_id"]))
                for pos in ids:
                    chosen.append(info|dict(selection=mode,index=pos,request=orig[pos]["row_id"],
                                            structure_match_id=p["rows"][pos]["e3"],
                                            joint=p["rows"][pos]["joint"],valid=p["rows"][pos]["valid"],choice=why))
        for (task,arm),m in meta.items():
            arm_geom=receipt.get("arm_wall",{}).get(task+":"+arm,{}).get("wall_s")
            proxy_est=sum(timing[k]*m["proxy_s"][k]/max(sum(proxy_cost[k].values()),1e-10) for k in timing)
            metric_est=met["seconds"]*m["requests"]/len(endpoint)
            for let in ("RAW","D2","D4"):
                z=[r for r in operations if r["task"]==task and r["arm"]==arm and r["selection"]==let]
                qs=sum(v["qualified_unique_n"] for v in z)
                est=m["generation_secs"]+(arm_geom or 0)+proxy_est+metric_est+selector[((task,arm),let)]
                compute.append(dict(task=task,arm=arm,selection=let,**m,arm_geom_wall_s=arm_geom,
                     proxy_wall_allocated_s=proxy_est,metric_wall_allocated_s=metric_est,
                     selector_wall_s=selector[((task,arm),let)],excluded_warm_s=receipt["warm_s"],
                     pipeline_wall_est_s=est,qual_unique=qs,qual_unique_per_min_est=60*qs/est if est>0 else None))
    by_mode=defaultdict(list)
    for r in operations:
        if r["axis"]=="base":
            by_mode[(r["task"],r["arm"],r["selection"])].append(r)
    for (task,arm,selection), rr in sorted(by_mode.items()):
        item=dict(task=task,arm=arm,selection=selection,targets=len(rr),output_requests=sum(r["n_out"] for r in rr))
        cost=[c for c in compute if c["task"]==task and c["arm"]==arm and c["selection"]==selection]
        if len(cost)==1:
            item["qual_unique_per_min_est"]=cost[0]["qual_unique_per_min_est"]
        for k in FIELDS:
            v=interval([r[k] for r in rr if r[k] is not None])
            item.update({k:v[0],k+"_lo":v[1],k+"_hi":v[2],k+"_n":v[3]})
        summaries.append(item)
    print("STUDY",file,len(operations),len(summaries),flush=True)
    dump(D/f"{file}_pool_stats.json",operations)
    dump(D/f"{file}_choices.json",chosen)
    dump(D/f"{file}_compute.json",compute)
    write_csv(REPORT/f"{file}.csv",summaries)
    comp=[]
    contrasts=[("A","D1","D0"),("A","D1","D0eq"),("A","D2","D1"),("A","AR_C2","AR_C0"),("A","D1","AR_C2"),
               ("A","D2","AR_C2"),("B","D3","AR_C2"),("B","AR_C2","AR_C0")]
    for task,test,control in contrasts:
        for mode in ("RAW","D2","D4"):
            test_rows={r["comp_group"]:r for r in by_mode.get((task,test,mode),[])}
            control_rows={r["comp_group"]:r for r in by_mode.get((task,control,mode),[])}
            if not test_rows or not control_rows:continue
            assert test_rows.keys()==control_rows.keys()
            for k in FIELDS:
                delta=[test_rows[t][k]-control_rows[t][k] for t in sorted(test_rows)
                       if test_rows[t][k] is not None and control_rows[t][k] is not None]
                est,lo,hi,n=interval(delta)
                comp.append(dict(task=task,test=test,control=control,selection=mode,metric=k,delta=est,lo=lo,hi=hi,pairs=n))
    if comp:
        write_csv(REPORT/f"{file}_paired.csv",comp)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("select","study","slopes"))
    parser.add_argument("tail",nargs="*")
    ag=parser.parse_args()
    if ag.action=="select":checkpoint_choice()
    elif ag.action=="slopes":slopes(ag.tail[0])
    else:study(ag.tail[1:],ag.tail[0])
