"""Paired statistics, exact endpoint bridge and fixed-budget service replay."""
from collections import Counter, defaultdict
import csv
import json
from math import ceil
from statistics import mean
from pathlib import Path
import numpy as np

from campaign import ARMS, P116, P406, exact_pair
from p400_common import OUT, EX, csvrows, key, read, sha, table, put
from replay_analysis import CONFIGS, historical_costs, property_cost, replay
from select111 import measure, take

S=OUT/"P408_C2_B3_system_factorial"
T=OUT/"P409_performance_robustness"
P=P116/"data/test"
N=20000
SEED=407410
PLURAL=(("A1-A0",(1,0)),("A2-A0",(2,0)),("A3-A1",(3,1)),("A3-A2",(3,2)),("A3-A0",(3,0)))
NORMAL_FIELDS=("raw_valid_rate","raw_unique_per_request","slices_eligible_rate","native_graph_rate",
               "d4_valid_rate","d4_unique_per_slot","d4_joint_hit_rate","d4_geometry",
               "d4_eform_hit_rate","d4_gap_hit_rate","p96_service_s","replay_unique_per_min")
PHYSICAL="physical_scalar_evaluations"

def counter_rows(anames,rows):
    return {arm:sum(row["arm"]==arm for row in rows) for arm in anames}

def path_for(label,job,method):
    return OUT/"raw"/label/key(job["id"])/method/"receipt.json"

def relative(p):
    return str(Path(p).relative_to(OUT)) if p else ""

def ci(values):
    q=np.quantile(values,[.025,.975])
    return float(q[0]),float(q[1])

def weights(categories):
    rng=np.random.default_rng(SEED)
    chunks=[]
    groups=list(categories)
    for c in sorted(set(groups)):
        n=groups.count(c)
        chunks.append(rng.multinomial(n,[1/n]*n,size=N))
    return np.column_stack(chunks)

def scores(row, spec, args):
    subset=[row[x] for x in spec]
    return sum(subset)/args

def archive_auth(path):
    known=dict((line.split(None,1)[1],line.split()[0]) for line in (P116/"SHA256SUMS").read_text().splitlines())
    name=str(path.relative_to(P116))
    assert known[name]==sha(path),name
    return name

def read_archive():
    paths=[P/x for x in ("pools.json","selected_by_target_seed.csv","global_unique_ledger.csv",
                          "generation_receipt.json","metric_receipt.json","endpoint_sha256.csv",
                          "evaluation/work/endpoint_records.json",
                          "evaluation/work/p0/predictions.jsonl","evaluation/work/alignn/predictions.jsonl")]
    for p in paths:
        if p==paths[6]:
            # Large endpoint linkage index was not listed in the parent seal. Check its individual
            # endpoint material files against the frozen index before any reuse, and check property IDs.
            continue
        archive_auth(p)
    pools=read(paths[0])
    candidates={r["id"]:r for pool in pools for r in pool["rows"]}
    linked_records=read(paths[6])
    endpoints={r["record_id"]:r["geometry"] for r in linked_records}
    assert len(linked_records)==len(endpoints)==len(candidates)
    mark=OUT/"manifests/historical_bridge_index.sha256"
    expected=sha(paths[6])+"  "+str(paths[6].relative_to(EX))+"\n"
    if mark.exists():
        assert mark.read_text()==expected
    else:
        mark.write_text(expected)
    generated={r["record_id"]:r for r in read(P/"generated.json")}
    for row in linked_records:
        orig=generated[row["record_id"]]
        assert all(row[k]==orig[k] for k in ("token_ids","slices","reconstruction_seed","sampling_seed","policy","prompt_sha256"))
    assert set(endpoints)==set(candidates)==set(generated)
    raw_ids={rid:r["training_seed"] for rid,r in generated.items()}
    by_pool={(p["target_id"],raw_ids[p["rows"][0]["id"]],p["policy"]):p for p in pools}
    chosen={(r["target"],int(r["seed"]),r["decode"]):r for r in csvrows(paths[1]) if r["selector"]=="D4"}
    classes={(r["cell"],r["id"]):r["e3_pooled_class"] for r in csvrows(paths[2]) if r["cell"] in "BD"}
    indexes={str(Path(r["path"])):r["sha256"] for r in csvrows(paths[5])}
    predictions=[]
    for p in paths[7:]:
        with p.open() as f:
            predictions.append({r["structure_sha256"]:r for line in f if (r:=json.loads(line))})
    return candidates,endpoints,by_pool,chosen,classes,indexes,predictions

def bridge(job, record, old, endpoint, indices, preds, validated):
    """Authorize reuse only for unchanged candidate input and finished endpoint."""
    if not job["eligible"]:
        return bool(not old["valid"] and not endpoint.get("cif")), "PRE_RECONSTRUCTION"
    if not record.get("result") or record["result"].get("input_sha256")!=key(job["raw"]):
        return False,"RECEIPT_OR_INPUT_MISMATCH"
    expected=endpoint.get("cif")
    actual=record["result"].get("cif")
    if not expected and not actual:
        return record["status"]==endpoint["status"],"BOTH_NO_ACCEPTED_CIF"
    if not expected or not actual or record["status"]!=endpoint["status"]:
        return False,"CIF_OR_STATUS_MISMATCH"
    if endpoint["cif_sha256"] != record["cif_sha"] or old["cif_sha"]!=record["cif_sha"]:
        return False,"CIF_BYTES_DIFFER"
    if expected not in validated:
        original=Path(expected)
        js=Path(endpoint["structure_json"])
        def archived(p):
            keys=(str(p),str(p.relative_to(P116)))
            return next((indices[k] for k in keys if k in indices),None)
        assert sha(original)==endpoint["cif_sha256"]==archived(original),original
        assert sha(js)==endpoint["structure_sha256"]==archived(js),js
        validated.add(expected)
    ident=endpoint["structure_sha256"]
    assert ident==old["geom_sha"]
    p0,alignn=(p[ident] for p in preds)
    assert p0["P0"]==old["P0"]
    assert alignn["eform"]==old["eform"] and alignn["gap"]==old["gap"]
    return True,"CIF_AND_PROPERTY_IDENTITY"

def artifact_summary():
    historical=read_archive()
    candidates,endpoints,pools,old_choices,classes,indexes,preds=historical
    costs=historical_costs(P116)
    cpu_count=len(read(OUT/"manifests/resources.json")["cores"])-1
    gate=read(OUT/"manifests/budget_lock.json")
    budget=gate["budgets_s"]
    eligibility=[]
    reco=[]
    consistency=[]
    picks=[]
    per_target=[]
    summaries=[]
    runtime=[]
    failures=[]
    per_budget=[]
    trans=[]
    pool_tables=[]
    validated=set()
    for phase in ("pilot","formal"):
        if not (OUT/"raw"/phase/"batch.json").exists():
            continue
        jobs=read(OUT/"manifests"/(phase+"_jobs.json"))
        outcomes={}
        linked={}
        for j in jobs:
            rid=j["id"]
            orig=candidates[rid]
            hist=endpoints[rid]
            for method in ARMS:
                cfg=next(a for a,d,m in CONFIGS if d==j["decode"] and m==method)
                p=path_for(phase,j,method)
                receipt=read(p) if j["eligible"] else {}
                linked[rid,method]=bridge(j,receipt,orig,hist,indexes,preds,validated)
                if j["eligible"]:
                    outcomes.setdefault(rid,{})[method]=receipt
                status=receipt.get("status",j["readout"])
                diag=receipt.get("result",{}).get("diagnostics",{})
                endpoint=receipt.get("result",{}).get("cif")
                stages=receipt.get("optimizer",[])
                ok,reason=linked[rid,method]
                reco.append(dict(phase=phase,arm=cfg,record_id=rid,target=j["target"],ckpt=j["ckpt"],draw=j["draw"],
                                 eligible=j["eligible"],status=status,historical_status=hist["status"],
                                 comparable=ok,bridge=reason,valid=bool(endpoint) if not ok else orig["valid"],
                                 geometry_mapped=bool(orig["valid"]) and ok,parsed=bool(endpoint),
                                 solver_calls=len(stages),physical=sum(z[PHYSICAL] for z in stages),
                                 stage2_s=sum(z["stage2_wall_s"] for z in stages),
                                 wall_s=receipt.get("wall_s",0.),process_cpu_s=receipt.get("cpu_s",0.),
                                 native=receipt.get("result",{}).get("native_pass",False),
                                 endpoint_sha=receipt.get("cif_sha"),historical_sha=hist.get("cif_sha256"),
                                 graph_sha=receipt.get("result",{}).get("graph_cert_sha256"),
                                 relax_converged=diag.get("relax_converged",False),
                                 native_forces=receipt.get("native_forces",{}),receipt=relative(p) if j["eligible"] else ""))
                if not ok:
                    failures.append(dict(phase=phase,arm=cfg,candidate=rid,current=status,historical=hist["status"],reason=reason))
            if j["eligible"]:
                left,right=(outcomes[rid][m] for m in ARMS)
                lopt,ropt=left["optimizer"],right["optimizer"]
                def opt_match(field):
                    return len(lopt)==len(ropt) and all(a.get(field)==b.get(field) for a,b in zip(lopt,ropt))
                byte=bool(left["cif_sha"]) and left["cif_sha"]==right["cif_sha"]
                consistency.append(dict(phase=phase,target=j["target"],record_id=rid,decode=j["decode"],
                    status_equal=left["status"]==right["status"],
                    solver_calls_left=len(lopt),solver_calls_right=len(ropt),
                    physical_equal=opt_match(PHYSICAL),trace_equal=opt_match("trace_sha"),
                    gradient_equal=opt_match("grad_trace_sha"),point_equal=opt_match("point_trace_sha"),
                    objective_equal=opt_match("objectives_sha"),end_x_equal=opt_match("x_end_sha"),
                    termination_equal=opt_match("task"), exact_pair=exact_pair(left,right),
                    d01_cif_sha=left["cif_sha"],b3_cif_sha=right["cif_sha"],cif_bytes_equal=byte,
                    structure_equal=byte or None, same_property_data=bool(byte and all(linked[rid,m][0] for m in ARMS)),
                    both_cif=bool(left["cif_sha"] and right["cif_sha"]),
                    d01_wall_s=left["wall_s"],b3_wall_s=right["wall_s"]))
            eligibility.append(dict(phase=phase,record_id=rid,request_id=j["id_source"],target=j["target"],
                 training_seed=j["ckpt"],sampling_seed=j["sampling_seed"],draw=j["draw"],decode=j["decode"],
                 terminal=j["terminal"],readout=j["readout"],eligible=j["eligible"],raw_slices_sha=key(j["raw"]),
                 token_count=j["tokens"],rng_tape_sha=j["tape_sha"],prompt_sha=j["prompt_sha"],reconstruction_seed=j["seed"]))
        intervals={}
        p_replay=replay(jobs,outcomes,costs,cpu_count,0,ledger=intervals)
        if phase=="pilot":
            med=float(np.median([row["finish_s"] for row in p_replay]))
            alt=[float(max(1,ceil(32*(med/12)*r))) for r in (.5,.75,1.)]
            sanity=OUT/"manifests/replay_cost_sensitivity.json"
            check=dict(lock=budget,including_metric_and_d4=alt,analysis_used_locked=True)
            if sanity.exists():
                assert read(sanity)==check
            else:
                put(sanity,check)
        rmap={(x["arm"],x["target"],x["ckpt"]):x for x in p_replay}
        slotsmap={}
        metricsmap={}
        cells=defaultdict(list)
        for job in jobs:
            cells[job["target"],job["ckpt"],job["decode"]].append(job)
        for arm,decode,method in CONFIGS:
            source_class="B" if decode=="C0" else "D"
            for (target,ckpt,dec),group in cells.items():
                if dec!=decode:
                    continue
                pool=pools[target,ckpt,dec]
                historical_choice=old_choices[target,ckpt,dec]
                assert {x["id"] for x in group}=={x["id"] for x in pool["rows"]}
                all_ok=all(linked[x["id"],method][0] for x in group)
                rr=pool["rows"]
                selected,reasons=take(rr,pool["distance"],"D4",3,ckpt,target)
                id_order=[rr[index]["id"] for index in selected]
                parity=id_order==json.loads(historical_choice["selected_ids"])
                assert parity, (target,ckpt,dec)
                candidate=[x for x in rr if x["valid"]]
                byid={x["id"]:x for x in rr}
                for i,reason in enumerate(reasons):
                    row=rr[reason["candidate"]]
                    rid=row["id"]
                    cls=classes.get((source_class,rid))
                    assert (cls is not None)==row["valid"], (source_class,rid)
                    picks.append(dict(phase=phase,arm=arm,target=target,ckpt=ckpt,slot=i+1,id=rid,
                                      replay_verified=all_ok,decision_recomputed=True,archived_choice_equal=parity,
                                      reason=reason["reason"],e3_class=cls,valid=row["valid"] if all_ok else "",
                                      joint=row["joint"] if all_ok else "",eform=row["eform"] if all_ok else "",
                                      gap=row["gap"] if all_ok else "",p0_error=row["P0_error"] if all_ok else "",
                                      archived_cif_sha=row["cif_sha"] if all_ok else ""))
                if all_ok:
                    out=measure(pool,selected,8)
                    raw=measure(pool,list(range(8)),8)
                    chosen_rows=[byid[r] for r in id_order if byid[r]["valid"]]
                    slotsmap[arm,target,ckpt]=[(classes[source_class,r["id"]],r["joint"]) for r in chosen_rows]
                else:
                    out=raw={}
                    slotsmap[arm,target,ckpt]=None
                details=rmap[arm,target,ckpt]
                metricsmap[arm,target,ckpt]=dict(category=group[0]["category"],arm=arm,
                    target=target,ckpt=ckpt,phase=phase,complete_bridge=all_ok,requests=len(rr),slots=3,
                    eligible_count=sum(j["eligible"] for j in group),
                    eos_count=sum(j["terminal"]=="EOS_FINISHED" for j in group),
                    logical_tokens_sum=sum(j["tokens"] for j in group),
                    reconstruct_wall_sum_s=
                       sum(outcomes[j["id"]][method]["wall_s"] for j in group if j["eligible"]),
                    raw_valid_count=(int(round(8*raw["valid"])) if all_ok else sum(
                        outcomes[j["id"]][method]["status"]=="UNIQUE_CIF" for j in group if j["eligible"])),
                    raw_unique_count=raw.get("e3_unique"),raw_geometry=raw.get("geometry"),
                    raw_parsed_rate=raw.get("parsed"),raw_native_rate=raw.get("native"),
                    raw_relax_rate=raw.get("relax"),raw_eform_hit=raw.get("eform_hit"),raw_gap_hit=raw.get("gap_hit"),
                    raw_joint_hit=raw.get("joint"),
                    d4_valid_count=int(round(3*out["valid"])) if all_ok else None,
                    d4_joint_hit_count=int(round(3*out["joint"])) if all_ok else None,
                    d4_eform_hit_count=int(round(3*out["eform_hit"])) if all_ok else None,
                    d4_gap_hit_count=int(round(3*out["gap_hit"])) if all_ok else None,
                    d4_geometry=out.get("geometry"),d4_cluster_coverage=out.get("cluster_coverage"),
                    d4_eform_mae=out.get("eform_mae"),d4_gap_mae=out.get("gap_mae"),
                    d4_unique_in_pool=out.get("e3_unique"),
                    e3_ids=json.dumps(slotsmap[arm,target,ckpt]),**{k:v for k,v in details.items()
                                                           if k not in {"arm","target","ckpt"}})
        pool_tables.extend(metricsmap.values())
        for arm,decode,method in CONFIGS:
            part=[v for k,v in metricsmap.items() if k[0]==arm]
            n=len(part)
            nbridge=sum(row["complete_bridge"] for row in part)
            nslots=sum(row["slots"] for row in part)
            alltime=max(row["finish_s"] for row in part)
            deriv=defaultdict(list)
            for r in part: deriv[r["target"]].append(r)
            for target,rr in deriv.items():
                complete=all(row["complete_bridge"] for row in rr)
                nuniq=len({x for r in rr for x,_ in (slotsmap[arm,target,r["ckpt"]] or ())}) if complete else None
                if not complete:
                    misses=[r for r in rr if not r["complete_bridge"]]
                    failures.extend(dict(phase=phase,arm=arm,candidate="",current="POOL_BRIDGE_UNAVAILABLE",
                                         historical="",reason=f"{target}:{r['ckpt']}") for r in misses)
                def rate(k,d):
                    return sum(r[k] for r in rr)/d if all(r[k] is not None for r in rr) else None
                per_target.append(dict(phase=phase,category=rr[0]["category"],target=target,arm=arm,complete_bridge=complete,
                    raw_valid_rate=rate("raw_valid_count",24),raw_unique_per_request=rate("raw_unique_count",24),
                    slices_eligible_rate=rate("eligible_count",24),native_graph_rate=rate("raw_native_rate",3),
                    raw_parsed_rate=rate("raw_parsed_rate",3),raw_relax_rate=rate("raw_relax_rate",3),
                    raw_eform_hit=rate("raw_eform_hit",3),raw_gap_hit=rate("raw_gap_hit",3),raw_joint_hit=rate("raw_joint_hit",3),
                    d4_valid_rate=rate("d4_valid_count",9),d4_unique_per_slot=nuniq/9 if nuniq is not None else None,
                    d4_joint_hit_rate=rate("d4_joint_hit_count",9),d4_eform_hit_rate=rate("d4_eform_hit_count",9),
                    d4_gap_hit_rate=rate("d4_gap_hit_count",9),d4_geometry=rate("d4_geometry",3),
                    d4_cluster_coverage=rate("d4_cluster_coverage",3),d4_eform_mae=rate("d4_eform_mae",3),d4_gap_mae=rate("d4_gap_mae",3),
                    p96_service_s=rate("reconstruct_wall_sum_s",1),
                    replay_unique_per_min=float(nuniq*60*len(deriv)/alltime) if nuniq is not None else None))
            pt=[x for x in per_target if x["phase"]==phase and x["arm"]==arm]
            def total(field):
                return sum(r[field] for r in part) if all(r[field] is not None for r in part) else None
            def avg(field):
                return mean(float(r[field]) for r in pt) if all(r[field] is not None for r in pt) else None
            nu=None if any(x["d4_unique_per_slot"] is None for x in pt) else round(sum(x["d4_unique_per_slot"]*9 for x in pt))
            summaries.append(dict(phase=phase,arm=arm,decoder=decode,backend=method,targets=len(pt),
                checkpoints=3,requests=n*8,output_slots=nslots,pools=n,bridged_pools=nbridge,
                eos_finished=total("eos_count"),mean_logical_tokens=total("logical_tokens_sum")/(n*8),
                raw_parsed_rate=avg("raw_parsed_rate"),raw_relax_rate=avg("raw_relax_rate"),
                raw_eform_hit=avg("raw_eform_hit"),raw_gap_hit=avg("raw_gap_hit"),raw_joint_hit=avg("raw_joint_hit"),
                d4_cluster_coverage=avg("d4_cluster_coverage"),d4_eform_mae=avg("d4_eform_mae"),
                d4_gap_mae=avg("d4_gap_mae"),
                raw_valid_count=total("raw_valid_count"),raw_unique_within_pool=total("raw_unique_count"),
                d4_valid_count=total("d4_valid_count"),d4_unique_across_checkpoints_per_target=nu,
                d4_joint_hit_count=total("d4_joint_hit_count"),d4_eform_hit_count=total("d4_eform_hit_count"),
                d4_gap_hit_count=total("d4_gap_hit_count"),
                **{k:avg(k) for k in NORMAL_FIELDS if k!="replay_unique_per_min"}))
            runtime.append(dict(phase=phase,arm=arm,requests=n*8,eligible=total("eligible_count"),
                generation_archived_amortized_gpu_s=total("generation_gpu_s"),
                physical_cpu_reconstruction_service_s=total("reconstruct_wall_sum_s"),
                cpu_reconstruction_process_s=total("reconstruct_cpu_s"),
                proxy_and_fingerprint_archived_amortized_s=total("proxy_service_s"),
                archived_d4_s=total("d4_service_s"),fixed_resources_cpu_workers=cpu_count,simulated_GPU_lanes=1,
                replay_end_to_end_wall_s=alltime,live_end_to_end_wall_s=None,
                replay_d4_reasonable_unique_per_min=nu*60/alltime if nu is not None else None,
                p96_service_wall_s_per_d4_unique=total("reconstruct_wall_sum_s")/nu if nu else None,
                p96_process_cpu_s_per_d4_unique=total("reconstruct_cpu_s")/nu if nu else None,
                archive_gpu_generation_s_per_d4_unique=total("generation_gpu_s")/nu if nu else None,
                cpu_resources="10 fixed reconstruction workers; historical evaluation abstract service lane",
                replay_origin="one simulated GPU lane; CPU worker ready; static queue order",
                data_kind="Measured P96 CPU and amortized historical gen/proxy/D4; completion replay"))
            if phase!="formal":
                continue
            for sec in budget:
                def incurred(which):
                    return sum(amount * min(1., max(0.,(sec-start)/(end-start)))
                               for stage,start,end,amount in intervals[arm] if stage==which and end>start)
                done=[r for r in part if r["finish_s"]<=sec]
                out_slots=[q for r in done for q in (slotsmap[arm,r["target"],r["ckpt"]] or ())]
                per_c=defaultdict(set)
                joint_c=defaultdict(set)
                missing={r["target"] for r in done if slotsmap[arm,r["target"],r["ckpt"]] is None}
                for r in done:
                    for group,joint in slotsmap[arm,r["target"],r["ckpt"]] or ():
                        per_c[r["target"]].add(group)
                        if joint:joint_c[r["target"]].add(group)
                per_budget.append(dict(phase=phase,arm=arm,budget_s=sec,finished_pools=len(done),total_pools=n,
                    d4_slots_delivered=3*len(done),slot_fill_fraction=len(done)/n,
                    completed_valid_slots=len(out_slots) if not missing else None,
                    reasonable_unique=sum(map(len,per_c.values())) if not missing else None,
                    dual_proxy_unique=sum(map(len,joint_c.values())) if not missing else None,
                    cpu_core_s_completed_pools=sum(r["reconstruct_cpu_s"] for r in done),
                    gpu_s_completed_pools=sum(r["generation_gpu_s"] for r in done),
                    cpu_core_s_incurred=incurred("cpu"),gpu_s_incurred=incurred("gpu"),
                    proxy_d4_s_incurred=incurred("archived_evaluation"),
                    replay_service_data="Completed-pool amounts and estimated incurred time including in-flight jobs",
                    wall_clock_measured_live=None,unproven_targets=len(missing)))
                for target,rr in deriv.items():
                    trans.append(dict(arm=arm,category=rr[0]["category"],target=target,budget_s=sec,
                                      unique=None if target in missing else len(per_c[target]),
                                      joint=None if target in missing else len(joint_c[target])))
    table(S/"P408_Four_Arm_Manifest.csv",[
        dict(arm=a,decoder=d,backend=m,selector="D4",K=8,R=3,training_seeds="9301 9302 9303",
             generated="P116 archive, matching exact RNG tapes",optimizer="native stopping")
        for a,d,m in CONFIGS])
    table(S/"P408_Raw_Generation_Results.csv",eligibility)
    table(S/"P408_Frozen_Candidate_Pools.csv",pool_tables)
    table(S/"P408_Reconstruction_Results.csv",reco)
    table(S/"P408_D4_Selection_Results.csv",picks)
    states=Counter((r["phase"],r["arm"],r["status"]) for r in reco)
    table(S/"P408_Request_Failure_And_Status_Counts.csv",
          [dict(phase=p,arm=a,status=s,count=n) for (p,a,s),n in sorted(states.items())])
    sel_reason=Counter((r["phase"],r["arm"],r["reason"]) for r in picks)
    table(S/"P408_D4_Selection_Reason_Counts.csv",
          [dict(phase=p,arm=a,reason=s,count=n) for (p,a,s),n in sorted(sel_reason.items())])
    table(S/"P408_Output_Consistency.csv",consistency)
    table(S/"P408_Fixed_Request_Results.csv",summaries)
    table(S/"P408_End_to_End_Runtime.csv",runtime)
    table(S/"P408_Fixed_Budget_Results.csv",per_budget or [dict(status="NOT_RUN")])
    table(S/"P408_By_Target.csv",per_target)
    table(S/"P408_Budget_By_Target.csv",trans or [dict(status="NOT_RUN")])
    table(S/"P408_Failure_And_Reuse_Audit.csv",failures or [dict(status="NO_ARCHIVE_BRIDGE_FAILURE")])
    fit_tables(per_target,trans,consistency, runtime)
    return summaries

def fit_tables(per_target,trans,consistency,runtime):
    formal=[x for x in per_target if x["phase"]=="formal"]
    if not formal:
        for n in ("P408_Paired_Effects.csv","P408_Interaction_Analysis.csv"):
            table(S/n,[dict(status="NOT_RUN")])
        return
    target=sorted({(x["category"],x["target"]) for x in formal})
    n=len(target)
    w=weights([c for c,_ in target])
    mat={(x["target"],x["arm"]):x for x in formal}
    L=[]
    I=[]
    for name in NORMAL_FIELDS:
        rows=[[mat[t,a][name] for _,t in target] for a,_,_ in CONFIGS]
        if any(x is None for z in rows for x in z):
            L.append(dict(metric=name,contrast="all",status="ARCHIVE_BRIDGE_INCOMPLETE"))
            continue
        v=np.asarray(rows,dtype=float)
        # These four-arm estimates retain the observed service timings. In the bootstrap for
        # replay throughput the arm's fixed makespan is the denominator for each resampled total.
        for c,(i,j) in PLURAL:
            d=v[i]-v[j]
            base=float(v[j].mean())
            value=float(d.mean())
            lo,hi=ci(w@d/n)
            L.append(dict(metric=name,contrast=c,targets=n,effect=value,lo=lo,hi=hi,base=base,
                          relative=value/base if base else None,bootstrap=N,seed=SEED))
        d=v[3]-v[1]-v[2]+v[0]
        lo,hi=ci(w@d/n)
        I.append(dict(metric=name,contrast="(A3-A1)-(A2-A0)",effect=float(d.mean()),lo=lo,hi=hi,targets=n))
    for a,b in (("C0","A2-A0"),("C2","A3-A1")):
        ss=[r for r in consistency if r["phase"]=="formal" and r["decode"]==a]
        d=np.asarray([[sum(r["d01_wall_s"] for r in ss if r["target"]==t),
                       sum(r["b3_wall_s"] for r in ss if r["target"]==t)] for _,t in target])
        effect=1-d[:,1].sum()/d[:,0].sum()
        lo,hi=ci(1-(w@d[:,1])/(w@d[:,0]))
        L.append(dict(metric="p96_relative_time_reduction",contrast=b,targets=n,effect=effect,lo=lo,hi=hi,
                      base=d[:,0].sum(),bootstrap=N,seed=SEED))
    bm={(r["budget_s"],r["arm"],r["target"]):r for r in trans}
    for cap in sorted({x["budget_s"] for x in trans}):
        for name in ("unique","joint"):
            arrays=[[bm[cap,a,t][name] for _,t in target] for a,_,_ in CONFIGS]
            if any(x is None for z in arrays for x in z):
                continue
            v=np.asarray(arrays)
            for c,(i,j) in PLURAL:
                d=v[i]-v[j]
                lo,hi=ci(w@d)
                L.append(dict(metric="fixed_budget_"+name,contrast=c,targets=n,effect=int(d.sum()),lo=lo,hi=hi,
                              base=int(v[j].sum()),budget_s=cap,bootstrap=N,seed=SEED,
                              note="CI conditions on observed pool completion schedule"))
            d=v[3]-v[1]-v[2]+v[0]
            lo,hi=ci(w@d)
            I.append(dict(metric="fixed_budget_"+name,contrast="(A3-A1)-(A2-A0)",effect=int(d.sum()),lo=lo,hi=hi,
                          targets=n,budget_s=cap))
    table(S/"P408_Paired_Effects.csv",L)
    table(S/"P408_Interaction_Analysis.csv",I)
    byseed=defaultdict(list)
    for r in csvrows(S/"P408_Reconstruction_Results.csv"):
        if r["phase"]=="formal":
            byseed[r["arm"],r["ckpt"]].append(r)
    table(S/"P408_Per_Checkpoint.csv",[
        dict(arm=a,checkpoint=s,requests=len(rows),qualifying=sum(r["valid"]=="True" for r in rows),
             p96_s=sum(float(r["wall_s"]) for r in rows),bridge_errors=sum(r["comparable"]=="False" for r in rows))
        for (a,s),rows in sorted(byseed.items())])

if __name__=="__main__":
    artifact_summary()
