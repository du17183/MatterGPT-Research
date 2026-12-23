"""Group-level paired inference and offline oracle bounds for fixed endpoint pools."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from itertools import combinations, product

import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss

from core158 import DATA, MAN, P153, SEC, read, save, sha, table, csv_rows
from codecs153 import C2, TOKENS, WINDOW, EOS
from constraints import State
from mask30 import Masks, Prefix
from select111 import take

BOOT=15820261202
QUAL=("valid","eform_hit","gap_hit","joint","unique_ratio","geometry")


def paired(a,b,key,div=False,tests=6):
    a=np.asarray(a,dtype=float)
    b=np.asarray(b,dtype=float)
    assert len(a)==len(b) and len(a)>4 and np.isfinite(a).all() and np.isfinite(b).all()
    ix=np.random.default_rng(BOOT).integers(len(a),size=(20000,len(a)))
    gain=b-a
    if div:
        assert (a[ix].mean(axis=1)>0).all()
        sims=gain[ix].mean(axis=1)/a[ix].mean(axis=1)
    else:
        sims=gain[ix].mean(axis=1)
    q=np.quantile(sims,[.025,.975,.05/(tests*2),1-.05/(tests*2)])
    return dict(metric=key,groups=len(a),base=float(a.mean()),candidate=float(b.mean()),delta=float(gain.mean()/(a.mean() if div else 1.)),
                relative=div,ci95_low=float(q[0]),ci95_high=float(q[1]),family_ci_low=float(q[2]),family_ci_high=float(q[3]))


def metrics(stage, arms, levels, keys=QUAL):
    root=DATA/stage
    q=list(csv_rows(root/"per_target_metrics.csv"))
    by={(r["arm"],r["selection"],r["target"]):r for r in q}
    ids=sorted({r["target"] for r in q})
    assert len({r["composition"] for r in q})==len(ids)==32
    out=[]
    for a,b in arms:
        for l in levels:
            for k in keys:
                qa=[float(by[a,l,g][k]) for g in ids]
                qb=[float(by[b,l,g][k]) for g in ids]
                row=paired(qa,qb,k,k=="geometry")
                bound=-.05 if k=="geometry" else -.02
                out.append(dict(baseline=a,arm=b,selection=l,threshold=bound,
                                improves=row["family_ci_low"]>0.,guard_pass=row["family_ci_low"]>=bound,**row))
    return out


def audit_c2():
    s=SEC[155]
    masks=Masks(C2)
    count=Counter()
    for source,stage in ((P153,"codec_pilot"),(DATA.parent,"extended_codec")):
        home=source/"data"/stage
        for file in sorted(home.glob("*_outputs.json")):
            if "bpe" not in file.name and "event" not in file.name:
                continue
            for r in read(file):
                ref=State(C2)
                fast=Prefix(C2)
                for k,t in enumerate(r["token_ids"]):
                    allowed=masks.allowed_ids(fast,WINDOW-k)
                    expected={C2.stoi[x] for x in ref.allowed(WINDOW-k,arm=2)}
                    assert set(allowed)==expected and t in allowed,(r["record_id"],k)
                    assert fast.n==ref.n and fast.coverage_bits==sum(1<<i for i in ref.covered)
                    assert (fast.phase,fast.u,fast.v,fast.keys)==(ref.phase,ref.u,ref.v,ref.keys)
                    sym=TOKENS[t]
                    fast.append(sym)
                    ref.append(sym)
                    count[stage+"_positions"]+=1
                count[stage+"_rows"]+=1
    # Alias probe for the historical Python shallow copied State. C2's mask uses coverage_bits,
    # n, phases, header and pending endpoint scalars, never the displayed words or keys set.
    import copy
    st=Prefix(C2)
    clone=copy.copy(st)
    assert (st.keys is clone.keys and st.words is clone.words and st.covered is clone.covered)
    rev={f:sha(f) for f in ()}
    save(s/"C2_State_Equivalence.json",dict(count,mutable_python_shallow_copy_alias=True,
         note="Compared accepted expanded tokens to original State.allowed(..., arm=2) and fresh independently replayed graph state. No masked transitions caused by alias. Historical auxiliary history containers are not transactional."))
    print(dict(count),flush=True)


def codec():
    root=DATA/"extended_codec"
    s=SEC[155]
    pair=[(f"bpe_p{x:02d}",f"event_p{x:02d}") for x in (0,8,16)]
    compare=metrics("extended_codec",pair,("RAW","D4"))
    table(s/"Paired_Generation_Comparisons.csv",compare)
    train=[r for a in ("bpe","event") for r in csv_rows(root/f"{a}_learning.csv")]
    table(s/"Training_Curves.csv",train)
    diag=[]
    for ep in (0,8,16):
        r=list(csv_rows(root/f"field_diagnostics_plus_{ep:02d}.csv"))
        for k,group in (("all",r),("≤6 legal source", [x for x in r if int(x["endpoint_support"])<=6]),
                         (">6 legal source",[x for x in r if int(x["endpoint_support"])>6])):
            d=dict(epoch=ep,stratum=k,periodic_edges=len(group),structure_groups=len({x["comp"] for x in group}))
            flags=("gold_source_top1","gold_second_top1","gold_image_top1","sampled_second_matches",
                   "sampled_image_matches","sampled_gold_second_legal","sampled_gold_image_legal")
            by=defaultdict(list)
            for item in group:by[item["comp"]].append(item)
            for f in flags:
                d[f]=np.mean([x[f]=="True" for x in group]) if group else None
            for k1,k2,k3 in (("gold_second_top1","sampled_second_matches","second_gain"),
                             ("gold_image_top1","sampled_image_matches","image_gain")):
                if len(by)>4:
                    gains=np.array([np.mean([int(x[k1]=="True")-int(x[k2]=="True") for x in z]) for z in by.values()])
                    ii=np.random.default_rng(BOOT).integers(len(gains),size=(20000,len(gains)))
                    d[k3]=gains.mean()
                    d[k3+"_low"],d[k3+"_high"]=np.quantile(gains[ii].mean(axis=1),[.025,.975])
            diag.append(d)
    table(s/"Fields_By_Difficulty.csv",diag)
    costs=[]
    for p in sorted(root.glob("*_timing.csv")):
        rows=list(csv_rows(p))
        totals={k:sum(float(r[k]) for r in rows) for k in ("total_s","main_prefill","main_after_prefill","suffix_units_sum","raw_suffix_tokens","valid_eos")}
        costs.append(dict(arm=p.name.removesuffix("_timing.csv"),groups=len(rows),requests=8*len(rows),**totals))
    table(s/"Generation_Compute.csv",costs)
    print("codec metrics",len(compare),"field rows",len(diag),flush=True)


def stock_slices(r):
    ts=r["token_ids"][:r["logical_tokens"]]
    return " ".join(TOKENS[t] for t in ts if t!=EOS)


def e2_count(rows):
    from graph65 import graph
    from voltage_graph import equivalent
    groups=defaultdict(list)
    unknown=0
    for r in rows:
        if r["terminal"]!="EOS_FINISHED" or r["readout_status"]!="OK":
            continue
        v=graph(stock_slices(r))
        vs=groups[v.bucket]
        for q in vs:
            h=equivalent(q,v)
            if h.verdict=="EQUAL":break
            if h.verdict=="UNKNOWN":unknown+=1
        else:
            vs.append(v)
    return sum(len(z) for z in groups.values()),unknown


def isqual(x):
    return bool(x["valid"] and x["joint"] and x["fingerprint"]) and x["P0_error"] is not None and x["P0_error"]<=.35


def capped_oracle(pool,tokens,starts,cap):
    best=(-1,0,())
    for r in range(4):
        for ii in combinations(range(8),r):
            start_ix={starts[i] for i in ii}
            token_charge=sum(len(tokens[i]["prompt"]) for i in range(8) if i in start_ix)
            token_charge+=sum(tokens[i]["logical_tokens"]-len(tokens[i]["prompt"]) for i in ii)
            if token_charge>cap:continue
            qualify=len({pool["rows"][i]["e3"] for i in ii if isqual(pool["rows"][i])})
            if (qualify,-token_charge)>(best[0],-best[1]):
                best=(qualify,token_charge,ii)
    assert best[0]>=0
    return best


def accuracy_diagnostics():
    predictions=list(csv_rows(P153/"N03_sequential_monte_carlo/prefix_predictions.csv"))
    res=[]
    for cutoff in (24,48,72):
        rows=[r for r in predictions if int(r["cutoff"])==cutoff]
        by=defaultdict(list)
        for r in rows:by[r["comp"]].append(r)
        y=np.asarray([r["truth"]=="True" for r in rows])
        for model in ("base","prefix"):
            p=np.asarray([float(r[model]) for r in rows])
            spreads=[]
            for ar in by.values():
                ys=np.asarray([r["truth"]=="True" for r in ar])
                if len(set(ys))==2:
                    spreads.append(roc_auc_score(ys,np.array([float(r[model]) for r in ar])))
            den=len(p)
            bins=np.digitize(p,np.arange(.1,1,.1))
            ece=sum(abs(y[q].mean()-p[q].mean())*q.sum()/den for k in np.unique(bins) if (q:=bins==k).any())
            res.append(dict(stage=cutoff,model=model,composition_groups=len(by),predictions=den,
                            auc=roc_auc_score(y,p),pr_auc=average_precision_score(y,p),brier=brier_score_loss(y,p),
                            ECE10=ece,within_target_avg_auc=np.mean(spreads),within_target_comparable_groups=len(spreads)))
    table(SEC[157]/"Historical_Value_Calibration.csv",res)


def branch():
    r=SEC[157]
    root=DATA/"late_branch"
    end=read(root/"pools.json")
    raw={x["record_id"]:x for x in read(root/"generated.json")}
    plan=read(MAN/"branch_plan.json")
    records=defaultdict(dict)
    for p in end:records[p["target_id"]][p["policy"]]=p
    outcomes=[]
    oracles=[]
    for t,policies in records.items():
        target_spec=next(x for x in plan["targets"] if x["target_id"]==t)
        tokens={}
        for k,p in policies.items():
            tokens[k]=[raw[x["id"]] for x in p["rows"]]
        branch_stats=[]
        for z in range(2):
            p=policies["S2"]
            ix=range(z*4,(z+1)*4)
            ep=[p["rows"][j] for j in ix]
            paths=[tokens["S2"][j] for j in ix]
            cls={a["e3"] for a in ep if a["valid"]}
            e2,unknown=e2_count(paths)
            val={a["e3"] for a in ep if isqual(a)}
            kval=[a["eform_error"] for a in ep if a["eform_error"] is not None]
            gval=[a["gap_error"] for a in ep if a["gap_error"] is not None]
            prefix=target_spec["prefixes"][z]
            outcomes.append(dict(target=t,branch=z,prefix_sha=prefix["prefix_sha256"],n_prefix=prefix["n"],
                prefix_nodes=prefix["nodes"],prefix_missing=prefix["missing"],prefix_edge_count=prefix["edge_count"],
                prefix_legal_nonEOS=prefix["alternatives"],prefix_eos_allowed=prefix["eos_allowed"],valid=sum(a["valid"] for a in ep),
                e2_classes_upper=e2,e2_unresolved_test=unknown,e3_classes=len(cls),quality_classes=len(val),quality_count=sum(isqual(a) for a in ep),
                mixed_quality=0<sum(isqual(a) for a in ep)<4,expression_suffix_mean=np.mean([a["logical_tokens"]-len(a["prompt"]) for a in paths]),
                eform_mae_range=max(kval)-min(kval) if kval else None,bandgap_mae_range=max(gval)-min(gval) if gval else None))
        costs={k:sum(x["logical_tokens"]-len(x["prompt"]) for x in v)+sum(len(v[j]["prompt"]) for j in (set(j//4*4 for j in range(8)) if k=="S2" else range(8))) for k,v in tokens.items()}
        cap=min(costs.values())
        for k in ("S0","S2"):
            p=policies[k]
            q,steps=take(p["rows"],p["distance"],"D4",3,p["seed"],t)
            d4_quality=len({p["rows"][j]["e3"] for j in q if isqual(p["rows"][j])})
            starts=[i//4*4 for i in range(8)] if k=="S2" else list(range(8))
            no_cap=len({a["e3"] for a in p["rows"] if isqual(a)})
            best=capped_oracle(p,tokens[k],starts,cap)
            # Full exploration (eight attempts, all costs including failures) is charged separately.
            # Oracle only shows the theoretical *chosen* path bound and cannot retrospectively issue those subsets.
            oracles.append(dict(target=t,arm=k,evaluated_attempts=8,prefill_plus_generated_rows=costs[k],d4_qualified_unique=d4_quality,
                oracle_evaluation_budget=min(3,no_cap),oracle_same_row_cap=best[0],oracle_chosen_rows=best[1],
                oracle_chosen_i=" ".join(map(str,best[2])),matched_cap=cap,full_pool_fits=(costs[k]<=cap),
                evaluated_geometry=sum(x["valid"] for x in p["rows"])))
    table(r/"Prefix_Intervention_Rows.csv",outcomes)
    table(r/"Budget_Oracle_By_Target.csv",oracles)
    compare=metrics("late_branch",[("S0","S2")],("RAW","D4"))
    a={z["target"]:z for z in oracles if z["arm"]=="S0"}
    b={z["target"]:z for z in oracles if z["arm"]=="S2"}
    extra=[]
    for m in ("d4_qualified_unique","oracle_evaluation_budget","oracle_same_row_cap"):
        va=[a[k][m] for k in sorted(a)]
        vb=[b[k][m] for k in sorted(b)]
        extra.append(paired(va,vb,m,True,tests=3))
    table(r/"Paired_Generation_Comparisons.csv",compare)
    table(r/"Budget_Oracle_Comparison.csv",extra)
    save(r/"intervention_summary.json",dict(prefixes=len(outcomes),
        mixed_quality=sum(x["mixed_quality"] for x in outcomes),no_e3=sum(x["e3_classes"]==0 for x in outcomes),
        multiple_e3=sum(x["e3_classes"]>=2 for x in outcomes),multiple_e2_upper=sum(x["e2_classes_upper"]>=2 for x in outcomes),
        e2_unknown=sum(x["e2_unresolved_test"] for x in outcomes),
        average_e3=float(np.mean([x["e3_classes"] for x in outcomes])),gate_evaluation_10pct=extra[1]["delta"]>=.1,
        gate_same_approx_tokens_10pct=extra[2]["delta"]>=.1))
    print("branch",extra,flush=True)


if __name__=="__main__":
    globals()[sys.argv[1]]()
