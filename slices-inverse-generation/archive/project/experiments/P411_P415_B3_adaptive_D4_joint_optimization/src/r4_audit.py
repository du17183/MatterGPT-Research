"""Evaluate stored first-batch logit confidence only where all pool rows are covered."""
from collections import defaultdict
from math import isfinite
from statistics import mean
from pathlib import Path
import numpy as np
from scipy.special import logsumexp

from common import ARCHIVE, DIR, M, R, P116, hashes, read, rows, save, table, verify
from analysis import TargetStats, for_target, compare_fixed
from P412_Early_Stopping_Algorithms import Policy
from selector import HistoricalEvaluator
from replay import fixed_request, read_for_prediction

def main():
    available={}
    coverage=[]
    pools=read(R/"development_pools.json")
    dev={p["target"] for p in pools}
    generated={(r["policy"],r["request_id"]):r for r in read(ARCHIVE/"generated.json") if r["target_id"] in dev}
    seal=hashes(P116/"SHA256SUMS")
    for f in sorted(ARCHIVE.glob("930?_C?_0000.npz")):
        h=verify(f,seal[str(f.relative_to(P116))])
        dec=f.stem.split("_")[1]
        by=defaultdict(list)
        with np.load(f,allow_pickle=False) as arr:
            req=arr["request"]
            logits=arr["logits"].astype(np.float64)
            pick=arr["chosen"]
            confidence=logits[np.arange(len(req)),pick]-logsumexp(logits,axis=1)
            for i,q in enumerate(req.tolist()):
                if (dec,q) not in generated:continue
                pos=int(arr["position"][i])
                g=generated[dec,q]
                assert int(g["token_ids"][pos])==int(pick[i]),(q,pos,g["token_ids"][pos],pick[i])
                by[q].append((pos,float(confidence[i])))
        for q,arr in by.items():
            g=generated[dec,q]
            p=sorted(pos for pos,_ in arr)
            expected=set(range(len(g["prompt"]),g["logical_tokens"]))
            assert set(p)==expected and len(p)==len(expected),(q,len(p),len(expected))
            score=mean(c for _,c in arr)
            assert isfinite(score)
            available[g["record_id"]]=score
        coverage.append(dict(source=f.name,sha256=h,decoder=dec,development_requests=len(by),
                             recorded_requests=208,total_requests_per_decoder_checkpoint=1024,
                             mean_raw_chosen_log_probability="per request where all positions verified"))
    table(M/"R4_source_coverage.csv",coverage)
    data=rows(DIR[411]/"P411_Candidate_Pool_Manifest.csv")
    sources={c["id"]:c for p in pools for c in p["candidates"]}
    for row in data:
        rid=row["record_id"]
        row["model_log_probability"]=available.get(rid)
        row["confidence_kind"]="mean raw chosen-token log probability" if rid in available else "missing"
        row["encoded_edges_total"]=sources[rid]["features"][1]
        row["nonzero_translation_edges"]=sources[rid]["features"][8]
    table(DIR[411]/"P411_Candidate_Pool_Manifest.csv",data)
    used=defaultdict(list)
    for p in pools:
        if p["decode"]=="C2" and all(c["id"] in available for c in p["candidates"]):
            for c in p["candidates"]:
                c["confidence"]=available[c["id"]]
            used[p["target"]].append(p)
    cohort=[p for _,group in sorted(used.items()) if len(group)==3 for p in group]
    assert len(cohort)==30
    lock=read(DIR[414]/"P414_Frozen_Algorithm_Config.json")
    threshold=lock["diversity_quantiles"]["50"]
    all_pred={(r["target"],r["seed"]):(r["predictions"],r["calibration"],r["cost_s"]) for r in read(R/"oof_predictions.json")}
    matching=read(R/"development_matches.json")["pairs"]
    stats=TargetStats({p["target"]:p["category"] for p in cohort})
    variants={}
    saved=[]
    for order in ("R0","R3","R4"):
        policy=Policy(order+"_partial",order,"E3",threshold=threshold)
        out=[fixed_request(p,policy,"B3",read_for_prediction(p,all_pred),HistoricalEvaluator(p)) for p in cohort]
        variants[policy.name]=for_target(out,matching)
        saved.extend(out)
    effects=[]
    for ref in ("R0_partial","R3_partial"):
        effects.extend(compare_fixed(variants["R4_partial"],variants[ref],stats,"R4_partial",ref))
    agg=[dict(policy=a,scope="first-batch only, exploratory",targets=len(body),pools=30,
              **{k:mean(y[k] for y in body.values()) for k in ("unique_per_slot","joint_per_slot","geometry","wall","calls")})
         for a,body in variants.items()]
    table(DIR[413]/"P413_R4_Archived_Confidence_Audit.csv",agg)
    table(DIR[413]/"P413_R4_Archived_Confidence_Effects.csv",effects)
    save(R/"R4_partial_policy_trajectories.json",saved)
    ranking=rows(DIR[413]/"P413_Ranking_Strong_Baselines.csv")
    for r in ranking:
        if r["policy"]=="R4_E3":
            r["reason"]="Full panel unavailable; first-batch subset checked in P413_R4_Archived_Confidence_Audit.csv"
    table(DIR[413]/"P413_Ranking_Strong_Baselines.csv",ranking)
    registry=rows(DIR[413]/"P413_PreReconstruction_Feature_Registry.csv")
    for r in registry:
        if r["feature"]=="likelihood":
            r["observed_when"]="partial first generation batch only; absent on full panel"
            r["source"]="P116 parity NPZ, raw mean log softmax at chosen tokens, position/ID verified"
    table(DIR[413]/"P413_PreReconstruction_Feature_Registry.csv",registry)
    print("R4 archived raw logit audit",len(available),"requests",len(cohort),"C2 pools",flush=True)

if __name__=="__main__":
    main()
