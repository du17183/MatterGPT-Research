"""P411 exact subset replay and impossible-pool accounting."""
from collections import Counter, defaultdict
from statistics import mean,median
from itertools import combinations
from time import perf_counter

import numpy as np

from common import DIR, M, R, md, read, save, table
from selector import HistoricalEvaluator, d4_ref

def state_metrics(ev, indices, *, verify_ref=False):
    state=ev.state_for(indices)
    y=state.metrics()
    if verify_ref:
        assert tuple(y["selected"])==d4_ref(state.rows,state.distance), (indices,y)
    return state,y

def passes(what,y,ref):
    if y["unique"]<3:
        return False
    if what in ("Quality","Cost"):
        if any(y[name]<ref[name] for name in ("joint","eform","gap")) or y["p0"]+.02<ref["p0"]:
            return False
    if what in ("Diversity","Cost"):
        margin=.95 if what=="Cost" else 1.
        if y["geom"]+1e-12<margin*ref["geom"]:
            return False
    return True

def analyse():
    started=perf_counter()
    pools=read(R/"development_pools.json")
    redundancy=[]
    oracles=[]
    marginal=[]
    agreements=[]
    feasible=[]
    aggregate=defaultdict(list)
    for pool in pools:
        key=dict(target=pool["target"],seed=pool["checkpoint"],decoder=pool["decode"],category=pool["category"])
        ev=HistoricalEvaluator(pool)
        backend="B3" if pool["decode"]=="C2" else "D01"
        costs=[r["cost"][backend]["wall"] for r in pool["outcomes"]]
        full=list(range(8))
        ref_state,ref=state_metrics(ev,full,verify_ref=True)
        choices=[pool["candidates"][i]["id"] for i in ref["selected"]]
        assert choices==pool["archived_selected"],(key,choices,pool["archived_selected"])
        assert abs(ref["geom"]-pool["archived_geometry"])<1e-13
        assert ref["unique"]==pool["archived_unique"],(key,ref,pool["archived_unique"])
        old=None
        first={name:None for name in ("valid","three_unique","quality","diversity")}
        prefix_scores={}
        for k in range(1,9):
            state,y=state_metrics(ev,range(k),verify_ref=True)
            first_quality=y["unique"]==3 and y["joint"]==3 and all(
                state.rows[i]["P0_error"] is not None and state.rows[i]["P0_error"]<=.35 for i in y["selected"])
            diversity_ok=y["unique"]==3 and y["geom"]+1e-12>=.95*ref["geom"]
            for name,flag in (("valid",y["valid"]>0),("three_unique",len(set(state.classes().values()))>=3),
                              ("quality",first_quality),("diversity",diversity_ok)):
                if first[name] is None and flag:first[name]=k
            raw=dict(**key,k=k,cost_s=sum(costs[:k]),calls=sum(pool["candidates"][i]["eligible"] for i in range(k)),
                     **y,unique_vs_full=y["unique"]-ref["unique"],
                     joint_vs_full=y["joint"]-ref["joint"],geometry_vs_full=y["geom"]-ref["geom"],
                     changed_selection=bool(old and y["selected"]!=old["selected"]),
                     changed_anchor=bool(old and y["selected"][0]!=old["selected"][0]),
                     decreased_geometry=bool(old and y["geom"]<old["geom"]-1e-12))
            marginal.append(raw)
            prefix_scores[k]=y
            old=y
            agreements.append(dict(**key,k=k,match=True))
        duplicate=[i for i,c in ref_state.classes().items() if c in [ref_state.classes()[j] for j in ref_state.classes() if j<i]]
        costs_nonselected=sum(costs[i] for i in full if i not in ref["selected"])
        record=dict(**key,paid_calls=sum(r["cost"][backend]["called"] for r in pool["outcomes"]),full_cost_s=sum(costs),
                    full_valid=ref["valid"],full_unique=ref["unique"],selected_draws=[i+1 for i in ref["selected"]],
                    unselected_cost_s=costs_nonselected,duplicate_cost_s=sum(costs[i] for i in duplicate),
                    duplicate_count=len(duplicate), original_cost_p50_s=median(costs),
                    original_cost_p95_s=float(np.quantile(costs,.95)),
                    **{f"first_{name}_draw":value for name,value in first.items()})
        redundancy.append(record)
        for k in range(4,9):
            record[f"delta_draw_{k}_unique"]=prefix_scores[k]["unique"]-prefix_scores[k-1]["unique"]
            record[f"delta_draw_{k}_joint"]=prefix_scores[k]["joint"]-prefix_scores[k-1]["joint"]
            record[f"delta_draw_{k}_geometry"]=prefix_scores[k]["geom"]-prefix_scores[k-1]["geom"]
        possibilities=defaultdict(list)
        for k in range(3,9):
            for ids in combinations(full,k):
                _, y=state_metrics(ev,ids)
                for what in ("Count","Quality","Diversity","Cost"):
                    if passes(what,y,ref):
                        possibilities[what].append((k,sum(costs[i] for i in ids),ids,y))
        for what in ("Count","Quality","Diversity","Cost"):
            points=possibilities[what]
            pick=min(points,key=lambda x:(x[1],x[0],x[2]) if what=="Cost" else (x[0],x[1],x[2])) if points else None
            k,cs,ids,stats=pick if pick else (None,None,(),{})
            row=dict(**key,oracle=what,feasible=bool(points),min_requested=k,
                     min_p96_calls=sum(pool["candidates"][i]["eligible"] for i in ids) if pick else None,
                     cost_s=cs,full_cost_s=sum(costs),fallback_cost_s=cs if pick else sum(costs),
                     subset=ids,valid=stats.get("valid"),unique=stats.get("unique"),joint=stats.get("joint"),geom=stats.get("geom"),
                     feasible_subsets=len(points))
            oracles.append(row)
            aggregate[pool["decode"],what].append(row)
    for (dec,what),rs in aggregate.items():
        available=[r for r in rs if r["feasible"]]
        base=sum(r["full_cost_s"] for r in rs)
        feasible.append(dict(decoder=dec,oracle=what,pools=len(rs),feasible=len(available),
                             median_min_requests=median(r["min_requested"] for r in available) if available else None,
                             saving_full_fallback=1-sum(r["fallback_cost_s"] for r in rs)/base,
                             full_service_s=base,oracle_service_with_fallback_s=sum(r["fallback_cost_s"] for r in rs)))
    table(DIR[411]/"P411_Reconstruction_Redundancy.csv",redundancy)
    table(DIR[411]/"P411_D4_Marginal_Utility.csv",marginal)
    table(DIR[411]/"P411_Oracle_Upper_Bound.csv",oracles)
    table(DIR[411]/"P411_Oracle_Aggregate.csv",feasible)
    table(DIR[412]/"P412_Incremental_Consistency.csv",agreements)
    val=next(r for r in feasible if r["decoder"]=="C2" and r["oracle"]=="Cost")
    gate=val["saving_full_fallback"]>=.10
    bundle=dict(gate=gate,cost_feasible=val["feasible"],cost_pools=val["pools"],cost_upper=val["saving_full_fallback"],
                strict_ref_matches=len(agreements),analysis_s=perf_counter()-started)
    save(M/"oracle_gate.json",bundle)
    dr=[r for r in redundancy if r["decoder"]=="C2"]
    uns=sum(r["unselected_cost_s"] for r in dr)/sum(r["full_cost_s"] for r in dr)
    dup=sum(r["duplicate_cost_s"] for r in dr)/sum(r["full_cost_s"] for r in dr)
    gap=1-52.9209811492468/70.4992154845914
    md(DIR[411],"P411_Throughput_Gap_Analysis.md",f"""
# 8→3 重建冗余
C2 的 96 个池中，未进入最终 D4 槽的候选占完整 P96 成本 **{uns:.2%}**，同池重复占 **{dup:.2%}**。这些候选可能影响锚点和 MaxMin。边际表重新执行每个前缀的冻结 D4。从首次合格、池内出现三个 E3 类、代理与距离护栏分开记录。

严格 Cost Oracle 可行 {val['feasible']}/{val['pools']}，不可行池回退全重建时，配对实测服务成本最多节省 **{val['saving_full_fallback']:.2%}**。Oracle 护栏使用未来端点，只用于机会估计。P410 在总产出保持不变的假设下约需缩短 {gap:.2%} 的重放墙钟。服务时间上界与墙钟增长不等价。

每个非空子集均有定义。1–2 个候选必然无法达到三唯一，省略这些不可行枚举。跨阶段样本均使用 P410 正式 32 目标作为开发；P116 其他目标只按标识冻结分配。
""")
    md(DIR[411],"P411_GO_STOP_Decision.md",f"# {'GO' if gate else 'STOP_COMPLEX'}\n\nOracle-Cost 实测服务节约上界 {val['saving_full_fallback']:.2%}。")
    print("Oracle",bundle,flush=True)

if __name__=="__main__":
    analyse()
