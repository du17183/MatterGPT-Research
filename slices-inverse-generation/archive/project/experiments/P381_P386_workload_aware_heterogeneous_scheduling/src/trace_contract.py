"""Reconcile real timing events and phase occupancy against the shared hard resource contract."""
import argparse
from collections import defaultdict,Counter
from pathlib import Path

from common_s01 import OUT,MAN,read,sha,csvwrite

RUN=OUT/"P383_real_async_benchmark"
ABL=OUT/"P384_resource_ablation"


def audit(batch,manifest):
    doc=read(batch)
    trace=read(batch.with_name("trace.json"))
    tasks={}
    active={}
    cpu_alloc={}
    at=Counter()
    per={}
    overheads=[]
    errors=[]
    for e in trace:
        phase=e.get("stage")
        case=e["case"]
        if e["kind"]=="submit":
            if case in tasks:errors.append("duplicate submit")
            tasks[case]=e["t"]
        if e["kind"]=="dispatch":
            if e["core"] in cpu_alloc or e["worker"] in active:errors.append("CPU slot double allocation")
            cpu_alloc[e["core"]]=e["worker"]
            active[e["worker"]]=e
            at[phase]+=1
            if at[2]>doc["refine_limit"] or len(cpu_alloc)>len(doc["cores"]):errors.append("logical capacity exceeded")
        if e["kind"]=="stage_start":
            if e["worker"] not in active:errors.append("phase start without CPU lease")
            elif active[e["worker"]]["stage"]!=phase:errors.append("phase identity mismatch")
            at["stage_starts"]+=1
        if e["kind"]=="release":
            job=active.pop(e["worker"],None)
            if job:
                cpu_alloc.pop(job["core"])
                used=job["stage"]
                at[used]-=1
                hist=manifest[case]
                prior=per.setdefault(case,[0.,0.,0.])
                pred_base=(hist["init"],hist["solve"],hist["refine"])
                active_duration=e["active_wall_s"]
                pre=sum(prior[:used])
                cost=sum(pred_base[:used])
                adjusted=pred_base[used] if not used or cost<=0 else pred_base[used]*min(2,max(.5,pre/cost))**.5
                overheads.append(dict(batch=batch.parent.name,case=case,stage=used,active_s=active_duration,
                    predicted=pred_base[used],updated_prediction=adjusted,completed_before=pre,
                    device="CPU",cores_during=1))
                prior[used]=active_duration
        if e["kind"]=="finish":
            at["finished"]+=1
    if active:errors.append("unreleased CPU lease at end")
    if at["finished"]!=len(tasks):errors.append("task conservation failure")
    return dict(batch=batch.parent.name,submissions=len(tasks),finished=at["finished"],
        started_stages=at["stage_starts"],status="PASS" if not errors else "FAIL",reason="|".join(errors)),overheads


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--partial",action="store_true")
    a=parser.parse_args()
    assets={r["case_id"]:r for r in read(MAN/"benchmark_roster.json")}
    rows=[];stages=[]
    for root in (RUN,ABL):
        for p in sorted(root.glob("*__*/batch.json")):
            if p.stat().st_size==0:continue
            q,t=audit(p,assets)
            rows.append(q);stages.extend(t)
    if rows:
        csvwrite(RUN/"phase_resource_contract.csv",rows)
        csvwrite(RUN/"observed_phase_times.csv",stages)
        print("audited phase events",len(rows),Counter(r["status"] for r in rows))
        assert all(r["status"]=="PASS" for r in rows)


if __name__=="__main__":
    main()
