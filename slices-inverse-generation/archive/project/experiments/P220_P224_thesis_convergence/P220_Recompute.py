"""Read-only evidence checks and recomputations; outputs live beside this script."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean
from collections import Counter

R = Path(__file__).resolve().parent
E = R.parent
DXL = R.parents[2]
MG = DXL / "mattergen_v1"
MF = DXL / "mattergen_v1_thesis_final"
REL = MF / "thesis_release"
I1, I2 = REL/"innovation1", REL/"innovation2"
RC = DXL/"mattergen_v1_matersim_guidance"/"experiments"
SOURCE = {}


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def verify(path, expected=None):
    p = Path(path)
    actual = SOURCE.setdefault(str(p), sha(p))
    if expected is not None and actual != expected:
        raise ValueError(f"SHA mismatch in {p}")
    return actual


def rows(path):
    verify(path)
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def read(path):
    verify(path)
    return json.loads(path.read_text())


def near(a,b,atol=1e-10):
    if abs(a-b) > atol:
        raise ValueError(f"Value mismatch: {a}, {b}")


def mean_col(rr, field):
    return mean(float(q[field]) for q in rr)


def put(name, obj):
    (R/name).write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n')


def csv_out(name, values):
    with (R/name).open("w", newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(values[0]))
        w.writeheader()
        w.writerows(values)


def pair(rr, left, right):
    d = [float(q[left])-float(q[right]) for q in rr]
    if len(rr) != len({q["seed"] for q in rr}):
        raise ValueError("Duplicated paired seed")
    return dict(n=len(rr), base=mean_col(rr,left), method=mean_col(rr,right), difference=mean(d),
                relative=mean(d)/mean_col(rr,left), wtl=[sum(x>0 for x in d),sum(x==0 for x in d),sum(x<0 for x in d)])


def run():
    release_hashes=read(REL/"release_checksums.json")["files"]
    identity=read(I1/"configs/frozen_method_manifest.json")["source_integrity"]
    weight=MG/"checkpoints/official/hf_mattergen/checkpoints/dft_mag_density/checkpoints/last.ckpt"
    main_sha=verify(weight,identity["mattergen_checkpoint_sha256"])
    f=pair(rows(I1/"results/c1_paired_results.csv"),"C0","Fixed_K2")
    fc=read(I1/"results/fixed_vs_c0_bootstrap_20k.json")
    near(fc["mean"],f["difference"])
    f.update(archive_ci95=[fc["ci95_low"],fc["ci95_high"]])
    f["metrics"]=rows(I1/"results/c1_metrics.csv")
    f["deployment"]=rows(I1/"results/c1_compute_accounting.csv")
    cross=MG/"research/alignn_stage2b_retry_20261116"
    ar=rows(cross/"paired_differences_384.csv")
    f["second_proxy"]={name:pair([r for r in ar if r["comparison"]==name],"reference_error","K2_error")
                       for name in ("P1","P2","P3")}
    f["second_proxy_decision_file"]=str(cross/"comparison_results.json")
    read(cross/"comparison_results.json")
    re=rows(MG/"research/fixed_k2_vs_reroll_20261111/paired_CI_all_metrics.csv")
    f["independent_reroll_chgnet"]=next(r for r in re if (r["left"],r["right"],r["metric"])==
         ("Fixed_K2","Independent_Best_of_2","property_absolute_error"))
    pr=I2/"results/mattersim_late_force_guidance_formal256"
    prr=rows(pr/"paired_results.csv")
    metric_fields={"MaxF":"maxF_ev_per_a","Mean Force":"atomic_force_mean_ev_per_a",
                   "RMSD":"rmsd_a","Property MAE":"mag_absolute_error_a3"}
    force={k:pair(prr,"C0_"+field,"F0_"+field) for k,field in metric_fields.items()}
    for row in rows(I2/"tables/formal256_main_results.csv"):
        k=row["Metric"]
        if k in force:
            near(force[k]["difference"],float(row["Absolute improvement"]))
            force[k]["archive_relative_ci95"]=[float(row[f"CI {side}"]) for side in ("low","high")]
    q=read(pr/"decision_summary.json")
    force["MaxF"]["archive_absolute_ci95"]=q["primary"]["absolute_ci95"]
    dual=rows(I2/"results/chgnet_formal256/independent_per_structure.csv")
    evals={k:{x["seed"]:x for x in dual if x["method"]==k} for k in ("C0","F0")}
    assert evals["C0"].keys()==evals["F0"].keys() and len(dual)==512
    cpairs=[dict(seed=k,C0=v["maxF_ev_a"],F0=evals["F0"][k]["maxF_ev_a"]) for k,v in evals["C0"].items()]
    force["CHGNet MaxF"]=pair(cpairs,"C0","F0")
    stable=Counter(tuple(x[k] for k in ("C0_stable","F0_stable","C0_valid","F0_valid")) for x in prr)
    force["guardrail_pairs"]={"|".join(k):v for k,v in stable.items()}
    force["interpretable_cost"]=dict(base_score=sorted({int(x["C0_mattergen_score_calls"]) for x in prr}),
        F0_score=sorted({int(x["F0_mattergen_score_calls"]) for x in prr}),
        F0_force=sorted({int(x["F0_actual_mattersim_calls"]) for x in prr}),
        end_to_end_generation_seconds=[mean_col(prr,k+"_end_to_end_generation_seconds") for k in ("C0","F0")])
    timing_path=RC/"rcnfgd_timing_ablation_20260929/timing_formal32/per_structure_metrics.csv"
    tim=rows(timing_path)
    force["timing_aux"]={arm:dict(n=len(v),maxf=mean_col(v,"maxF_ev_per_a"),wall_s=mean_col(v,"end_to_end_generation_seconds"))
             for arm in sorted({x["method"] for x in tim}) for v in [[x for x in tim if x["method"]==arm]]}

    c2={}
    k2_ids=set()
    for phase,npool in ((115,104),(116,128)):
        p=next(E.glob(f"P{phase}_*"))
        model=read(p/"manifests/experiment_lock.json")
        hashes=[verify(x["path"],x["sha256"]) for x in model["models"]]
        k2_ids.update(hashes)
        rr=rows(p/"data/test/pools_by_target_seed.csv")
        result={}
        for arm in ("C0","C2"):
            selected=[q for q in rr if q["decode"]==arm]
            assert len(selected)==npool*3 and len({q["target"] for q in selected})==npool
            n=sum(int(q["K"]) for q in selected)
            result[arm]=dict(n=n,valid=sum(round(float(q["valid"])*int(q["K"])) for q in selected))
        r=next(x for x in rows(p/"data/test/effects.csv") if x["metric"]=="valid" and
               x["contrast"]=="C2−C0" and x["layer"]=="pool" and x.get("stratum","all")=="all")
        near(float(r["delta"]),result["C2"]["valid"]/result["C2"]["n"]-result["C0"]["valid"]/result["C0"]["n"])
        selected=rows(p/"data/test/selected_by_target_seed.csv")
        result["D4_same_pool"]={}
        for cell in ("C","D"):
            v=[x for x in selected if x["cell"]==cell]
            assert len(v)==npool*3
            result["D4_same_pool"][cell]=dict(slots=sum(int(q["R"]) for q in v),fingerprint=mean_col(v,"geometry"),
                                                valid=mean_col(v,"valid"),unique=mean_col(v,"unique_ratio"))
        result.update(archived_ci95=json.loads(r["ci95"]), training_seeds=[x["training_seed"] for x in model["models"]], hashes=hashes)
        c2[str(phase)]=result
    assert len(k2_ids)==3

    q=next(E.glob("P195_*"))
    checkpoints=q/"data/training"
    ar_sha=verify(checkpoints/"AR/step3000.pt","11b05527f4438ef111a6754b725e60a7fab49f664ee66de55364b838281aab2f")
    d3_shas=[verify(checkpoints/name) for name in ("composition/step6000.pt","D1/step12000.pt")]
    a=rows(q/"reports/P197_MatterGPT_Fair_Comparison.csv")
    d3={f"{r['task']}/{r['arm']}":float(r["qualified_unique"]) for r in a
        if r["selection"]=="RAW" and (r["task"],r["arm"]) in
        {("A","AR_C2"),("A","D1"),("B","AR_C2"),("B","D3")}}
    assert len(d3)==4
    pp=next(E.glob("P200_*"))/"P200_composition_topology_factorial"
    ff=rows(pp/"P200_Factorial_Experiment.csv")
    d3["P200"]={arm:mean_col([r for r in ff if r["arm"]==arm and r["mode"]=="RAW"],"q_rate") for arm in ("N0","N1")}

    pilot=next(E.glob("P216_P220_*"))/"P218_pilot_generation"
    outcomes=rows(pilot/"P218_Per_Target.csv")
    pilot_counts={}
    for arm in ("M0","M2","M5","E2E_replay"):
        records=[r for r in outcomes if r["arm"]==arm]
        assert len(records)==32 and len({r["target"] for r in records})==32
        pilot_counts[arm]=dict(n=len(records),qualified=sum(r["qualified_unique"]=="True" for r in records),
                              valid=sum(r["valid"]=="True" for r in records),
                              fallback=sum(r["C0_fallback"]=="True" for r in records))
    eff=next(x for x in rows(pilot/"P218_Equal_Budget_Results.csv") if x["reference"]=="M2")
    near(100*(pilot_counts["M5"]["qualified"]-pilot_counts["M2"]["qualified"])/32,float(eff["mean_difference_pp"]))

    for p in (I1/"results/c1_metrics.csv", I1/"method/confirmatory_sampler.py",
              I2/"method/late_force_sampler.py", I2/"tables/formal256_main_results.csv",
              I2/"tables/chgnet_validation.csv"):
        if str(p.relative_to(MF)) in release_hashes:
            verify(p,release_hashes[str(p.relative_to(MF))])
    pdf=MF/"thesis/latex/ustb_2026_polished_preview/ustb_mattergen_polished.pdf"
    verify(pdf)
    put("P220_Recomputed_Evidence.json",dict(fixed_k2=f,rc_nfgd=force,mattergpt=c2,d3=d3,p218=pilot_counts,
        identity=dict(mattergen=main_sha,mattergpt=sorted(k2_ids),p195_ar=ar_sha,p195_d3=d3_shas),
        intervals="Original signed interval values cross-linked. Means, differences, counts and denominators independently recomputed from saved rows. No re-evaluation or GPU."))
    return SOURCE

if __name__=="__main__":
    source=run()
    put("P220_Numeric_Source_SHA256.json",source)
    print(len(source),"frozen inputs checked")
