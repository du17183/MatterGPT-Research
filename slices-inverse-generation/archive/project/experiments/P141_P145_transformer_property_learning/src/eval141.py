"""Run the frozen endpoint evaluation without reusing reconstructed structures on mismatched identities."""
from collections import Counter, defaultdict
import sys

import numpy as np

from p141core import DATA, ROOT, SUB, identity, composition, read, save, table, sha


def assemble(stage):
    home=DATA/stage
    rows=[]
    courses=[]
    for r in sorted(home.glob("*_outputs.json")):
        arm=r.name[:-len("_outputs.json")]
        a=read(r)
        rec=read(home/(arm+"_receipt.json"))
        assert len(a)==rec["requests"] and all(s["policy"]==arm for s in a)
        courses.append(dict(arm=arm,source=str(r),sha256=sha(r),receipt=rec))
        for item in a:
            item["paired_tape_registration_seed"]=item["training_seed"]
            item["actual_initial_checkpoint_seed"]=9301 if arm=="CURRENT_C2" else item["training_seed"]
            item["actual_update_seed"]=14142 if arm.startswith(("T01_","T02_","T03_")) else None
            item["training_seed"]=item["actual_update_seed"] or item["actual_initial_checkpoint_seed"]
        rows.extend(a)
    assert len(courses)>=2 and len({x["record_id"] for x in rows})==len(rows)
    groups=defaultdict(set)
    for r in rows:groups[r["policy"]].add((r["request_id"],r["tape_sha256"]))
    assert len({frozenset(ids) for ids in groups.values()})==1
    save(home/"generated.json",rows)
    save(home/"assembly_receipt.json",dict(rows=len(rows),sources=courses,paired=True))


def measure(stage):
    from select111 import measure,take
    work=DATA/stage
    pools=read(work/"pools.json")
    raw=read(work/"generated.json")
    details={r["target_id"]:r for r in raw}
    rows=[]
    endpoints=[]
    for p in pools:
        rr=p["rows"]
        assert len(rr)==8
        for a in rr:
            endpoints.append(dict(target=p["target_id"],arm=p["policy"],row=a["id"],valid=a["valid"],
                      energy=a["eform"],gap=a["gap"],P0=a["P0"],eform_error=a["eform_error"],gap_error=a["gap_error"],
                      E3_class=a["e3"],cif=a["cif"],cif_sha=a["cif_sha"],cl=a.get("cluster")))
        for level in ("RAW","D2","D4"):
            if level=="RAW":idx=list(range(8));steps=[]
            else:idx,steps=take(rr,p["distance"],level,3,p["seed"],p["target_id"])
            metrics=measure(p,idx,8)
            selection=[rr[j] for j in idx]
            v={k:[q[k] for q in selection if q[k] is not None] for k in ("eform_error","gap_error","eform","gap")}
            zz=dict(arm=p["policy"],selection=level,target=p["target_id"],seed=p["seed"],
                    composition=composition(rr[0]["composition"]),slots=len(idx),
                    fallback=sum(q["reason"]=="quality-fallback" for q in steps)/len(idx),
                    joint_unique=len({q["e3"] for q in selection if q["valid"] and q["joint"]})/len(idx),
                    eligible_in_pool=sum(q["valid"] and q["P0_error"] is not None and q["P0_error"]<=.35 for q in rr))
            joint_err=[(q["eform_error"]/.35+q["gap_error"]/.5)/2 for q in selection
                       if q["eform_error"] is not None and q["gap_error"] is not None]
            p0=[q["P0_error"] for q in selection if q["P0_error"] is not None]
            zz["normalized_mean_error"]=float(np.mean(joint_err)) if joint_err else None
            zz["normalized_mean_error_n"]=len(joint_err)
            zz["p0_error_mean"]=float(np.mean(p0)) if p0 else None
            zz["p0_hit"]=sum(x<=.35 for x in p0)/len(selection)
            for k,a in v.items():
                m=np.array(a)
                zz[k+"_mean"]=float(m.mean()) if len(m) else None
                zz[k+"_sizes"]=len(m)
                if len(m) and k.endswith("error"):
                    zz[k+"_rmse"]=float(np.sqrt((m*m).mean()))
                    zz[k+"_median"]=float(np.median(m))
                    zz[k+"_p90"]=float(np.quantile(m,.9))
            for p0 in ("valid","eform_hit","gap_hit","joint","unique_ratio","geometry","nearest","cluster_coverage",
                      "e3_unique","parsed","native","relax","condition_success_n","joint_hit_if_valid"):
                zz[p0]=metrics[p0]
            rows.append(zz)
    table(work/"per_target_metrics.csv",rows)
    table(work/"per_request_property.csv",endpoints)
    sums=[]
    for level in ("RAW","D2","D4"):
        for arm in sorted({r["arm"] for r in rows}):
            q=[r for r in rows if r["arm"]==arm and r["selection"]==level]
            by=dict(arm=arm,selection=level,targets=len(q),slots=sum(r["slots"] for r in q))
            for k in ("valid","eform_hit","gap_hit","joint","joint_unique","unique_ratio","geometry","fallback","nearest",
                        "condition_success_n","joint_hit_if_valid","eform_error_mean","gap_error_mean","eform_mean","gap_mean","normalized_mean_error","normalized_mean_error_n","p0_error_mean","p0_hit"):
                x=[r[k] for r in q if r.get(k) is not None]
                by[k]=float(np.mean(x)) if x else None
            arms_ids={a["id"]:a for p in pools if p["policy"]==arm for a in p["rows"]}
            selected_ids=[k for p in pools if p["policy"]==arm for k in (measure(p,list(range(8)) if level=="RAW" else
                                   take(p["rows"],p["distance"],level,3,p["seed"],p["target_id"])[0],8)["selected_ids"])]
            for f in ("eform_error","gap_error"):
                z=np.array([arms_ids[k][f] for k in selected_ids if arms_ids[k][f] is not None])
                by[f+"_finite_slots"]=len(z)
                if len(z):by|={f+"_MAE":float(z.mean()),f+"_RMSE":float(np.sqrt((z*z).mean())),f+"_median":float(np.median(z)),f+"_P90":float(np.quantile(z,.9))}
            sums.append(by)
    table(work/"all_arm_summary.csv",sums)
    if stage=="baseline_response":
        q={(r["arm"],r["selection"],r["target"]):r for r in rows}
        dif=[]
        for target in sorted(details):
            for stage2 in ("RAW","D2","D4"):
                a,b,c,d=(q[x,stage2,target] for x in ("LL","LH","HL","HH"))
                z=dict(target=target,selection=stage2)
                for m in ("eform_mean","gap_mean"):
                    av,bv,cv,dv=[x.get(m) for x in (a,b,c,d)]
                    if any(x is None for x in (av,bv,cv,dv)):continue
                    z["E_axis_to_"+m]=.5*(cv+dv-av-bv)
                    z["Gap_axis_to_"+m]=.5*(bv+dv-av-cv)
                    z["interaction_"+m]=dv-cv-bv+av
                dif.append(z)
        table(SUB[141]/"factorial_free_response.csv",dif)
    print(stage,len(rows),len(endpoints),flush=True)


def main(stage, mode):
    if mode=="assemble":assemble(stage)
    elif mode=="reconstruct":
        import reconstruct111 as m
        m.D=DATA;m.main(stage)
    elif mode in ("p0","alignn"):
        import property111 as m
        m.D=DATA;m.main(stage,mode)
    elif mode=="metrics":
        import metrics111 as m
        m.D=DATA;m.prepare(stage)
        measure(stage)
    else:raise ValueError(mode)


if __name__=="__main__": main(*sys.argv[1:])
