"""Discovery analysis in target/pair units. No changes to inference or historical evaluation."""
import csv
from collections import defaultdict, Counter
from itertools import combinations
import json
from pathlib import Path
from time import perf_counter
import numpy as np

from codec184 import ROOT, read_rows, edges, expanded, dump, write_csv, sha, signed
from gfs184 import bellman
from gain179 import forest_form, subgroup
from periodic166 import parse, Graph, equivalent
from pymatgen.core import Structure
from metrics111 import same_comp
from geometry38 import profile, metric
from reference65 import matcher, pair

PHASE=ROOT/"P184_independent_generation"
ARMS=("B1","B2","B3","B4","B5","B6")
METRICS=("valid","unique","geometry")
SPEC=json.loads((ROOT/"data/domain.json").read_text())


def graph_rec(g):
    return tuple((u,v,tuple(t)) for u,v,t in g)


def graph_diag(nodes,g):
    coords, comps, winds = forest_form(nodes,g)
    pool=tuple(w for values in winds.values() for w in values)
    hnf,snf=subgroup(pool)
    pairs=Counter((u,v) for u,v,_ in g)
    degrees=[0]*nodes
    for u,v,t in g:
        degrees[u]+=1
        degrees[v]+=1
    return dict(n=nodes,m=len(g),graph_parallel=any(z>=2 for z in pairs.values()),self_image=any(u==v and any(t) for u,v,t in g),
         quotient_components=len(set(comps)),rank=len(snf),snf=" ".join(map(str,snf)),
         max_abs_gain=max((max(map(abs,t)) for _,_,t in g),default=0),degree_mean=sum(degrees)/nodes,
         nonzero_cycle_mean=float(np.mean([max(map(abs,t)) for t in pool])) if pool else 0.0)


def closure_key(atom,g):
    """For pure gauge validation only. Node and lattice basis remain fixed."""
    return (tuple(atom),tuple(sorted(expanded(len(atom),signed(g))[0])))


def cpu_s(geom):
    r=geom.get("source_path")
    if not r:
        return 0.
    obj=json.loads(Path(r).read_text())
    return float(obj.get("wall_s",obj.get("diagnostics",{}).get("release_wall_s",0.)))


def endpoint_analysis():
    cfg=csv.DictReader((PHASE/"P184_Discovery_Targets.csv").open())
    ids=[r["id"] for r in cfg]
    refs={r["id"]:r for r in read_rows() if r["id"] in ids}
    per_graph=[]
    per_req=[]
    metrics=[]
    errors=[]
    times=[]
    e2_cached={}
    e3_cached={}
    fp_cache={}
    matcher_obj=matcher()
    tabs={}
    for arm in ARMS:
        folder=PHASE/"p96_shared_recovery"/arm
        rows=json.loads((folder/"endpoint_records.json").read_text())
        assert len(rows)==512
        geometry_run=json.loads((folder/"geometry_receipt.json").read_text())
        grouped=defaultdict(list)
        for r in rows:
            grouped[r["target_id"]].append(r)
        tabs[arm]={r["request"]:r for r in rows}
        gpu_s=0.
        cpu_sum=0.
        for q in ids:
            item=grouped[q]
            assert len(item)==8
            reference=refs[q]
            atoms=reference["atoms"]
            ref_graph=Graph.from_edges(tuple(atoms),edges(reference))
            good=[]
            geometry_fp=[]
            e2=[]
            n_fresh=0
            n_e2_uncertain=0
            elapsed=item[0]["model_batch_s"]
            readout=sum(r["readout_s"] for r in item)
            cpu=sum(cpu_s(r["geometry"]) for r in item)
            gpu_s+=elapsed+readout
            cpu_sum+=cpu
            for r in item:
                geometry=r["geometry"]
                name=r["request"]
                coords=graph_rec(r["graph"])
                core=closure_key(atoms,coords)
                data=graph_diag(len(atoms),coords)
                # Compute the mathematical cube feasibility even on unprojected controls.
                actual_gauge=bellman(len(atoms),coords)[0] is not None if r["status"]!="EVENT_PROPOSALS_EXHAUSTED" else False
                data.update(arm=arm,target=q,request=name,status=r["status"],cube_feasible=actual_gauge,
                            valid_graph=r["status"]!="EVENT_PROPOSALS_EXHAUSTED",passed=r["status"]=="ACCEPTED")
                if r["slices"]:
                    _,a,x,_=parse(r["slices"])
                    assert closure_key(a,x)==core
                    assert len(x)==len(coords)
                    data["readout_pure_gauge"]=True
                    data["native_max_abs_gain"]=max(max(map(abs,t)) for _,_,t in x)
                    g=Graph.from_edges(tuple(a),x)
                    def equiv(left,right):
                        k=tuple(sorted((repr(left),repr(right))))
                        if k not in e2_cached:
                            e2_cached[k]=equivalent(left,right).verdict
                        return e2_cached[k]
                    got=equiv(g,ref_graph)
                    n_fresh+=got=="DIFFERENT"
                    if got=="UNKNOWN":
                        n_e2_uncertain+=1
                    prior=[equiv(e,g) for e in e2]
                    if "EQUAL" not in prior:
                        if "UNKNOWN" in prior:
                            n_e2_uncertain+=1
                        e2.append(g)
                per_graph.append(data)
                file=geometry.get("cif")
                parsed=bool(geometry.get("parsed",False))
                reasonable=bool(geometry["valid"])
                unique=False
                kept=False
                if reasonable:
                    digest=geometry["cif_sha256"]
                    assert sha(Path(file))==digest
                    if digest not in fp_cache:
                        st=Structure.from_file(file)
                        try:
                            fp=profile(st)
                        except (ValueError,TypeError,RuntimeError,ArithmeticError,IndexError) as exc:
                            errors.append(dict(arm=arm,request=name,stage="profile",error=repr(exc)))
                            fp=None
                        fp_cache[digest]=(st,fp)
                    st,fp=fp_cache[digest]
                    kept=same_comp(st,atoms)
                    if kept:
                        related=False
                        for second,other in good:
                            k=tuple(sorted((digest,second)))
                            if k not in e3_cached:
                                try:
                                    e3_cached[k]=pair(matcher_obj,st,other)[0]
                                except (ValueError,TypeError,RuntimeError,ArithmeticError,IndexError) as exc:
                                    errors.append(dict(arm=arm,request=name,stage="E3",error=repr(exc)))
                                    raise
                            related=related or e3_cached[k]
                        if not related:
                            good.append((digest,st))
                            unique=True
                        if fp is not None:
                            geometry_fp.append(fp)
                per_req.append(dict(arm=arm,target=q,request=name,generated_graph=data["valid_graph"],cube_feasible=actual_gauge,
                      serialization=r["serialized"],native=r["native"],C2=r["C2"],accepted=data["passed"],CIF_parsed=parsed,
                      reasonable_CIF=kept,composition_correct_CIF=kept if reasonable else None,E3_unique=unique,
                      status=geometry["status"],relax=geometry.get("relax_converged"),cif=file,
                      cif_sha256=geometry.get("cif_sha256"),geometry_receipt=geometry.get("source_path")))
            position=len(per_req)-len(item)
            cov=0
            mean_dist=None
            if len(geometry_fp)>1:
                distances,_=metric(geometry_fp)
                mean_dist=float(np.mean(distances[np.triu_indices(len(geometry_fp),1)]))
                cov=len(geometry_fp)*(len(geometry_fp)-1)//2
            metrics.append(dict(arm=arm,target=q,valid=sum(r["reasonable_CIF"] for r in per_req[position:])/8,
                                unique=len(good)/8,geometry=mean_dist,fingerprint_pairs=cov,
                                E2_classes_provisional=len(e2),E2_uncertain_comparisons=n_e2_uncertain,E2_diff_from_source=n_fresh,
                                accepted=sum(r["status"]=="ACCEPTED" for r in item)/8,readout_s=readout,
                                gpu_model_plus_online_s=elapsed,cpu_worker_s=cpu,logical_steps=item[0]["step_count"],
                                physical_forward=item[0]["physical_batch_forwards"],proposal_count=sum(r["proposals"] for r in item),
                                check_count=sum(r["checks"] for r in item),gauge_rejections=sum(r["reject_gauge"] for r in item),
                                eq_solve_s=sum(r["solve_s"] for r in item),terminal_solve_s=sum(r["terminal_solve_s"] for r in item)))
        # Charge duplicate work to all arms by replaying the same FIFO/list-scheduling
        # model on frozen per-job times. The shapes and CPU tools are identical.
        bins=np.zeros(geometry_run['workers'],dtype=float)
        jobs={r['geometry']['key']:cpu_s(r['geometry']) for r in rows if r['status']=="ACCEPTED"}
        for item in sorted(jobs):
            bins[bins.argmin()]+=jobs[item]
        replay_wall=float(bins.max())
        times.append(dict(arm=arm,input=len(rows),GPU_launch_span_model_plus_readout_s=gpu_s,reconstruction_wall_observed_s=geometry_run['seconds'],
             CPU_worker_s=cpu_sum,CPU_workers=geometry_run["workers"],reconstruction_jobs=geometry_run["unique_jobs"],
             P96_new_jobs=geometry_run["new_jobs"],P96_reuse=geometry_run["cache_hits"],
             reconstruction_wall_replay_estimate_s=replay_wall,standalone_pipeline_sum_s=gpu_s+replay_wall,
             nominal_GFLOPs_per_group_forward=forward_flops()/1e9))
    ref_out=[dict(arm="REAL_REFERENCE",target=q,request=q,**graph_diag(len(refs[q]["atoms"]),edges(refs[q]))) for q in ids]
    write_csv(PHASE/"P184_Graph_Distribution_Per_Request.csv",per_graph+ref_out)
    write_csv(ROOT/"P184_CIF_Reconstruction_Results.csv",per_req)
    write_csv(ROOT/"P184_Independent_Generation_Results.csv",metrics)
    write_csv(ROOT/"P184_Inference_Cost_Comparison.csv",times)
    dump(PHASE/"metrics_errors.json",errors)
    for arm in ("B5","B6"):
        assert set(tabs[arm])==set(tabs["B4"])
    t5,t6=tabs["B5"],tabs["B6"]
    compare=tuple(["graph","slot_events","status","slices","checks","proposals","reject_gauge"])
    assert all(all(t5[name][key]==t6[name][key] for key in compare) for name in t5)
    for arm in ("B3","B4"):
        assert all(tabs[arm][k]["graph"]==tabs["B2"][k]["graph"] for k in tabs[arm])
    support=[dict(arm=arm,planned_requests=512,**{key:sum(bool(x[key]) for x in per_req if x["arm"]==arm) for key in (
                   "generated_graph","cube_feasible","serialization","native","C2","accepted","CIF_parsed","reasonable_CIF","E3_unique")},
                  status_counts=json.dumps(Counter(x["status"] for x in per_req if x["arm"]==arm),sort_keys=True)) for arm in ARMS]
    write_csv(PHASE/"P184_Arm_Totals.csv",support)
    compare_results(ids,metrics,times)
    dump(PHASE/"outcome.json",dict(totals=support,matched_B5_B6=len(t5),matches_SMT_GFS_native=sum(tabs["B3"][k]["status"]==tabs["B4"][k]["status"] for k in tabs["B4"]),
          unique_B5_B6_same_input_slices=sum(t5[k]["slices"]==t6[k]["slices"] for k in t5),errors=len(errors)))


def forward_flops():
    """Principal attention/linear matmul FLOPs for one batch of eight target rows."""
    n=SPEC["nodes"]+SPEC["slots"]
    w=96
    return 8*3*(20*n*w*w+4*n*n*w)


def compare_results(ids,metrics,times):
    key={(r["arm"],r["target"]):r for r in metrics}
    boot=np.random.default_rng(180184).integers(0,len(ids),size=(20000,len(ids)))
    summary=[]
    time_by={x["arm"]:x for x in times}
    for left,right in (("B6","B1"),("B6","B4"),("B6","B5"),("B4","B3"),("B2","B1")):
        arms=[[key[arm,q] for q in ids] for arm in (left,right)]
        for col in METRICS:
            v=np.array([[np.nan if x[col] is None else x[col] for x in a] for a in arms])
            vm=v[:,np.isfinite(v).all(axis=0)]
            if vm.shape[1]==0:
                summary.append(dict(metric=col,left=left,right=right,status="NOT_EVALUABLE",pairs=0))
                continue
            if vm.shape[1]==len(ids):
                bx=boot
            else:
                bx=np.random.default_rng(180184).integers(0,vm.shape[1],size=(20000,vm.shape[1]))
            diff=vm[0]-vm[1]
            if col=="geometry":
                denom=vm[1,bx].mean(1)
                res=(vm[0,bx].mean(1)-denom)/np.maximum(denom,1e-12)
                result=(vm[0].mean()-vm[1].mean())/max(vm[1].mean(),1e-12)
                col="relative_geometry"
            else:
                res=diff[bx].mean(1)
                result=diff.mean()
            lo,hi=np.quantile(res,[.025,.975])
            # Six guardrail decisions and two primary comparisons: family of eight.
            adj=np.quantile(res,[.05/(2*8),1-.05/(2*8)])
            summary.append(dict(metric=col,left=left,right=right,status="MEASURED",pairs=len(diff),
                        left_mean=vm[0].mean(),right_mean=vm[1].mean(),effect=result,ci95_low=lo,ci95_high=hi,
                        simultaneous95_low=adj[0],simultaneous95_high=adj[1],win=int(sum(diff>0)),tie=int(sum(diff==0)),loss=int(sum(diff<0))))
        v=np.array([[8*x["unique"] for x in a] for a in arms])
        sampled=np.array([[x["gpu_model_plus_online_s"]+x["readout_s"]+x["cpu_worker_s"]/16 for x in a] for a in arms])
        # Use the observed equal-worker phase wall for point estimate; add group-varying
        # timings for paired resampling calibrated to the observed total of each arm.
        pipeline=np.array([time_by[arm]["standalone_pipeline_sum_s"] for arm in (left,right)])
        c=sampled*(pipeline[:,None]/sampled.sum(1,keepdims=True))
        value=v.sum(1)/pipeline
        timeline=v[:,boot].sum(2)/c[:,boot].sum(2)
        ratio=np.divide(timeline[0],timeline[1],out=np.full(len(boot),np.nan),where=timeline[1]>0)-1
        finite=ratio[np.isfinite(ratio)]
        summary.append(dict(metric="relative_unique_throughput_stage_sum",left=left,right=right,status="ESTIMATED_FROM_MEASURED_STAGES",
                      pairs=len(ids),left_mean=value[0],right_mean=value[1],effect=value[0]/value[1]-1 if value[1]>0 else None,
                      ci95_low=np.quantile(finite,.025) if len(finite) else None,ci95_high=np.quantile(finite,.975) if len(finite) else None,
                      simultaneous95_low=np.quantile(finite,.05/16) if len(finite) else None,
                      simultaneous95_high=np.quantile(finite,1-.05/16) if len(finite) else None))
        costs=np.array([[x["physical_forward"]*forward_flops() for x in z] for z in arms])
        for method,co in (("fixed_model_flops_estimate",costs),("fixed_stage_time_estimate",c)):
            cap=co.sum(1).min()
            take=(co.cumsum(1)<=cap*(1+1e-12))
            summary.append(dict(metric=method,left=left,right=right,status="OBSERVED_TARGET_PREFIX_REPLAY",
                          left_mean=float((take[0]*v[0]).sum()),right_mean=float((take[1]*v[1]).sum()),
                          effect=float((take[0]*v[0]).sum()-(take[1]*v[1]).sum()),pairs=len(ids),
                          left_targets=int(take[0].sum()),right_targets=int(take[1].sum()),budget=cap))
    write_csv(ROOT/"P184_Quality_Comparison.csv",summary)


if __name__=="__main__":
    endpoint_analysis()
