"""Target-paired policy comparisons, formal gates, and missed-opportunity analyses."""
from collections import defaultdict, Counter
from dataclasses import asdict
from itertools import combinations
from statistics import mean
from time import perf_counter

import numpy as np

from common import DIR, M, R, SEED, key, md, read, rows, save, table, verify, sha
from data import equivalent
from P412_Early_Stopping_Algorithms import Policy
from models import train, apply
from replay import CAPS, fixed_budget, fixed_request, read_for_prediction
from selector import HistoricalEvaluator, greedy_classes

BOOT=20000
FLOORS={"unique_per_slot":-.02,"joint_per_slot":-.03,"geometry_relative":-.05}
FIXED=(Policy("A0_full","R0","fixed"),)+tuple(Policy(f"A{i}_K{k}","R0","fixed",fixed=k)
                for i,k in ((1,3),(2,4),(3,5)))+tuple(Policy(f"fixed_K{k}","R0","fixed",fixed=k) for k in (6,7))
SIMPLE_NAMES={x.name for x in FIXED}|{"A4_E1","A5_E2"}
THREE=(9301,9302,9303)

def intervals(values):
    a,b=np.quantile(values,[.025,.975])
    return float(a),float(b)

class TargetStats:
    def __init__(self,targets):
        self.keys=sorted((cat,t) for t,cat in targets.items())
        self.n=len(self.keys)
        generator=np.random.default_rng(SEED)
        self.boot=np.column_stack([generator.multinomial(n,[1/n]*n,size=BOOT)
                    for cat in sorted(set(targets.values())) if (n:=sum(c==cat for c in targets.values()))])

    def compare(self,left,right,metric,kind="difference"):
        x=np.array([left[t][metric] for _,t in self.keys],dtype=float)
        y=np.array([right[t][metric] for _,t in self.keys],dtype=float)
        if kind=="reduction":
            z=1-(self.boot@x)/(self.boot@y)
            effect=1-x.sum()/y.sum()
        elif kind=="relative":
            denom=self.boot@y
            z=np.divide(self.boot@x-denom,denom,out=np.full_like(denom,np.nan,dtype=float),where=denom>0)
            z=z[np.isfinite(z)]
            effect=(x.sum()/y.sum()-1) if y.sum() else None
        else:
            z=(self.boot@(x-y))/self.n
            effect=(x-y).mean()
        if not len(z):
            lo=hi=None
        else:
            lo,hi=intervals(z)
        return dict(metric=metric,effect=float(effect) if effect is not None else None,lo=lo,hi=hi,
                    n_targets=self.n,n_bootstrap=BOOT,mode=kind, old_mean=float(y.mean()),new_mean=float(x.mean()))

def prepare_policies(pools,full):
    reference=[r["geom"] for r in full if r["unique"]==3]
    quant={p:float(np.quantile(reference,p/100)) for p in (25,50,75)}
    early=[Policy("A4_E1","R0","E1"),Policy("A5_E2","R0","E2")]
    early += [Policy("A6_E3_P"+str(p),"R0","E3",threshold=quant[p]) for p in quant]
    early += [Policy("A7_E4_"+str(e),"R0","E4",threshold=quant[50],epsilon=e) for e in (.005,.015,.03)]
    ranked=[]
    for name in [f"R{i}" for i in range(10) if i!=4]+["R3_D01","R9_D01"]:
        ranked.append(Policy(name+"_E3",name,"E3",threshold=quant[50]))
    ranked.extend(Policy(f"{order}_{stop}_ablation",order,stop,threshold=quant[50]) for order in ("R3","R9")
                  for stop in ("E1","E2"))
    ranked.append(Policy("R9B_E3","R9","E3",threshold=quant[50],dual=True))
    return FIXED+tuple(early+ranked),quant

def for_target(records,match_db):
    buckets=defaultdict(list)
    for r in records:
        buckets[r["target"]].append(r)
    out={}
    for t,group in buckets.items():
        ordered=sorted(group,key=lambda r:r["checkpoint"])
        assert [r["checkpoint"] for r in ordered]==list(THREE)
        hashes=[q for r in ordered for q in r["selected_hashes"]]
        families=greedy_classes(range(len(hashes)),lambda a,b:equivalent(match_db[t],hashes[a],hashes[b]))
        out[t]=dict(category=ordered[0]["category"],calls=sum(r["calls"] for r in ordered),
            skipped=sum(r["skipped_calls"] for r in ordered),valid_per_slot=sum(r["valid"] for r in ordered)/9,
            unique_per_slot=sum(r["unique"] for r in ordered)/9,unique_target=len(set(families.values())),
            joint_per_slot=sum(r["joint"] for r in ordered)/9,eform_per_slot=sum(r["eform"] for r in ordered)/9,
            gap_per_slot=sum(r["gap"] for r in ordered)/9,geometry=mean(r["geom"] for r in ordered),
            p0=mean(r["p0"] for r in ordered),wall=sum(r["wall"] for r in ordered),cpu=sum(r["cpu"] for r in ordered),
            total_service=sum(r["total_service"] for r in ordered),policy_s=sum(r["policy_s"] for r in ordered),
            physical_count=sum(r["physical_count"] for r in ordered))
    return out

def compare_fixed(metrics,base,stats,name,reference):
    out=[]
    for m in ("unique_per_slot","joint_per_slot","valid_per_slot","eform_per_slot","gap_per_slot","unique_target",
              "geometry","p0","policy_s","physical_count","calls","wall","cpu","total_service"):
        mode="reduction" if m in ("wall","cpu","total_service") else "difference"
        out.append(dict(policy=name,comparison=reference,**stats.compare(metrics,base,m,mode)))
    relative=stats.compare(metrics,base,"geometry","relative")
    relative["metric"]="geometry_relative"
    out.append(dict(policy=name,comparison=reference,**relative))
    return out

def gates(effects,budget_effect):
    metrics={r["metric"]:r for r in effects}
    guard={k:(metrics[k]["lo"] is not None and metrics[k]["lo"]>=v) for k,v in FLOORS.items()}
    q=metrics["total_service"]
    reached_cost=q["effect"]>=.10 and q["lo"]>0
    reached_budget=budget_effect["effect"] is not None and budget_effect["effect"]>=.10 and budget_effect["lo"]>0
    return dict(unique_pass=guard["unique_per_slot"],joint_pass=guard["joint_per_slot"],
                diversity_pass=guard["geometry_relative"],guard=all(guard.values()),
                cost_gate=reached_cost,budget_gate=reached_budget,admitted=all(guard.values()) and (reached_cost or reached_budget))

def stop_loss(pool, result, baseline, backend):
    slots=result["selected"]
    unchosen=set(result["skipped"])
    focus={i for i in unchosen if pool["outcomes"][i]["valid"] and pool["outcomes"][i]["P0_error"] is not None and
                                pool["outcomes"][i]["P0_error"]<=.35 and pool["outcomes"][i]["joint"]}
    novelty=len(set(baseline["selected"])&focus)
    metrics=dict(unique_decrease=result["unique"]<baseline["unique"],
                 joint_decrease=result["joint"]<baseline["joint"],
                 geometry_below_95=result["geom"]+1e-12<.95*baseline["geom"],
                 baseline_high_quality_skipped=novelty)
    metrics["guard_miss"]=bool(metrics["unique_decrease"] or metrics["joint_decrease"] or metrics["geometry_below_95"])
    return dict(policy=result["policy"],target=result["target"],seed=result["checkpoint"],stopped_early=bool(unchosen),
                skipped_candidates=len(unchosen),high_quality_skipped=len(focus),
                full_anchor_not_seen=baseline["selected"][0] in unchosen,
                wall_saved=baseline["wall"]-result["wall"],**metrics)

def compact_metrics(policies_summary):
    return policies_summary or [dict(status="NOT_RUN", reason="No eligible study arm")]

def dev():
    start=perf_counter()
    pools=read(R/"development_pools.json")
    db=read(R/"development_matches.json")["pairs"]
    c=[p for p in pools if p["decode"]=="C2"]
    reference=[p for p in pools if p["decode"]=="C0"]
    refs=[fixed_request(p,FIXED[0],"B3",(None,None,0.),HistoricalEvaluator(p)) for p in c]
    if read(M/"oracle_gate.json")["gate"]:
        policies,quant=prepare_policies(c,refs)
        predictions=train(pools)
    else:
        policies=FIXED+(Policy("A4_E1","R0","E1"),)
        quant={}
        predictions={}
    provenance={p["target"]:p["category"] for p in c}
    paired=TargetStats(provenance)
    maps={}
    budgets={}
    timeline=[]
    capacity={}
    traces=[]
    rows_by_arm=[]
    regrets=[]
    baseref={(r["target"],r["checkpoint"]):r for r in refs}
    for method in policies:
        started=perf_counter()
        response=[fixed_request(p,method,"B3",read_for_prediction(p,predictions),HistoricalEvaluator(p)) for p in c]
        maps[method.name]=for_target(response,db)
        traces.extend(response)
        regrets.extend(stop_loss(p,r,baseref[p["target"],p["checkpoint"]],"B3") for p,r in zip(c,response,strict=True))
        for cap in CAPS:
            sums,target,events=fixed_budget(c,method,"B3",predictions,db,cap)
            budgets[method.name,cap]={r["target"]:r for r in target}
            timeline.append(sums)
            capacity[method.name,cap]=sums["reasonable_unique"]
            save(R/(method.name+"_cap"+str(int(cap))+".json"),events)
        debug=maps[method.name]
        rows_by_arm.append(dict(policy=method.name,order=method.order,stop=method.stopping,threshold=method.threshold,
             epsilon=method.epsilon,fixed_k=method.fixed,pools=len(c),targets=len(debug),rank_budget=method.dual,
             **{k:mean(r[k] for r in debug.values()) for k in (
                 "calls","unique_per_slot","unique_target","valid_per_slot","joint_per_slot","eform_per_slot",
                 "gap_per_slot","geometry","p0","wall","total_service","policy_s","physical_count")},
             audit_compute_s=perf_counter()-started))
        print("Development",method.name,"targets",len(debug),"budget outputs",
              [capacity[method.name,cap] for cap in CAPS],flush=True)
    reference_policy=Policy("C0_D01_full","R0","fixed")
    reference_budget={}
    for cap in CAPS:
        sums,target,events=fixed_budget(reference,reference_policy,"D01",{},db,cap)
        timeline.append(sums)
        reference_budget[cap]=sums["reasonable_unique"]
        save(R/(reference_policy.name+"_cap"+str(int(cap))+".json"),events)
    results=[]
    gates_by={}
    all_effects=[]
    baseline=FIXED[0].name
    for row in rows_by_arm:
        name=row["policy"]
        effect=compare_fixed(maps[name],maps[baseline],paired,name,baseline)
        all_effects.extend(effect)
        cap_effect={}
        for cap in CAPS:
            e=paired.compare(budgets[name,cap],budgets[baseline,cap],"unique","relative")
            e.update(policy=name,comparison=baseline,budget_s=cap,metric="budget_unique_relative")
            all_effects.append(e)
            absolute=paired.compare(budgets[name,cap],budgets[baseline,cap],"unique")
            absolute.update(policy=name,comparison=baseline,budget_s=cap,metric="budget_unique_per_target")
            all_effects.append(absolute)
            cap_effect[cap]=e
        gate=gates(effect,cap_effect[152.])
        v={r["metric"]:r for r in effect}
        row.update(**gate)
        row.update({f"{m}_{q}":v[m][q] for m in ("total_service","unique_per_slot","joint_per_slot","geometry_relative")
                    for q in ("effect","lo","hi")})
        row.update(n_final_76=capacity[name,76.],n_final_114=capacity[name,114.],n_final_152=capacity[name,152.],
                   n_final_152_reference=reference_budget[152.],
                   budget_relative_152=cap_effect[152.]["effect"],budget_relative_152_lo=cap_effect[152.]["lo"])
        gates_by[name]=row
        results.append(row)
    def simple(name):
        return name in SIMPLE_NAMES or name.startswith(("R2_","R3_")) or name in ("R3_D01_E3",)
    def merit(row):
        return (row["n_final_152"],row["total_service_effect"],-row["policy_s"],row["policy"])
    qualified=[r for r in results if r["admitted"] and simple(r["policy"])]
    strongest_simple=max(qualified,key=merit) if qualified else max(
        (r for r in results if simple(r["policy"]) and r["policy"]!=baseline),
        key=lambda r:(sum(r[x] for x in ("unique_pass","joint_pass","diversity_pass")),r["geometry_relative_lo"],*merit(r)))
    candidates=[r for r in results if r["admitted"] and not simple(r["policy"])]
    winners=[]
    if qualified:
        winners.append(strongest_simple["policy"])
    if candidates:
        champion=max(candidates,key=merit)["policy"]
        winners.append(champion)
    simple_name=strongest_simple["policy"]
    for name in (r["policy"] for r in results if r["policy"]!=simple_name):
        all_effects.extend(compare_fixed(maps[name],maps[simple_name],paired,name,simple_name))
        for cap in CAPS:
            eff=paired.compare(budgets[name,cap],budgets[simple_name,cap],"unique","relative")
            all_effects.append(dict(policy=name,comparison=simple_name,budget_s=cap,**(eff|{"metric":"budget_unique_relative"})))
    config=dict(admitted=bool(winners),selected=winners,strongest_simple=simple_name,
                simple_admitted=bool(qualified),complex_admitted=bool(candidates),parameters=[asdict(x) for x in policies if
                    x.name in set(winners)|{simple_name,baseline,"A4_E1","R3_E3"}],
                common_caps=list(CAPS),guard=FLOORS,source="P410 formal development, grouped OOF for fitted strategies",
                predictor_sha256=sha(M/"predictor_coefficients.json") if predictions else None,diversity_quantiles=quant)
    save(DIR[414]/"P414_Frozen_Algorithm_Config.json",config)
    resolution={name:summary for name,summary in gates_by.items()}
    table(DIR[413]/"P413_Ranking_Strong_Baselines.csv",results+[dict(policy="R4_E3",order="R4",
                    status="NOT_RUN",reason="No full-panel confidence; first-batch trace coverage is audited separately")])
    table(DIR[413]/"P413_Algorithm_Ablation.csv",[r for r in results if r["order"] in ("R0","R3","R3_D01","R9","R9_D01")])
    table(DIR[413]/"P413_Quality_Runtime_Pareto.csv",results)
    table(DIR[412]/"P412_Fixed_Count_Baselines.csv",[r for r in results if r["stop"]=="fixed"])
    table(DIR[412]/"P412_Quality_Aware_Stopping.csv",[r for r in results if r["stop"] in ("E1","E2")])
    table(DIR[412]/"P412_Diversity_Aware_Stopping.csv",[r for r in results if r["order"]=="R0" and r["stop"] in ("E3","E4")])
    table(DIR[412]/"P412_Runtime_Quality_Tradeoff.csv",results)
    table(DIR[412]/"P412_Early_Stop_Regret.csv",regrets)
    table(DIR[412]/"P412_Paired_Effects.csv",all_effects)
    table(DIR[413]/"P413_Development_Budget_Replay.csv",timeline)
    table(DIR[413]/"P413_Development_Gated_Effects.csv",all_effects)
    save(R/"development_trajectories.json",traces)
    save(R/"dev_target_stats.json",maps)
    save(M/"development_result.json",dict(config=config,analysis_s=perf_counter()-start,policies=len(results),results=results,
                                         C0_reference=reference_budget))
    md(DIR[412],"P412_GO_STOP_Decision.md",f"# 开发阶段\n\n%s。简单基线为 %s。"%(
        "存在放行策略" if qualified else "简单策略未过开发护栏",simple_name))
    md(DIR[413],"P413_GO_STOP_Decision.md",f"# {'GO 策略确认' if winners else 'STOP 扩大'}\n\n放行列表 {winners}。逐项护栏与胜出候选使用封存开发门。")
    print("Locked development decision",config,flush=True)

if __name__=="__main__":
    dev()
