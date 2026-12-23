"""Structured probability, archival calibration and a fixed-work paired EOS control."""
from collections import Counter, defaultdict
from itertools import combinations
from hashlib import sha256
from time import perf_counter
import math
import csv
import numpy as np
from core173 import *

EOS=39

def soft(logits,active,temp):
    p=np.zeros(len(logits),dtype=np.float64)
    if not any(active):
        return p
    x=logits[active].astype(np.float64)/temp
    x-=x.max()
    y=np.exp(x)
    p[active]=y/y.sum()
    if not np.isclose(p.sum(),1.):
        raise ValueError("invalid probability")
    return p

def interval(p):
    left=float(p[:EOS].sum())
    return left,left+float(p[EOS])

def joint(a,b):
    left,right=interval(a),interval(b)
    return max(0.,min(left[1],right[1])-max(left[0],right[0]))

def log_score(y,p):
    q=np.clip(p,1e-12,1-1e-12)
    return -np.mean(y*np.log(q)+(1-y)*np.log(1-q))

def score(y,p):
    y,p=np.array(y,dtype=float),np.array(p,dtype=float)
    bins=np.minimum((p*10).astype(int),9)
    ece=0.
    for b in range(10):
        ix=bins==b
        if ix.any():
            ece+=abs(p[ix].mean()-y[ix].mean())*ix.mean()
    return dict(n=len(y),event_rate=float(y.mean()),mean_probability=float(p.mean()),
                nll=float(log_score(y,p)),brier=float(np.mean((p-y)**2)),ece=float(ece))


def toy():
    # Fixed one-site graph, self-image labels are explicit periodic vectors.
    # Distinct path histories have different probabilities and same edge-set pushforward.
    x,y,z=(1,0,0),(0,1,0),(0,0,1)
    actions=(x,y,z,"EOS","BAD")
    rr=np.random.default_rng(17301)
    rows=[]
    for case in range(48):
        probs={}
        def prob(prefix):
            if prefix not in probs:
                probs[prefix]=rr.dirichlet([1,1,1,.9,2])
            return probs[prefix]
        good=defaultdict(list)
        def explore(prefix,raw,c2):
            p=prob(prefix)
            # At least one declared edge, at most three events; BAD is out of language.
            allowed=([3] if len(prefix)==3 else [0,1,2]+([3] if prefix else []))
            zsum=sum(p[j] for j in allowed)
            for i in allowed:
                if i==3:
                    good[tuple(sorted(set(prefix)))].append((raw*p[i],c2*p[i]/zsum))
                else:
                    explore(prefix+(actions[i],),raw*p[i],c2*p[i]/zsum)
        explore((),1.,1.)
        assert len(good)==7 and sum(len(k) for k in good.values())==39
        Z=sum(q for v in good.values() for q,_ in v)
        reduced=[]
        for graph,mass in sorted(good.items()):
            a,b=map(np.array,zip(*mass))
            exact=a.sum()/Z
            masked=b.sum()
            reduction=masked-b.max()
            q=np.ones(len(b))/len(b)
            relvar=np.sum(b*b/q)/masked**2-1
            draws=rr.integers(len(b),size=(500,4))
            mc=b[draws].mean(axis=1)*len(b)
            reduced.append(masked)
            rows.append(dict(case=case,graph=repr(graph),paths=len(b),
                raw_legal_mass=a.sum(),global_conditional_mass=exact,local_mask_graph_mass=masked,
                best_view_probability=b.max(),missed_by_best=reduction,uniform_IS_relvar=relvar,
                mean_abs_4draw_relative_mc_error=np.mean(abs(mc/masked-1))))
        assert np.isclose(sum(reduced),1.)
    table(S/"P170_Exact_Marginalization_Results.csv",rows)
    cases=defaultdict(float)
    for r in rows:
        cases[r["case"]]+=abs(r["global_conditional_mass"]-r["local_mask_graph_mass"])*.5
    return dict(cases=48,paths_per_case=39,classes_per_case=7,compared_rows=len(rows),
        mean_tv=float(np.mean(list(cases.values()))),max_tv=max(cases.values()),
        median_uniform_IS_relative_error=float(np.median([r["mean_abs_4draw_relative_mc_error"] for r in rows])),
        max_uniform_IS_relative_error=max(r["mean_abs_4draw_relative_mc_error"] for r in rows))

def historical():
    p=phase(105)
    z=csv_rows(pinned(p,"reports/P105_finite_mass_results.csv"))
    latest=[]
    for pair in ("1","2"):
        for key,arm in sorted({(r["seed"],r["arm"]) for r in z}):
            a=[r for r in z if (r["seed"],r["arm"],r["K"])==(key,arm,pair)]
            if a:
                latest.append(dict(seed=key,arm=arm,views=int(pair),structures=len(a),
                    median_log_mass=float(np.median([float(r["log_Z"]) for r in a])),
                    mean_dominant_mass=float(np.mean([float(r["r_max"]) for r in a])),
                    mean_effective_views=float(np.mean([float(r["gradient_effective_views"]) for r in a]))))
    table(S/"P170_Historical_Finite_View_Mass.csv",latest)
    return latest

def parts(scope):
    p=phase(110)
    r=read(pinned(p,f"data/{scope}/generation_receipt.json"))
    q=phase(109)
    anchors=read(pinned(q,f"manifests/{scope}_pairs.json"))
    fixed={v["group_id"]:v for v in anchors}
    checkpoint={v["checkpoint_sha256"] for v in anchors}
    assert checkpoint=={r["checkpoint_sha256"]}
    all=[]
    for h in r["resources"]:
        # frozen sampling traces only; choose the actual sampling arm, not greedy.
        if not Path(h["path"]).name.startswith("C2_") or "_g_" in h["path"]:
            continue
        src=pinned(p,h["path"])
        record=pinned(p,h["records"])
        assert sha(src)==h["sha256"] and sha(record)==h["records_sha256"]
        rr=read(record)
        with np.load(src,allow_pickle=False) as d:
            first=np.unique(d["batch_index"],return_index=True)[1]
            assert len(first)==len(rr)
            for j,(i,row) in enumerate(zip(first,rr,strict=True)):
                assert d["row_id"][j]==row["row_id"] and int(d["batch_index"][i])==j
                idx=fixed[row["group_id"]]
                assert (row["structure_id"],row["prefix_sha256"],row["position"])==(idx["structure_id"],idx[row["view"]+"_prefix_sha256"],idx["position"])
                assert int(d["position"][i])==row["position"]
                cut=np.unpackbits(d["filter"][i])[:183].astype(bool)
                legal=np.unpackbits(d["legal"][i])[:183].astype(bool)
                prob=d["logits"][i].astype(float)
                assert np.all(np.isfinite(prob)) and np.flatnonzero(legal).tolist()==idx["legal"] and np.all(~cut|legal)
                k=int(d["chosen_index"][i])
                assert k==(row["suffix"][0] if row["suffix"] else -1)
                a=soft(prob,cut,.9)
                u=int(sha256(f"P110|{row['structure_id']}|{row['sampling_seed']}".encode()).hexdigest()[:32],16)
                draw=np.random.Generator(np.random.PCG64DXSM(u)).random()
                left,right=interval(a)
                implied=left<=draw<right
                assert implied==(k==EOS) or min(abs(draw-left),abs(draw-right))<1e-7
                all.append(dict(group=row["group_id"],view=row["view"],seed=row["sampling_seed"],eos=k==EOS,
                                log=prob,legal=legal,cut=cut,policy_prob=a,position=row["position"],draw=draw))
    return all

def pairings(rows):
    result=defaultdict(dict)
    for r in rows:
        result[r["group"],r["seed"]][r["view"]]=r
    assert all(set(v)=={"A","B"} and v["A"]["draw"]==v["B"]["draw"] for v in result.values())
    return result

def bootstrap(data):
    rng=np.random.default_rng(1732026)
    a=np.asarray(data)
    ix=rng.integers(len(a),size=(20000,len(a)))
    return list(np.quantile(a[ix].mean(1),[.025,.975]))

def calibration():
    pilot,test=map(parts,("pilot","test"))
    assert not ({r["group"] for r in pilot}&{r["group"] for r in test})
    grid=np.geomspace(.35,2.5,49)
    labels=lambda rows:np.array([r["eos"] for r in rows])
    y=labels(pilot)
    tuned={}
    for field in ("legal","cut"):
        pre=[]
        for temp in grid:
            p=[soft(r["log"],r[field],temp)[EOS] for r in pilot]
            pre.append(log_score(y,np.array(p)))
        tuned[field]=float(grid[int(np.argmin(pre))])
    report=[]
    ptrain=pairings(pilot)
    ptest=pairings(test)
    pred_binary={
      "unmasked_.9":lambda r:soft(r["log"],np.ones(183,dtype=bool),.9)[EOS],
      "mask_only_.9":lambda r:soft(r["log"],r["legal"],.9)[EOS],
      "mask_temperature_pilot":lambda r:soft(r["log"],r["legal"],tuned["legal"])[EOS],
      "actual_policy_logit_.9":lambda r:r["policy_prob"][EOS],
      "fixed_support_temperature_pilot":lambda r:soft(r["log"],r["cut"],tuned["cut"])[EOS],
      "pilot_frequency":lambda r:y.mean(),
    }
    phy=labels(test)
    for method,pred in pred_binary.items():
        report.append(dict(method=method,level="individual_first_EOS",**score(phy,[pred(r) for r in test])))
    pairs=[]
    for (key,seed),ab in ptest.items():
        a,b=ab["A"],ab["B"]
        pa,pb=float(a["policy_prob"][EOS]),float(b["policy_prob"][EOS])
        intersection=joint(a["policy_prob"],b["policy_prob"])
        shared=pb-intersection
        indep=pb*(1-pa)
        label=b["eos"] and not a["eos"]
        assert -.00000001<=shared<=pb+1e-9
        pairs.append(dict(crystal=key,seed=seed,actual_A_EOS=a["eos"],actual_B_EOS=b["eos"],new_on_B=label,
            prob_A=pa,prob_B=pb,prob_shared=max(0.,shared),prob_independent=indep,intersection=intersection))
    base=np.mean([x["B"]["eos"] and not x["A"]["eos"] for x in ptrain.values()])
    for name in ("prob_B","prob_shared","prob_independent","pilot_frequency"):
        report.append(dict(method=name,level="A_misses_and_B_closes_first_EOS",**score([x["new_on_B"] for x in pairs],
                           [x[name] if name!="pilot_frequency" else base for x in pairs])))
    table(S/"P170_Probability_Calibration_Results.csv",report)
    table(S/"P170_First_EOS_Paired_Events.csv",pairs)
    mask_rules=("prob_shared","prob_independent","prob_B","hash")
    totals=Counter()
    per=[]
    for sample in sorted({x["seed"] for x in pairs}):
        r=[q.copy() for q in pairs if q["seed"]==sample]
        cap=len(r)//4
        for i in r:
            i["hash"]=sha256(f"{i['crystal']}|{sample}|17306".encode()).hexdigest()
        picks={m:{q["crystal"] for q in sorted(r,key=lambda q:(q[m],q["crystal"]),reverse=True)[:cap]} for m in mask_rules}
        for method,ids in picks.items():
            hit=sum(q["new_on_B"] and q["crystal"] in ids for q in r)
            totals[method]+=hit
            per.append(dict(seed=sample,n=len(r),B_budget=cap,method=method,paired_closures=hit))
        for q in r:
            q["delta"]=(int(q["crystal"] in picks["prob_shared"])-int(q["crystal"] in picks["prob_B"]))*int(q["new_on_B"])
        for q in r:
            totals["population"]+=1
            totals["fixed_B_budget"]+=q["crystal"] in picks["prob_shared"]
        per.append(dict(seed=sample,n=len(r),B_budget=cap,method="paired_minus_marginal",paired_closures=sum(q["delta"] for q in r)))
        for q in r:
            next(z for z in pairs if z["crystal"]==q["crystal"] and z["seed"]==q["seed"])["delta"]=q["delta"]
    gr=defaultdict(list)
    for r in pairs:
        gr[r["crystal"]].append(r["delta"])
    table(S/"P170_Fixed_Work_First_EOS_Choices.csv",per)
    return dict(pilot_rows=len(pilot),test_rows=len(test),test_crystals=len(gr),test_pair_rows=len(pairs),
        pilot_temps=tuned,scoring=report,top_budget=totals,
        paired_vs_marginal_mean_delta_by_crystal=float(np.mean([np.mean(v) for v in gr.values()])),
        paired_vs_marginal_crystal_ci=bootstrap([np.mean(v) for v in gr.values()]))

if __name__=="__main__":
    assert_cpu()
    mode=sys.argv[1]
    out={"toy":toy,"historical":historical,"calibration":calibration}[mode]()
    gt("probability_"+mode,out)
    print(out,flush=True)
