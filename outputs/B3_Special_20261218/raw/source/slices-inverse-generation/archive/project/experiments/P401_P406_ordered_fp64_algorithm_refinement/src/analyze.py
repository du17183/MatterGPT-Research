from collections import Counter
from pathlib import Path
import gzip
import json
import numpy as np
from p400_common import OUT,EX,read,key,put,table
from b_analysis import same_geometry,force
from statistics import median

dirs={n:next(OUT.glob(f"P{n}_*")) for n in range(401,407)}
def w(n,file,rows):
    table(dirs[n]/f"P{n}_{file}.csv",rows)

def load(scope, manifest):
    b=OUT/"raw"/scope
    if not (b/"batch.json").is_file():raise RuntimeError(f"{scope} incomplete")
    values={}
    for j in manifest:
        values[j["id"]]=(j,{p.parent.name:read(p) for p in (b/key(j["id"])).glob("*/receipt.json")})
    return values

def equal_solver(x,y,keys):
    a,b=(r["optimizer"] for r in (x,y))
    if not a or not b:return None
    if len(a)!=len(b):return False
    return all(all(s.get(k)==t.get(k) for k in keys) for s,t in zip(a,b))

def exact(x,y):
    return equal_solver(x,y,("trace_sha","grad_trace_sha","point_trace_sha","x_end_sha","task","nit","f_end",
                             "target_sha","bounds_sha","physical_scalar_evaluations"))

def passed_scope(x,y):
    return exact(x,y) is not False and x["status"]==y["status"] and x.get("cif_sha")==y.get("cif_sha") and (
           bool(x["optimizer"])==bool(y["optimizer"])) and all(not t.get("failure") for r in (x,y) for t in r["optimizer"])

def paired_rows(data, baseline=None, geo=True):
    rows=[]
    for case,(j,runs) in data.items():
        ref=baseline or next(a for a in runs if a.endswith("_serial"))
        a=runs[ref]
        for arm,b in sorted(runs.items()):
            trace=exact(a,b)
            g=same_geometry(a,b) if geo else dict(both_cif=bool(a.get("cif_sha") and b.get("cif_sha")),
                       bytes=a.get("cif_sha")==b.get("cif_sha") if a.get("cif_sha") and b.get("cif_sha") else None)
            av,bv=(force(r) for r in (a,b))
            s=b["optimizer"]
            finish0=[r["task"] for r in a["optimizer"]]
            finish1=[r["task"] for r in s]
            k={"case":case,"source":j.get("kind","P116"),"composition":j.get("composition"),
               "atoms":j.get("atoms"),"tokens":j.get("tokens"),"reference":ref,"arm":arm,
               "status":b["status"],"reference_status":a["status"],"end_s":b["wall_s"],"cpu_s":b.get("cpu_s"),
               "stage2_s":sum(q["stage2_wall_s"] for q in s) if s else None,
               "stage2_count":len(s),"solver_dimensions":[q["solver_dimension"] for q in s],
               "process_peak_rss_kib":b.get("peak_kib"),"native_work_bytes_estimated":max((q["working_array_estimated_bytes"] for q in s),default=None),
               "workspace_bound_bytes":max((q["workspace_bound_bytes"] for q in s),default=None),
               "largest_batch_s":max((q["batch_max_s"] for q in s),default=None),
               "median_fg_s":median(q["median_fg_s"] for q in s if q["median_fg_s"] is not None) if any(q["median_fg_s"] is not None for q in s) else None,
               "trace_exact":trace,"gradient_exact":equal_solver(a,b,("grad_trace_sha",)),
               "objective_exact":equal_solver(a,b,("objectives_sha",)),
               "end_exact":equal_solver(a,b,("x_end_sha","f_end")),
               "termination_exact":finish0==finish1 if finish1 or finish0 else None,
               "tasks":finish1,"force":bv,"force_difference":bv-av if av is not None and bv is not None else None,
               "complete_solver":bool(s),"cif_sha":b.get("cif_sha"),"contract_ok":passed_scope(a,b),
               "receipt":str(OUT/"raw"/j["_scope"]/key(case)/arm/"receipt.json"),**g}
            for metric in ("logical_fun_requests","physical_scalar_evaluations","batch_invocations","gradient_requests",
                           "perturbation_evaluations","line_search_evaluations","cache_hits","failed_evaluations",
                           "retry_evaluations","optimizer_nfev","optimizer_njev","rejected_complete_fg"):
                k[metric]=sum(q[metric] for q in s) if s else None
            k["strict_cap"]=s[0]["physical_budget"] if s else None
            rows.append(k)
    return rows

def intervals(a,b,seed=401406):
    a,b=np.array(a),np.array(b)
    rng=np.random.default_rng(seed)
    idx=rng.integers(len(a),size=(20000,len(a)))
    dist=1-b[idx].sum(axis=1)/a[idx].sum(axis=1)
    med=np.median(1-b[idx]/a[idx],axis=1)
    return dict(n=len(a), effect=float(1-b.sum()/a.sum()), lo=float(np.quantile(dist,.025)),hi=float(np.quantile(dist,.975)),
        median=float(np.median(1-b/a)),median_lo=float(np.quantile(med,.025)),median_hi=float(np.quantile(med,.975)),boot=20000,seed=seed)

def timing(rows,references):
    tbl={}
    for r in rows:
        tbl.setdefault(r["case"],{})[r["arm"]]=r
    ref_order=sorted({r["arm"] for r in rows})
    obs=[]
    for ref in references:
        for arm in ref_order:
            if arm==ref:continue
            pairs=[(v[ref],v[arm]) for v in tbl.values()]
            if not pairs:continue
            # Group assignment is based on the reference only. Report all groups
            # in addition to the locked pooled endpoint.
            speed=median(v[0]["end_s"] for v in pairs)
            complexity=median(v[0]["tokens"] or 0 for v in pairs)
            for label,group in (("all",pairs),("fast",[p for p in pairs if p[0]["end_s"]<=speed]),
                                ("slow",[p for p in pairs if p[0]["end_s"]>speed]),
                                ("short",[p for p in pairs if (p[0]["tokens"] or 0)<=complexity]),
                                ("long",[p for p in pairs if (p[0]["tokens"] or 0)>complexity])):
                if label!="all" and ref!=references[0]:continue
                for metric in ("end_s","stage2_s","median_fg_s"):
                    values=[(a[metric],b[metric]) for a,b in group if a[metric] is not None and b[metric] is not None]
                    if values:
                        obs.append(dict(reference=ref,candidate=arm,stratum=label,metric=metric,**intervals(*zip(*values))))
    return obs

def marked(scope,tape):
    return load(scope,[j|{"_scope":scope} for j in tape])

def strat(table_rows):
    ret=[]
    for arm in sorted({r["arm"] for r in table_rows}):
        z=[r for r in table_rows if r["arm"]==arm]
        good=sum(r.get("cif_sha") is not None and r["status"]=="UNIQUE_CIF" for r in z)
        ret.append(dict(arm=arm,n=len(z),success=good,success_rate=good/len(z),both_cif=sum(r["both_cif"] for r in z),
            exact_cif=sum(r.get("bytes") is True for r in z),structural_matches=sum(r.get("match") is True for r in z),
            solved=sum(r["complete_solver"] for r in z),exact_trace=sum(r["trace_exact"] is True for r in z),
            exact_grad=sum(r["gradient_exact"] is True for r in z),objective_exact=sum(r["objective_exact"] is True for r in z),
            endpoint_exact=sum(r["end_exact"] is True for r in z),termination_exact=sum(r["termination_exact"] is True for r in z),
            maximum_force_abs_difference=max((abs(r["force_difference"]) for r in z if r["force_difference"] is not None),default=None),
            p50_s=float(np.quantile([r["end_s"] for r in z],.5)),p95_s=float(np.quantile([r["end_s"] for r in z],.95)),
            ms_per_success=sum(r["end_s"] for r in z)/good*1000 if good else None,
            rss_peak_kib=max((r["process_peak_rss_kib"] for r in z if r["process_peak_rss_kib"]),default=None),
            max_work_array_bytes=max((r["workspace_bound_bytes"] for r in z if r["workspace_bound_bytes"]),default=None),
            status_counts=dict(Counter(r["status"] for r in z))))
    return ret

def p402():
    tape=read(OUT/"manifests/development.json")
    data=marked("p402",tape)
    corrected=marked("p402_micro_corrected",tape)
    for k,(_,runs) in data.items():
        runs["native_micro"]=corrected[k][1]["native_micro"]
    rows=paired_rows(data)
    for row in rows:
        if row["arm"]=="native_micro":row["receipt"]=row["receipt"].replace("/raw/p402/","/raw/p402_micro_corrected/")
    all_micro=[]
    ops=[]
    for r in sorted((OUT/"raw/p402_micro_corrected").glob("*/native_micro/micro_*.json")):
        d=read(r)
        for t in d["tests"]:
            m=t|{"evidence":str(r)}
            for s in ("objective","gradient"):
                m.update({f"{s}_{k}":v for k,v in m.pop(s).items()})
            all_micro.append(m)
        ops.extend(dict(case=d["case"],solver=d["solver"],evidence=str(r),**v) for v in d["operations"])
    for name,subset in (("Batch_Size_Comparison",lambda r:r["name"]=="ascending"),
                        ("Perturbation_Order_Results",lambda r:r["name"] in ("reverse","shuffle")),
                        ("Chunking_Results",lambda r:r["policy"]=="ordered"),
                        ("Reduction_Order_Results",lambda r:r["policy"] in ("numpy","pairwise","unordered","original")),
                        ("Objective_Accuracy",lambda r:True),("Gradient_Accuracy",lambda r:True),
                        ("CPU_Thread_Results",lambda r:r["name"]=="threads")):
        w(402,name,[r for r in all_micro if subset(r)])
    w(402,"Solver_Trajectory_Results",rows)
    w(402,"Final_Geometry_Results",rows)
    w(401,"Objective_Intermediate_Differences",ops)
    gate_arms={"native_micro","native_reverse","native_shuffle","native_original","native_k4","native_k16"}
    rs=[r for r in rows if r["arm"] in gate_arms]
    ms=[r for r in all_micro if r["policy"] in ("ordered","original")]
    failures=[(r["case"],r["arm"]) for r in rs if not r["contract_ok"]]
    result=dict(passed=bool(ms) and len(rs)==len(tape)*len(gate_arms) and not failures and
                  all(r["objective_exact"] and r["gradient_exact"] for r in ms),
                failures=failures,scenario_n=len(all_micro),ordered_scenario_n=len(ms),
                ordered_objectives_exact=sum(r["objective_exact"] for r in ms),
                ordered_gradients_exact=sum(r["gradient_exact"] for r in ms),
                summaries=strat(rows),differing_ops=dict(Counter(r["step"] for r in ops if not r["exact"])))
    put(OUT/"manifests/p402_gate.json",result)
    print("P402 strict gate",result["passed"],failures,result["differing_ops"],flush=True)

def p403():
    x=read(EX/"P396_P400_final_second_contribution_validation/manifests/limit_jobs.json")
    jobs=marked("p403_witness",x)
    results=[]
    for mode in ("native","hard","cap","edge","maxiter"):
        selected={key:(j,{arm:r for arm,r in runs.items() if arm.startswith(mode+"_")}) for key,(j,runs) in jobs.items()}
        results.extend(paired_rows(selected))
    w(403,"Native_Stop_Semantics",[r for r in results if r["arm"].startswith(("native","maxiter"))])
    w(403,"Strict_Budget_Results",[r for r in results if r["strict_cap"]])
    ok=all(r["contract_ok"] and r["complete_solver"] and (
         not r["strict_cap"] or r["physical_scalar_evaluations"]<=r["strict_cap"]) for r in results)
    from objective_budget import replay
    for r in results:
        for fl in Path(r["receipt"]).parent.glob("trace_*.json.gz"):
            i=int(fl.name.split("_")[-1].split(".")[0])
            with gzip.open(fl,"rt") as f:
                v=replay(json.load(f)["budget"])
            receipt=read(Path(r["receipt"]))["optimizer"][i]
            assert v["physical_scalar_evaluations"]==receipt["physical_scalar_evaluations"]
    result=dict(passed=ok,counts={r["arm"]:(r["physical_scalar_evaluations"],r["tasks"]) for r in results})
    put(OUT/"manifests/p403_gate.json",result)
    print("P403 strict gate",result,flush=True)

def p404():
    tape=read(OUT/"manifests/development.json")
    rows=paired_rows(marked("p404",tape),"native_ordered",geo=False)
    for f in ("Batch_Size_Profile","Memory_Profile","Workspace_Analysis","Process_RSS","Runtime_Comparison","Trajectory_Consistency"):
        w(404,f,rows)
    allocated=[r for p in sorted((OUT/"raw/p404_alloc").glob("*/native_memprobe/memory_*.json")) for r in read(p)]
    w(404,"Allocator_Probe",allocated or [{"status":"NO_MEASURED_CONTEXT"}])
    comparisons=timing(rows,["native_ordered"])
    w(404,"Paired_Effects",comparisons)
    candidates=[r for r in comparisons if r["metric"]=="end_s" and r["stratum"]=="all" and
                r["candidate"].startswith("native_m") and r["lo"]>0 and r["effect"]>=.02
                and all(v["contract_ok"] for v in rows if v["arm"]==r["candidate"])]
    selected=max(candidates,key=lambda r:r["lo"])["candidate"].split("_")[1] if candidates else None
    put(OUT/"manifests/p404_gate.json",dict(selected=selected,summaries=strat(rows),timings=comparisons))
    print("P404 adaptive selection",selected,flush=True)

def p405():
    tape=read(OUT/"manifests/independent.json")
    w(405,"Test_Manifest",tape)
    all_rows=[]
    timings=[]
    summ=[]
    for mode in ("native","hard"):
        rows=paired_rows(marked(f"p405_{mode}",tape))
        all_rows.extend(rows)
        timings.extend([dict(protocol=mode,**r) for r in timing(rows,[mode+"_serial",mode+"_original",mode+"_numpy"])])
        summ.extend([dict(protocol=mode,**r) for r in strat(rows)])
    for filename in ("Strong_Baseline_Results","Objective_Consistency","Gradient_Consistency","Solver_Trajectory_Results",
                     "Budget_Results","Runtime_Results","Memory_Results","Geometry_Results"):
        w(405,filename,all_rows)
    w(405,"Paired_Effects",timings)
    w(405,"Arm_Summary",summ)
    put(OUT/"manifests/p405_summary.json",dict(summaries=summ,timings=timings))
    print("P405 paired",len(all_rows),flush=True)

if __name__=="__main__":
    import sys
    globals()["p"+sys.argv[1]]()
