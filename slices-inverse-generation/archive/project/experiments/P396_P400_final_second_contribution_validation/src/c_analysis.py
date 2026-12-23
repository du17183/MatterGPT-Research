"""Evaluate the P398 predeclared policies on real CPU service receipts."""
from itertools import combinations
from collections import defaultdict,Counter
from math import exp,sqrt
from pathlib import Path
from statistics import mean,stdev
from time import perf_counter

import numpy as np
from p400_common import OUT,key,put,read,sha,table,csvrows

S=OUT/"P398_counterexample_recovery_confirmation"
ARMS={"C0":"redraw","C1":"random","C2":"fixed","C3":"clause","C4":"adaptive","C5":"adaptive"}


def records():
    js=read(OUT/"manifests/c_rebuild_jobs.json")
    book={}
    for r in js:
        t=read(OUT/"raw/p398"/key(r["id"])/"legacy_native/receipt.json")
        if t.get("cif"):
            assert sha(t["cif"])==t["cif_sha"]
        book[r["id"]]=t
    return book


def metrics(entry, ids, stock, p0, alignn, sources):
    from geometry38 import metric,profile
    from metrics111 import same_comp
    from reference65 import matcher,pair
    from pymatgen.core import Structure
    results={}
    fprints={}
    representatives=[]
    m=matcher()
    for rid in sorted(ids):
        t0=perf_counter()
        r=stock[rid]
        digest=r.get("cif_sha")
        eligible=r["status"]=="UNIQUE_CIF" and digest in sources
        valid=False
        eid=None
        failure=None
        if eligible:
            st=Structure.from_dict(read(sources[digest]["structure_json"]))
            valid=same_comp(st,entry["failure"]["atom_symbols"])
            if valid:
                try:
                    fprints[rid]=profile(st)
                    for i,other in enumerate(representatives):
                        match,one=pair(m,st,other)
                        if match:
                            eid=i
                            break
                    if eid is None:
                        eid=len(representatives)
                        representatives.append(st)
                except (ValueError,RuntimeError,TypeError,KeyError,IndexError,ArithmeticError) as e:
                    failure=repr(e)
                    valid=False
                    fprints.pop(rid,None)
        eps=float(alignn[digest]["eform"]) if valid and alignn.get(digest,{}).get("eform") is not None else None
        gap=float(alignn[digest]["gap"]) if valid and alignn.get(digest,{}).get("gap") is not None else None
        target=entry["condition"]
        ref=entry["gap_ref"]
        quality=p0.get(digest,{}).get("P0") if valid else None
        error=abs(quality-target) if quality is not None else None
        prop_ok=eps is not None and gap is not None
        joint=prop_ok and abs(eps-target)<=.35 and abs(gap-ref)<=.50
        results[rid]=dict(id=rid,valid=valid,fp=rid in fprints,e3=eid,P0=quality,
            P0_error=error,score=exp(-error/.35) if error is not None else None,proof_error=failure,properties_finite=prop_ok,
            joint=joint,eform=eps,gap=gap,cif=r.get("cif"),cif_sha=digest,match_s=perf_counter()-t0,
            property_s=sum(float(x.get(digest,{}).get("seconds") or 0) for x in (p0,alignn)))
    keys=list(fprints)
    if keys:
        d,_=metric([fprints[r] for r in keys])
        d=np.clip((d+d.T)/2,0,1)
        np.fill_diagonal(d,0)
        dd={r:{b:float(d[i,j]) for j,b in enumerate(keys)} for i,r in enumerate(keys)}
    else:dd={}
    return results,dd


def evaluate(entry, mode, arm, plan0, q, d, stock, gen):
    from select111 import take
    start=perf_counter()
    budget=float("inf") if mode=="fixed_failure" else 25.
    selected=[]
    spent=0.
    paid=Counter()
    accepted=[]
    events=[]
    truncated=False
    incomplete_tape=False
    seeks=plan0["action"].get(ARMS[arm])
    reservoir=list(plan0["reroll"])
    ids=[] if seeks is None else seeks["plan"]
    search_cost=0.
    previous_position=None
    natoms=len(entry["failure"]["atom_symbols"])
    redraw_est=.30+.10*natoms+.02*3*natoms+1.5
    failed_local=0

    def add(rid,action,fee):
        nonlocal spent,truncated,incomplete_tape
        val=q[rid]
        status=stock[rid]["status"]
        ran=stock[rid]["wall_s"]
        good_redraw=(action!="redraw" or (rid in gen and gen[rid]["exact_match"]=="True"))
        if not good_redraw:
            incomplete_tape=True
        gen_s=float(gen[rid]["serial_cpu_s"]) if action=="redraw" and good_redraw else 0.
        needed=ran+fee+gen_s+val["property_s"]+val["match_s"]
        keep=spent+needed<=budget-.01 and good_redraw
        elif_reason="MATCH_FAIL" if not good_redraw else "BUDGET" if not keep else "OK"
        spent+=needed
        paid[action]+=1
        paid["p96_calls"]+=status!="EOS_MISSING"
        paid["process_s"]+=float(stock[rid].get("cpu_s") or 0)
        paid["gen_s"]+=gen_s
        paid["search_s"]+=fee
        events.append(dict(id=entry["id"],destination=rid,mode=mode,arm=arm,action=action,
            cost=needed,spent=spent,retained=keep,reason=elif_reason,status=status,cif_sha=val["cif_sha"]))
        if keep and val["valid"]:
            accepted.append(val)
            return True
        if not keep and spent>=budget-.01:truncated=True
        return False

    if seeks and not ids:
        search_cost=seeks["total_routine_s"]
        paid["search_without_candidate_s"]=search_cost
        spent+=search_cost
    for job in ids:
        t=job["cpu_to_candidate"]
        fee=max(t-search_cost,0)
        if job["position"]==previous_position:continue
        ne=(len(job["raw"].split())-natoms)//3
        cost=.30+.10*natoms+.02*ne+fee
        repair_value=.60*(.60**failed_local)/max(cost,.01)
        if arm=="C5" and (repair_value<.70/redraw_est or spent+cost+1.>budget):
            spent+=fee
            paid["search_without_candidate_s"]+=fee
            break
        if spent+cost>budget:break
        ok=add(job["id"],"repair",fee)
        search_cost=t
        if not ok:
            failed_local+=1
            previous_position=job["position"]
        if truncated:break
    if arm!="C4":
        for rid in reservoir:
            pool_unique={r["e3"] for r in accepted}
            if truncated or len(pool_unique)>=3 or spent+redraw_est>budget:break
            add(rid,"redraw",0)
    while len(accepted)<3:
        accepted.append(dict(id=f"empty:{len(accepted)}",valid=False,e3=None,score=None,P0_error=None,fp=False,joint=False,
                             properties_finite=False,cif_sha=None))
    body=[x|dict(fingerprint=x["fp"]) for x in accepted]
    matrix=[[d.get(r["id"],{}).get(x["id"],0.) for x in body] for r in body]
    chosen,why=take(body,matrix,"D4",3,entry["trained"],entry["id"])
    selected=[body[j] for j in chosen]
    if any(body[j]["valid"] and body[j]["e3"] is None for j in chosen):
        raise RuntimeError("Unclassified selected CIF")
    online_s=perf_counter()-start
    counted=min(spent,budget-.01)+online_s if mode!="fixed_failure" else spent+online_s
    lost=counted>budget
    credited=[x for x in selected if x["valid"] and not lost]
    y=dict(request=entry["id"],composition=entry["composition"],target=entry["target"],scope=entry["scope"],arm=arm,
           mode=mode,raw_unique=len({r["e3"] for r in accepted if r["valid"]}),
           selected_unique=len({r["e3"] for r in credited}),cif=len(credited),
           joint=sum(r["joint"] for r in credited)/3,p0_available=sum(r["P0_error"] is not None for r in credited),
           alignn_available=sum(r["properties_finite"] for r in credited),
           diversity=mean(matrix[i][j] for i,j in combinations(chosen,2)),
           cost_s=spent,budget_accounted_s=counted,gen_s=paid["gen_s"],repair_s=paid["search_s"]+paid["search_without_candidate_s"],
           process_cpu_s=paid["process_s"],reconstruct_calls=paid["p96_calls"],repair_attempts=paid["repair"],
           reroll_attempts=paid["redraw"],budget_truncation=truncated,budget_or_Tape=truncated or incomplete_tape,
           selected_ids="|".join(x["id"] for x in selected),selection_reason="|".join(w["reason"] for w in why))
    return y,events


def paired(data):
    groups=defaultdict(dict)
    for r in data:
        groups[(r["scope"],r["mode"],r["arm"])][r["request"]]=r
    rng=np.random.default_rng(396400)
    comparisons=[(a,"C0") for a in ARMS if a!="C0"]+[(a,b) for a in ("C4","C5") for b in ("C1","C2","C3")]
    result=[]
    for scope in sorted({r["scope"] for r in data}):
        for mode in ("fixed_failure","fixed_CPU"):
            for a,b in comparisons:
                x,y=(groups[scope,mode,k] for k in (a,b))
                assert set(x)==set(y)
                order=sorted(x)
                selected=np.array([x[j]["selected_unique"]-y[j]["selected_unique"] for j in order],dtype=float)
                lookup=rng.integers(0,len(order),(20000,len(order)))
                dis=selected[lookup].mean(axis=1)
                ci=np.quantile(dis,[.025,.975])
                result.append(dict(scope=scope,mode=mode,candidate=a,control=b,n=len(order),
                    delta=float(selected.mean()),lo95=float(ci[0]),hi95=float(ci[1]),positive=int(np.sum(selected>0)),
                    negative=int(np.sum(selected<0)),paired_sd=stdev(selected),
                    illustrative_mde80=(1.96+.84)*stdev(selected)/sqrt(len(order)),
                    cost_difference=mean(x[j]["cost_s"]-y[j]["cost_s"] for j in order)))
    return result


def main():
    inputs=read(OUT/"manifests/c_inputs.json")
    plans=read(OUT/"raw/c_action_plan.json")
    stock=records()
    cost={x["id"]:x for x in csvrows(OUT/"raw/c_redraw_cost.csv")}
    p0,alignn=[read(OUT/"raw"/f"properties_{tag}.json") for tag in ("P0","ALIGNN")]
    locations=read(OUT/"raw/property_jobs.json")
    assert len(p0)==len(alignn)==len(locations)
    rows=[]
    ledger=[]
    checks=[]
    for t in inputs:
        plan=plans[t["id"]]
        ids=set(plan["reroll"])
        ids.update(j["id"] for p in plan["action"].values() for j in p["plan"])
        q,d=metrics(t,ids,stock,p0,alignn,locations)
        checks.extend(dict(request=t["id"],**v) for v in q.values())
        for mode in ("fixed_failure","fixed_CPU"):
            for arm in ARMS:
                r,a=evaluate(t,mode,arm,plan,q,d,stock,cost)
                rows.append(r); ledger.extend(a)
    table(S/"P398_Repair_Results.csv",[r for r in rows if r["mode"]=="fixed_failure"])
    table(S/"P398_Equal_Budget_Comparison.csv",[r for r in rows if r["mode"]=="fixed_CPU"])
    table(S/"P398_D4_Results.csv",rows)
    table(S/"P398_Qualification_By_Endpoint.csv",checks)
    table(S/"P398_Paired_Effects.csv",paired(rows))
    table(OUT/"raw/c_budget_ledger.csv",ledger)
    put(S/"P398_Execution_Receipt.json",dict(targets=len(inputs),policies=len(ARMS),
       available_tapes=len(cost),matching_tapes=sum(r["exact_match"]=="True" for r in cost.values()),
       finite_P0=sum(x["P0"] is not None for x in p0.values()),
       finite_ALIGNN=sum(x["eform"] is not None and x["gap"] is not None for x in alignn.values()),
       groups=dict(Counter(x["scope"] for x in inputs)),measured_endpoints=len(locations),gpu_h=0))
    print("P398 metrics",len(rows),"raw action events",len(ledger),"exact tapes",
          sum(r["exact_match"]=="True" for r in cost.values()),len(cost),flush=True)


if __name__=="__main__":
    main()
