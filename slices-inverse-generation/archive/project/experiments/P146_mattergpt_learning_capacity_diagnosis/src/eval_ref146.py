"""Evaluate frozen reference-label calibrations and same-endpoint evaluator disagreements."""
from collections import defaultdict
from itertools import combinations
import json
import warnings

import numpy as np
from scipy.stats import pearsonr, spearmanr
from p146 import *

def pm(a,b):
    return (float(pearsonr(a,b).statistic),float(spearmanr(a,b).statistic)) if len(a)>2 and np.ptp(a)>0 and np.ptp(b)>0 else (None,None)

def summarize(name,attr,x,y,g):
    x=np.array(x);y=np.asarray(y)
    residual=x-y
    gg=defaultdict(list)
    for i,k in enumerate(g):gg[k].append(i)
    exact=[]; error_pairs=[]; diffpred=[]; diffy=[]
    for v in gg.values():
        for i,j in combinations(v,2):
            if abs(y[i]-y[j])<=1e-6:continue
            exact.append(float(np.sign(x[i]-x[j])==np.sign(y[i]-y[j])))
            diffpred.append(x[i]-x[j]);diffy.append(y[i]-y[j])
            error_pairs.extend([(residual[i],residual[j]),(residual[j],residual[i])])
    pr,sr=pm(x,y)
    ep=pm(np.array(error_pairs)[:,0],np.array(error_pairs)[:,1])[0] if error_pairs else None
    return dict(cohort=name,attribute=attr,n=len(y),compositions=len(gg),mae=float(abs(residual).mean()),
                rmse=float(np.sqrt(np.mean(residual**2))),bias=float(residual.mean()),error_p90=float(np.quantile(abs(residual),.9)),
                pearson=pr,spearman=sr,same_comp_pairs=len(exact),same_comp_order=np.mean(exact) if exact else None,
                within_comp_pair_error_corr=ep,pair_diff_MAE=np.abs(np.array(diffpred)-diffy).mean() if diffy else None)

def main():
    from p141core import composition
    ref=next(ROOT.parent.glob("P76R_*")); a=next(ROOT.parent.glob("P76_*"))
    labels={x["material"]:x for x in csv_rows(ref/"manifests/P76R_formation_energy_labels.csv") if x["recomputed_eform_eV_atom"]}
    models={}
    for k in ("ALIGNN","P0"):
        models[k]={x["material"]:x for x in map(json.loads,(ref/"evaluators"/f"D1D3_{k}.jsonl").open())}
    out=[]; detail=[]
    for c in sorted({x["cohort"] for x in labels.values()}):
        ms=[j for j,x in labels.items() if x["cohort"]==c and all(models[k].get(j,{}).get("prediction_eV_per_atom") is not None and
            models[k][j]["structure_sha"]==x["final_structure_sha256"] for k in models)]
        if not ms:continue
        y=[float(labels[j]["recomputed_eform_eV_atom"]) for j in ms]
        g=[composition(labels[j]["formula"]) for j in ms]
        for k,h in models.items():
            v=[h[j]["prediction_eV_per_atom"] for j in ms]
            out.append(summarize(c,"eform_"+k,v,y,g))
        detail.extend(dict(cohort=c,material=j,composition=gg,reference=yy,ALIGNN=models["ALIGNN"][j]["prediction_eV_per_atom"],P0=models["P0"][j]["prediction_eV_per_atom"]) for j,gg,yy in zip(ms,g,y))
    calibrate=list(map(json.loads,(a/"evaluators/alignn_rows.jsonl").open()))
    for panel in sorted({r["panel"] for r in calibrate}):
        for subset in ("all","unseen_ID"):
            for k,rk in (("gap","gap_target"),("eform","target")):
                rows=[r for r in calibrate if r["panel"]==panel and r.get("ALIGNN_"+k) is not None and r.get(rk) is not None and
                      (subset=="all" or r.get("ALIGNN_"+k+"_exposure")=="absent_exact_id")]
                if rows:
                    out.append(summarize(panel+" "+subset,k+"_ALIGNN",[r["ALIGNN_"+k] for r in rows],[float(r[rk]) for r in rows],[composition(r["formula"]) for r in rows]))
    sec=SEC["G"]
    if not (sec/"P146G_Reference_Label_Calibration.csv").exists():table(sec/"P146G_Reference_Label_Calibration.csv",out)
    if not (sec/"reference_item_energy.csv").exists():table(sec/"reference_item_energy.csv",detail)
    props=[r for r in csv_rows(HIST_DATA/"gpu_discovery/per_request_property.csv") if r["valid"]=="True" and r["energy"] and r["P0"]]
    targets={r["target_id"]:r for r in read(HIST_MAN/"discovery_targets.json")[:12]}
    same=[]
    for stage,qq in [("all",props)]+[(v,[r for r in props if r["arm"]==v]) for v in set(r["arm"] for r in props)]:
        u=[float(r["energy"]) for r in qq];v=[float(r["P0"]) for r in qq];d=np.asarray(u)-v
        t=[targets[r["target"]]["target"] for r in qq]
        ah=abs(np.asarray(u)-t)<=.35;ph=abs(np.asarray(v)-t)<=.35
        cor,sr=pm(u,v)
        block=defaultdict(list)
        for j,r in enumerate(qq):block[r["target"]].append(j)
        pair=[(i,j) for ix in block.values() for i,j in combinations(ix,2) if qq[i]["cif_sha"]!=qq[j]["cif_sha"]]
        if pair:
            u0=np.asarray(u);v0=np.asarray(v)
            aa,bb=map(np.asarray,zip(*pair))
            ud=u0[aa]-u0[bb];vd=v0[aa]-v0[bb]
            nz=(abs(ud)>1e-6)&(abs(vd)>1e-6)
            score=float((np.sign(ud[nz])==np.sign(vd[nz])).mean())
        else:score=None
        same.append(dict(panel="P145 existing same endpoint",model=stage,n=len(qq),distinct_cf=len({r["cif_sha"] for r in qq}),
            MAE=float(abs(d).mean()),bias=float(d.mean()),pearson=cor,spearman=sr,hit_agreement=float((ah==ph).mean()),
            ALIGNN_hit=float(ah.mean()),P0_hit=float(ph.mean()),same_comp_rank_agreement=score))
    if not (sec/"P146G_Independent_Evaluator_Comparison.csv").exists():table(sec/"P146G_Independent_Evaluator_Comparison.csv",same)
    save(sec/"reference_input_hashes.json",{str(f):sha(f) for f in [ref/"manifests/P76R_formation_energy_labels.csv",ref/"evaluators/D1D3_ALIGNN.jsonl",
      ref/"evaluators/D1D3_P0.jsonl",a/"evaluators/alignn_rows.jsonl",HIST_DATA/"gpu_discovery/per_request_property.csv"]})
    print([(x["cohort"],x["attribute"],x["n"],x["mae"],x["same_comp_order"]) for x in out],flush=True)

if __name__=="__main__":main()
