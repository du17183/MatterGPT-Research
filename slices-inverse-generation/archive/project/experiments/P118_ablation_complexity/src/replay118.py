"""Paired frozen-resource selector component replay, no model calls."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from time import perf_counter
import numpy as np

from io111 import emit,read,save,sha
from select111 import measure,take

H=Path(__file__).resolve().parents[1]
E=H.parent
SUMMARY=("valid","unique_ratio","geometry","median_pairwise","nearest","joint","eform_hit","gap_hit","cluster_coverage",
         "used_fraction","fallback_rate","selector_microsecond")
MODES=("D2","FilterRandom","AnchoredRandom","FilterMaxMinNoFallback","D4","AllRandomDiagnostic")
CNT=16

def keyed(*parts):
    return sha256("|".join(map(str,("P118-selector-replay-v1",*parts))).encode()).hexdigest()

def build_pool(a):
    p=dict(a)
    rows=p["rows"]
    null=rows[0]|{k:False for k in ("valid","parsed","native","eform_hit","gap_hit","joint","relax","fingerprint")}
    p["rows"]=rows+[null|{"id":f"UNFILLED_{j}","eform_error":None,"gap_error":None} for j in range(4)]
    p["distance"]=[list(v)+[0.]*4 for v in p["distance"]]+[[0.]*12 for _ in range(4)]
    p["angle_distance"]=[list(v)+[-1.]*4 for v in p["angle_distance"]]+[[-1.]*12 for _ in range(4)]
    return p

def order(rows):
    return sorted(range(len(rows)),key=lambda j:(not rows[j]["valid"],rows[j]["score"] is None,-(rows[j]["score"] or 0),j))

def take_ablated(rows,d,method,R,permutation):
    if method=="AllRandomDiagnostic":
        return permutation[:R]
    eligible=[i for i in order(rows) if rows[i]["valid"] and rows[i]["score"] is not None and
                                 rows[i]["fingerprint"] and rows[i]["P0_error"]<=.35]
    if method=="FilterRandom":
        return [i for i in permutation if i in eligible][:R]
    if not eligible:
        return []
    chosen=[eligible[0]]
    if method=="AnchoredRandom":
        return (chosen+[i for i in permutation if i in eligible and i!=chosen[0]])[:R]
    while len(chosen)<min(R,len(eligible)):
        j=max((i for i in eligible if i not in chosen),key=lambda i:(min(d[i][x] for x in chosen),rows[i]["score"],-i))
        chosen.append(j)
    return chosen

def evaluate(name,decode,p,cnt):
    c=build_pool(p)
    rows=p["rows"]; d=p["distance"]
    assert len(rows)==8
    seed,target=p["seed"],p["target_id"]
    out=[]
    for R in range(1,5):
        orders=[sorted(range(8),key=lambda j:keyed(name,target,seed,i,j)) for i in range(cnt)]
        for m in MODES:
            draws=orders if m in ("FilterRandom","AnchoredRandom","AllRandomDiagnostic") else orders[:1]
            results=[]
            for permutation in draws:
                t0=perf_counter()
                if m in ("D2","D4"):
                    chosen,why=take(rows,d,m,R,seed,target)
                    fallback=sum(x["reason"]=="quality-fallback" for x in why)
                else:
                    chosen=take_ablated(rows,d,m,R,permutation)
                    fallback=0
                ela=(perf_counter()-t0)*1e6
                if m=="FilterMaxMinNoFallback":
                    ref,why0=take(rows,d,"D4",R,seed,target)
                    assert chosen==[i for i,w in zip(ref,why0) if w["reason"]!="quality-fallback"]
                slots=chosen+list(range(8,8+R-len(chosen)))
                result=measure(c,slots,8)
                results.append(result|dict(fallback_rate=fallback/R,used_fraction=len(chosen)/R,selector_microsecond=ela))
            out.append(dict(cohort=name,decode=decode,seed=seed,target=target,R=R,selector=m,random_repeats=len(draws),
                       **{z:avg(p[z] for p in results) for z in SUMMARY}))
    return out

def avg(x):
    a=[n for n in x if n is not None]
    return float(np.mean(a)) if a else None

def describe(x):
    tables=[]
    group=defaultdict(list)
    for r in x:
        group[(r["cohort"],r["decode"],r["R"],r["selector"])].append(r)
    for (c,d,R,s),z in group.items():
        tables.append(dict(cohort=c,decode=d,R=R,selector=s,pools=len(z),
                           **{f:avg(q[f] for q in z) for f in SUMMARY}))
    return tables

def contrasts(x):
    cells=defaultdict(dict)
    for row in x:
        if row["R"]==3:
            cells[row["cohort"],row["decode"],row["selector"]][row["seed"],row["target"]]=row
    comparisons=(("quality-filter width","FilterRandom","AllRandomDiagnostic"),
                 ("quality-anchor","AnchoredRandom","FilterRandom"),
                 ("MaxMin","FilterMaxMinNoFallback","AnchoredRandom"),
                 ("fallback","D4","FilterMaxMinNoFallback"),("overall","D4","D2"))
    result=[]
    cd=sorted({(a,b) for a,b,c in cells})
    for cohort,decode in cd:
        for component,left,right in comparisons:
            a=cells[cohort,decode,left]; b=cells[cohort,decode,right]
            assert a.keys()==b.keys()
            for metric in ("valid","unique_ratio","geometry","joint","used_fraction","fallback_rate"):
                by=defaultdict(list)
                for k in a:
                    by[k[1]].append(a[k][metric]-b[k][metric])
                vals=np.array([np.mean(v) for v in by.values()])
                rng=np.random.default_rng(1182026)
                ci=np.quantile(vals[rng.integers(0,len(vals),size=(20000,len(vals)))].mean(1),[.025,.975]).tolist()
                result.append(dict(cohort=cohort,decode=decode,component=component,pair=f"{left}−{right}",metric=metric,
                                   n_targets=len(vals),n_pools=len(a),delta=float(vals.mean()),ci95=ci))
    return result

def run():
    srcs=[("P115", "C0", E/"P115_c2_d4_integrated_validation/data/test/pools.json","C0"),
          ("P115", "C2", E/"P113_pra_k2_d4_triple_combination/data/test/pools.json","MLE")]
    assert (E/"P117_independent_physical_quality/manifests/decision.json").exists()
    new=E/"P116_independent_target_generalization/data/test/pools.json"
    if new.exists() and (new.parent/"selection_rows.json").exists():
        for d in ("C0","C2"):
            srcs.append(("P116",d,new,d))
    all_rows=[]
    evidence=[]
    begin=perf_counter()
    for source,decoder,path,policy in srcs:
        x=[p for p in read(path) if p["policy"]==policy]
        all_rows.extend(row for p in x for row in evaluate(source,decoder,p,CNT))
        evidence.append(dict(cohort=source,decode=decoder,pools=len(x),path=str(path),sha256=sha(path)))
    emit(H/"data/by_pool.csv",all_rows)
    summary=describe(all_rows)
    effect=contrasts(all_rows)
    emit(H/"data/budget_sensitivity.csv",summary)
    emit(H/"data/ablation_effects.csv",effect)
    save(H/"data/replay_receipt.json",dict(sources=evidence,CPU_s=perf_counter()-begin,gpu_h=0,
        K=8,R=[1,2,3,4],random_permutations=CNT,bootstrap_reps=20000,
        statistic="target blocked paired percentile CI, exploratory"))
    print(len(all_rows),len(summary),len(effect),flush=True)

if __name__=="__main__":
    run()
