"""Real historical set-context reversals and exact K=8 marginal credit."""
from collections import Counter,defaultdict
from itertools import combinations
import math
from time import perf_counter

import numpy as np
from scipy.stats import spearmanr

from shared import DATA,ROOT,arm,load_gzip,dump,csv_write
from static import CHOICES


ALL=[tuple(x) for k in range(4) for x in combinations(range(8),k)]
MASK=np.array([sum(1<<i for i in v) for v in ALL])
BAGS=np.arange(256)
OK=(BAGS[:,None]&MASK[None,:])==MASK[None,:]
OTHERS=np.array([[s for s in range(256) if not s&(1<<j)] for j in range(8)])
WEIGHT=np.array([1/(8*math.comb(7,int(s).bit_count())) if s<255 else 0. for s in BAGS])


def AP(scores,truth):
    from sklearn.metrics import average_precision_score
    return float(average_precision_score(truth,scores))


def set_game(p):
    rows=p["rows"]
    d=np.asarray(p["distance"])
    q=np.array([r["score"] if r["score"] is not None and r["valid"] else 0. for r in rows])
    allow=[i for i,r in enumerate(rows) if r["valid"] and r["fingerprint"] and r["score"] is not None and r["P0_error"]<=.35]
    counts=np.zeros(len(ALL));t=np.zeros(len(ALL))
    for k,s in enumerate(ALL):
        if set(s)-set(allow):continue
        h=[rows[i] for i in s]
        dbar=sum(d[i,j] for i,j in combinations(s,2))/3
        counts[k]=sum(q[i] for i in s)/3+.55*dbar+.12*len(s)/3
        ids={r["e3"] for r in h if r["valid"]}
        t[k]=sum(r["joint"] for r in h)/3+.65*len(ids)/3
    a=np.where(OK,counts[None],0).max(1)
    b=np.where(OK,t[None],0).max(1)
    no=np.array([255^(1<<j) for j in range(8)])
    loo=a[-1]-a[no]
    shap=np.array([np.dot(WEIGHT[s],a[s|1<<j]-a[s]) for j,s in enumerate(OTHERS)])
    assert np.min(loo)>=-1e-13 and abs(shap.sum()-a[-1])<1e-9
    decision=b[-1]-b[no]
    return loo,shap,decision,q,float(a[-1])


def preference(p):
    rows=p["rows"]
    valid=[i for i,r in enumerate(rows) if r["valid"] and r["joint"] and r["fingerprint"] and r["e3"] is not None
           and r["P0_error"] is not None and r["P0_error"]<=.35]
    measures=[]
    matched=reversals=0
    for a,b in combinations(valid,2):
        u,v=rows[a],rows[b]
        if abs(u["score"]-v["score"])>.08 or u["e3"]==v["e3"]:continue
        diff=[]
        for c in combinations([i for i in valid if i not in (a,b)],2):
            z={rows[i]["e3"] for i in c}
            ua=int(u["e3"] not in z)
            ub=int(v["e3"] not in z)
            if ua!=ub:
                diff.append((ua-ub,c))
        if diff:
            matched+=1
            rev=bool({k for k,c in diff}=={-1,1})
            reversals+=rev
            for label,c in diff:
                chosen,other=(a,b) if label>0 else (b,a)
                measures.append(dict(pool_id=p["pool_id"],cohort=p["cohort"],fold=p["fold"],target=p["target_id"],
                    group=p["comp_key"],chosen=rows[chosen]["id"],rejected=rows[other]["id"],
                    existing_set=[rows[i]["id"] for i in c],p0_difference=u["score"]-v["score"],
                    e3_marginal_difference=1,context_reversal=rev))
    return matched,reversals,measures


def main():
    start=perf_counter()
    pools=load_gzip(DATA/"authenticated_pools.jsonl.gz")
    selected=[p for p in pools if p["decode"]=="C2" and p["fold"] in ("train","calibration","discovery") and
              ((p["cohort"]=="P116/test") if p["fold"]=="discovery" else True)]
    credit=[]
    prefs=[]
    by=defaultdict(Counter)
    for p in selected:
        w,sh,tr,q,shared=set_game(p)
        outcome=dict(pool_id=p["pool_id"],target=p["target_id"],composition=p["comp_key"],
            seed=p["seed"],cohort=p["cohort"],fold=p["fold"],candidates=8,independent_quality=q.tolist(),
            leave_one_out=w.tolist(),shapley=sh.tolist(),independent_oracle_marginal=tr.tolist(),
            shared_reward=shared,nonzero=int((w>1e-8).sum()),oracle_nonzero=int((tr>1e-8).sum()))
        credit.append(outcome)
        m,r,pairs=preference(p)
        key=p["fold"]
        by[key]["tested_pools"]+=1
        by[key]["pairs_with_context_preference"]+=m
        by[key]["reversed_pairs"]+=r
        prefs.extend(pairs)
    outcomes=[]
    for k, z in by.items():
        sub=[r for r in prefs if r["fold"]==k]
        unique={r["group"] for r in sub}
        out=dict(z,fold=k,n_context_rows=len(sub),groups=len(unique),ratio=z["reversed_pairs"]/max(1,z["pairs_with_context_preference"]))
        outcomes.append(out)
    primary=[r for r in credit if r["fold"]=="discovery"]
    y=np.array([r["independent_oracle_marginal"] for r in primary]).ravel()>1e-8
    indicators={}
    for label in ("independent_quality","leave_one_out","shapley"):
        p=np.array([r[label] for r in primary]).ravel()
        indicators[label]=AP(p,y)
    rho=float(spearmanr(np.array([r["independent_quality"] for r in primary]).ravel(),
                       np.array([r["leave_one_out"] for r in primary]).ravel()).statistic)
    eff=dict(all_slots=len(primary)*8,pools=len(primary),nonzero_fraction=sum(r["nonzero"] for r in primary)/(8*len(primary)),
       pools_with_two_or_more=sum(r["nonzero"]>=2 for r in primary)/len(primary),ap_against_oracle=indicators,
       marginal_vs_quality_spearman=rho)
    fit=next(z for z in outcomes if z["fold"]=="train")
    pass_pref=fit["groups"]>=30 and fit["ratio"]>=.05
    pass_rl=eff["nonzero_fraction"]>=.20 and eff["pools_with_two_or_more"]>=.50 and \
        indicators["leave_one_out"]-indicators["independent_quality"]>=.03
    csv_write(arm(410)/"pool_counterfactual_credits.csv",credit)
    if prefs:csv_write(arm(409)/"candidate_context_preferences.csv",prefs)
    csv_write(arm(409)/"preference_support.csv",outcomes)
    why_pref=("反转与可信上下文通过前置门；正式 DPO 仍需同支持集的样本后训练及等预算生成复验"
           if pass_pref else "同候选对的可信上下文翻转未达预注册 5% 或有效训练组不足")
    why_rl=("代理边际有可辨识信号；预注册系统唯一率绝对增量仍需在非饱和独立目标和真实策略采样验证"
           if pass_rl else "LOO 的非零覆盖、组覆盖或独立标签下对简单质量奖励的 AP 增量未同时通过")
    for n,ok,why,res in [(409,pass_pref,why_pref,outcomes),(410,pass_rl,why_rl,eff)]:
        dump(arm(n)/"signal_diagnostic.json",dict(direction=n,passed=bool(ok),observed=res,reason=why))
    print("Preference",outcomes,"signal",pass_pref,"Credit",eff,"signal",pass_rl,"wall",perf_counter()-start,flush=True)


if __name__=="__main__":
    main()
