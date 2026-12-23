"""Composition-paired comparisons and scientific endpoint accounting for P189."""
import csv
from collections import defaultdict,Counter
import json
import math
from pathlib import Path
from time import perf_counter
import numpy as np
from data189 import ROOT,OLD,D,write_csv,dump,sha,read_rows,edges
from gain179 import forest_form,subgroup
from periodic166 import Graph,equivalent
from pymatgen.core import Structure
from metrics111 import same_comp
from reference65 import matcher,pair
from geometry38 import profile,metric

P=ROOT/"P189_independent_validation"
ARMS=("B1_historical","M0","C1","C2_random","C3_periodic")


def geom_s(q):
    if q.get("cpu_receipt_s") is not None:
        return float(q["cpu_receipt_s"])
    if not q.get("source_path"):
        return 0.
    r=json.loads(Path(q["source_path"]).read_text())
    return float(r.get("wall_s",r.get("diagnostics",{}).get("release_wall_s",0.)))


def distances(profiles):
    if len(profiles)<2:
        return None
    q,_=metric(profiles)
    return float(q[np.triu_indices(len(q),1)].mean())


def topology(n, g):
    gs=Counter((u,v) for u,v,t in g)
    deg=Counter(q for u,v,t in g for q in (u,v))
    counts=Counter(gs.values())
    counts[0]=n*(n+1)//2-len(gs)
    labs=Counter(t for u,v,t in g)
    bundles=defaultdict(list)
    for u,v,t in g:
        bundles[u,v].append(t)
    co=Counter(tuple(sorted((a,b))) for labels in bundles.values() for i,a in enumerate(labels) for b in labels[i+1:])
    _,comp,wind=forest_form(n,g)
    hn,sn=subgroup(tuple(x for v in wind.values() for x in v))
    return dict(n=n,edges=len(g),has_multiedge=any(c>1 for c in gs.values()),maximum=max(gs.values(),default=0),
                min_deg=min(deg[i] for i in range(n)),degree_mean=sum(deg.values())/n,
                self_image=sum(u==v and any(t) for u,v,t in g),rank=len(sn),components=len(set(comp)),
                card_values=dict(sorted(counts.items())),labels=[(x,c) for x,c in sorted(labs.items())],
                cooc=[(x,c) for x,c in sorted(co.items())])


def compare(panel,groups,timing):
    n=len(panel)
    table=[]
    random=np.random.default_rng(185189)
    boot=random.integers(0,n,size=(20000,n))
    by={(r["target_id"],r["arm"]):r for r in groups}
    pairs=[("C3_periodic",c) for c in ("C1","C2_random","M0","B1_historical")]+[("C2_random","C1"),("M0","B1_historical")]
    resources={r["arm"]:r for r in timing}
    for cand,base in pairs:
        l,r=[np.array([[by[q,a][k] for q in panel] for a in (cand,base)],dtype=float) for k in ("unique","valid")]
        for k,s in (("unique",l),("valid",r),("geometry",np.array([[by[q,a]["geometry"] if by[q,a]["geometry"] is not None else np.nan
                     for q in panel] for a in (cand,base)],dtype=float))):
            allowed=np.isfinite(s).all(axis=0)
            t=s[:,allowed]
            m=t.shape[-1]
            if not m:
                table.append(dict(candidate=cand,reference=base,metric=k,status="NOT_EVALUABLE",pairs=0))
                continue
            indices=boot if m==n else np.random.default_rng(185189).integers(m,size=(20000,m))
            sampled=t[:,indices].mean(2)
            point=t.mean(1)
            diff=(sampled[0]-sampled[1])
            effect=point[0]-point[1]
            if k=="geometry":
                diff=diff/np.maximum(sampled[1],1e-10)
                effect/=max(point[1],1e-10)
            low,high=np.quantile(diff,[.025,.975])
            adj=np.quantile(diff,[.05/24,1-.05/24])
            table.append(dict(candidate=cand,reference=base,metric=k,status="MEASURED",pairs=m,candidate_mean=point[0],reference_mean=point[1],
                effect=effect,ci95_low=low,ci95_high=high,joint95_low=adj[0],joint95_high=adj[1],
                win=int(np.sum(t[0]>t[1])),tie=int(np.sum(t[0]==t[1])),loss=int(np.sum(t[0]<t[1]))))
        targets=[cand,base]
        adj_times=np.array([[by[q,a]["model_s"]+by[q,a]["readout_s"]+by[q,a]["cpu_s"]/16 for q in panel] for a in targets])
        fixed_times=np.array([resources[a]["serialized_pipeline_estimate_s"] for a in targets])
        adj_times*=fixed_times[:,None]/adj_times.sum(1,keepdims=True)
        counters=8*l
        point=counters.sum(1)/fixed_times
        pop=counters[:,boot].sum(2)/adj_times[:,boot].sum(2)
        gain=(pop[0]-pop[1])/np.maximum(1e-12,pop[1])
        ci=np.quantile(gain,[.025,.975])
        table.append(dict(candidate=cand,reference=base,metric="unique_throughput_relative",status="STAGE_TIME_REPLAY_ESTIMATE",pairs=n,
            candidate_mean=point[0],reference_mean=point[1],effect=(point[0]-point[1])/max(1e-12,point[1]),ci95_low=ci[0],ci95_high=ci[1]))
        token_counts=[149 if a in ("M0","B1_historical") else 230 for a in targets]
        flops=np.array([[(8*3*(20*L*96**2+4*L**2*96))*by[q,a]["physical_calls"] for q in panel] for a,L in zip(targets,token_counts,strict=True)])
        for name,resource,unit in (("observed_model_and_sampling_time",np.array([[by[q,a]["model_s"] for q in panel] for a in targets]),"seconds"),
                              ("estimated_principal_FLOPs",flops,"FLOPs"),("replayed_end_to_end_time",adj_times,"seconds")):
            cap=resource.sum(1).min()
            mask=resource.cumsum(1)<=cap*(1+1e-12)
            counts=(mask*counters).sum(1)
            table.append(dict(candidate=cand,reference=base,metric=name,status="COMPOSITION_PREFIX_REPLAY",pairs=n,
                 candidate_mean=counts[0],reference_mean=counts[1],effect=counts[0]-counts[1],matching_budget=cap,budget_unit=unit,
                 arm_targets=int(mask[0].sum()),reference_targets=int(mask[1].sum())))
    write_csv(P/"P189_Paired_Effects.csv",table)
    return table


def run():
    timer=perf_counter()
    cohort=[r for r in csv.DictReader((D/"panel_manifest.csv").open()) if r["phase"]=="Discovery"]
    panel=tuple(r["id"] for r in cohort)
    refs={r["id"]:r for r in read_rows() if r["id"] in panel}
    stats=[]
    stats=[]
    endpoint=[]
    groups=[]
    timing=[]
    error=[]
    matches={}
    geneq={}
    stcache={}
    graph_outputs=[]
    matches_solver=matcher()
    for arm in ARMS:
        wp=P/"p96_shared_recovery"/arm
        geom_timer=json.loads((wp/"geometry_receipt.json").read_text())
        rs=json.loads((wp/"endpoint_records.json").read_text())
        assert len(rs)==512
        sets=defaultdict(list)
        for r in rs:
            sets[r["target_id"]].append(r)
        costs={}
        for q in panel:
            rows=sets[q]
            atom=refs[q]["atoms"]
            ref_edges=edges(refs[q])
            ref=Graph.from_edges(tuple(atom),ref_edges)
            ref_counts=Counter((u,v) for u,v,_ in ref_edges)
            assert len(rows)==8
            E2=[]
            E3=[]
            fp=[]
            e2_unknown=0
            e2_new=0
            reasonable=0
            for rec in rows:
                p=rec["geometry"]; cid=rec["request"]
                stime=geom_s(p)
                if p.get("key"):
                    costs[p["key"]]=stime
                g=tuple((u,v,tuple(t)) for u,v,t in rec["graph"])
                t=topology(len(atom),g)
                pred_counts=Counter((u,v) for u,v,_ in g)
                pair_cardinality_MAE=sum(abs(pred_counts[k]-ref_counts[k]) for k in set(pred_counts)|set(ref_counts))/(len(atom)*(len(atom)+1)/2)
                graph_outputs.append(dict(arm=arm,target_id=q,request=cid,status=rec["status"],**t,pair_cardinality_MAE=pair_cardinality_MAE))
                if rec["slices"]:
                    graph=Graph.from_edges(tuple(atom),g)
                    def match_e2(u,v):
                        key=(u,v)
                        if key not in geneq:
                            geneq[key]=equivalent(u,v).verdict
                        return geneq[key]
                    found=match_e2(graph,ref)
                    e2_unknown+=found=="UNKNOWN"; e2_new+=found=="DIFFERENT"
                    z={match_e2(graph,v) for v in E2}
                    if "EQUAL" not in z:
                        E2.append(graph)
                        e2_unknown+="UNKNOWN" in z
                unique=False
                composition=False
                f=p.get("cif")
                if p["valid"]:
                    key=p["cif_sha256"]; assert sha(Path(f))==key
                    if key not in stcache:
                        s=Structure.from_file(f)
                        try:
                            value=profile(s)
                        except (ValueError,TypeError,ArithmeticError,RuntimeError,IndexError) as err:
                            error.append(dict(request=cid,arm=arm,feature="fingerprint",error=repr(err)))
                            value=None
                        stcache[key]=(s,value)
                    s,value=stcache[key]
                    composition=same_comp(s,atom)
                    if composition:
                        reasonable+=1
                        found=False
                        for item in E3:
                            k=tuple(sorted((item,key)))
                            if k not in matches:
                                matches[k]=(k[0]==k[1] or pair(matches_solver,stcache[k[0]][0],stcache[k[1]][0])[0])
                            found|=matches[k]
                        if not found:
                            E3.append(key); unique=True
                        if value is not None:
                            fp.append(value)
                endpoint.append(dict(arm=arm,target_id=q,request=cid,checkpoint=rec["checkpoint"],status=p["status"],
                    graph_accepted=rec["status"]=="ACCEPTED",C2=rec["C2"],native=rec["native"],serialized=rec["serialized"],
                    CIF_parsed=p.get("parsed",False),reasonable_CIF=bool(p["valid"] and composition),
                    composition_at_valid=composition if p["valid"] else None,unique=unique,cif=f,cif_sha256=p.get("cif_sha256"),
                    reconstruct_s=stime,generator_status=rec["status"],source_path=p.get("source_path")))
            groups.append(dict(arm=arm,target_id=q,valid=reasonable/8,unique=len(E3)/8,geometry=distances(fp),
                fingerprint_n=len(fp),E2_classes=len(E2),E2_unknown=e2_unknown,E2_different_from_source=e2_new,
                accepted=sum(r["status"]=="ACCEPTED" for r in rows),
                readout_s=sum(r["readout_s"] for r in rows),c2_s=sum(r["c2_s"] for r in rows),native_s=sum(r["native_s"] for r in rows),
                model_s=rows[0]["model_batch_s"],pure_model_s=rows[0].get("model_only_batch_s"),
                set_or_bernoulli_s=rows[0].get("set_sample_batch_s"),
                steps=rows[0]["step_count"],physical_calls=rows[0]["physical_batch_forwards"],
                cpu_s=sum(geom_s(r["geometry"]) for r in rows)))
        arm_group=[r for r in groups if r["arm"]==arm]
        arm_end=[r for r in endpoint if r["arm"]==arm]
        elapsed=sum(r["model_s"] for r in arm_group)
        rd=sum(r["readout_s"] for r in arm_group)
        lanes=np.zeros(16,dtype=float)
        for k in sorted(costs):
            lanes[lanes.argmin()]+=costs[k]
        est=elapsed+rd+float(lanes.max())
        timings=[r["pure_model_s"] for r in arm_group if r["pure_model_s"] is not None]
        timing.append(dict(arm=arm,stage="Discovery",samples=512,model_and_sampling_s=elapsed,
                    pure_model_s=sum(timings) if timings else None,
                    independent_bernoulli_sampling_s=sum(r["set_or_bernoulli_s"] for r in arm_group) if timings else None,
                    head_DP_s=0.0,physical_call_count=sum(r["physical_calls"] for r in arm_group),
                    serialization_and_C2_s=rd,C2_s=sum(r["c2_s"] for r in arm_group),
                    native_s=sum(r["native_s"] for r in arm_group),
                    P96_job_sum_s=float(sum(costs.values())),P96_actual_wall_s=geom_timer["seconds"],
                    P96_replayed_wall_s=float(lanes.max()),P96_cache_hits=geom_timer["cache_hits"],CPU_workers=16,
                    serialized_pipeline_estimate_s=est))
        counts={x:sum(bool(r[x]) for r in arm_end) for x in ("graph_accepted","C2","native","serialized","CIF_parsed","reasonable_CIF","unique")}
        stats.append(dict(arm=arm,status="MEASURED",targets=len(panel),requests=512,selection="RAW",training_seed=18001 if arm=="B1_historical" else 18501,
                     **counts,mean_pair_geometry=float(np.mean([r["geometry"] for r in arm_group if r["geometry"] is not None])),
                     graph_unique=sum(r["E2_classes"] for r in arm_group),graph_ambiguity=sum(r["E2_unknown"] for r in arm_group),
                     graph_different_from_target=sum(r["E2_different_from_source"] for r in arm_group),
                     reasonable_unique_per_min_est=60*counts["unique"]/est,status_counts=dict(Counter(r["status"] for r in arm_end))))
        print("METRICS",arm,counts,perf_counter()-timer,flush=True)
    refs_graph=[dict(arm="REFERENCE",target_id=q,request=q,status="REFERENCE",**topology(len(refs[q]["atoms"]),edges(refs[q]))) for q in panel]
    write_csv(ROOT/"P189_Composition_Conditioned_Results.csv",stats)
    write_csv(ROOT/"P189_CIF_Reconstruction_Results.csv",endpoint)
    write_csv(ROOT/"P189_End_to_End_Efficiency.csv",timing)
    write_csv(P/"P189_Target_Level_Outcomes.csv",groups)
    with (P/"P189_Graph_Structures.jsonl").open("w") as f:
        for r in graph_outputs+refs_graph:
            f.write(json.dumps(r)+"\n")
    compare(panel,groups,timing)
    dump(P/"errors_and_wall.json",dict(errors=error,wall_s=perf_counter()-timer))

if __name__=="__main__":
    run()
