"""Independently rederive the point estimates and percentile intervals."""
from collections import defaultdict
import json

import numpy as np
from prepare_evidence import ROOT, read, one, save

EX = ROOT.parent / "experiments"
N = 20000
RESULT = []


def file(prefix, rel):
    return next(EX.glob(prefix + "*")) / rel


def check(metric, n, seed, value, distribution, expected):
    bounds = np.quantile(distribution,[.025,.975])
    diff = np.abs(np.r_[value,bounds]-np.array(expected)).max()
    RESULT.append(dict(estimand=metric,n=n,seed=seed,repeats=N,value=value,lo=bounds[0],hi=bounds[1],
                       expected=expected,max_abs_difference=diff))
    assert diff<=1e-10, RESULT[-1]


def cols(row, keys=("effect","lo","hi")):
    return tuple(float(row[k]) for k in keys)


def external():
    base = file("P116_", "data/test/pools_by_target_seed.csv")
    guide = file("P116_", "manifests/test_targets.json")
    effects = read(base.with_name("effects.csv"))
    targets = {r["target_id"]:r["category"] for r in json.loads(guide.read_text())}
    y = {(r["target"],r["seed"],r["decode"]):float(r["valid"]) for r in read(base)}
    seeds=sorted({s for _,s,_ in y})
    for scope in ("all","A","B"):
        names=sorted(t for t,c in targets.items() if scope=="all" or c==scope)
        d=np.array([[y[t,k,"C2"]-y[t,k,"C0"] for k in seeds] for t in names]).mean(axis=1)
        n=len(d)
        w=np.random.default_rng(1152026).multinomial(n,[1/n]*n,size=N)
        r=one(effects,stratum=scope,layer="pool",metric="valid",contrast="C2−C0")
        check("P116 yields "+scope,n,1152026,d.mean(),w@d/n,(float(r["delta"]),*json.loads(r["ci95"])))


def heldout():
    home = file("P401_P406_","P406_final_algorithm_and_thesis")
    data = read(home/"P406_Strong_Baseline_Results.csv")
    effects=read(home/"P406_Paired_Effects.csv")
    for mode in ("native","hard"):
        ref,arm=mode+"_serial",mode+"_original"
        pairs=defaultdict(dict)
        for r in data:
            if r["arm"] in (ref,arm):
                pairs[r["case"]][r["arm"]]=float(r["end_s"])
        a,b=np.array([(r[ref],r[arm]) for r in pairs.values()]).T
        idx=np.random.default_rng(401406).integers(len(a),size=(N,len(a)))
        r=one(effects,protocol=mode,reference=ref,candidate=arm,stratum="all",metric="end_s")
        check("P406 total P96 reduction "+mode,len(a),401406,1-b.sum()/a.sum(),
              1-b[idx].sum(axis=1)/a[idx].sum(axis=1),cols(r))


def system():
    parent = file("P407_P410_","P408_C2_B3_system_factorial")
    finals = file("P407_P410_","P410_final_thesis_experiments")
    by_target={(r["target"],r["arm"]):r for r in read(parent/"P408_By_Target.csv") if r["phase"]=="formal"}
    ordered=sorted({(r["category"],r["target"]) for r in by_target.values()})
    n=len(ordered)
    rng=np.random.default_rng(407410)
    sizes=[sum(c==letter for c,_ in ordered) for letter in ("A","B")]
    w=np.column_stack([rng.multinomial(k,[1/k]*k,size=N) for k in sizes])
    effects=read(finals/"P410_Paired_Effects.csv")
    for metric,left,right in (("raw_valid_rate","A0","A1"),("d4_unique_per_slot","A0","A3"),
                              ("replay_unique_per_min","A0","A3")):
        d=np.array([float(by_target[t,right][metric])-float(by_target[t,left][metric]) for _,t in ordered])
        check("P410 "+metric,n,407410,d.mean(),w@d/n,cols(one(effects,metric=metric,contrast=right+"-"+left)))
    candidates=defaultdict(list)
    for r in read(finals/"P410_Numerical_Consistency.csv"):
        if r["phase"]=="formal":
            candidates[r["decode"],r["target"]].append(r)
    for dec,contrast in (("C0","A2-A0"),("C2","A3-A1")):
        a,b=np.array([[sum(float(r[k]) for r in candidates[dec,t]) for k in ("d01_wall_s","b3_wall_s")] for _,t in ordered]).T
        r=one(effects,metric="p96_relative_time_reduction",contrast=contrast)
        check("P410 CPU time "+dec,n,407410,1-b.sum()/a.sum(),1-(w@b)/(w@a),cols(r))
    budget={(r["arm"],r["target"]):int(r["unique"]) for r in read(parent/"P408_Budget_By_Target.csv") if float(r["budget_s"])==152.}
    d=np.array([budget["A3",t]-budget["A0",t] for _,t in ordered])
    r=one(effects,metric="fixed_budget_unique",contrast="A3-A0",budget_s="152.0")
    check("P410 reasonable unique at 152 s",n,407410,d.sum(),w@d,cols(r))


if __name__=="__main__":
    external()
    heldout()
    system()
    save(ROOT/"evidence/Thesis_Independent_Numeric_Recheck.csv",RESULT)
    print("Numerical point estimates and percentile intervals checked:",len(RESULT))
