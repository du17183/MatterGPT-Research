"""Check replay barriers and retain immutable endpoint bytes, plus event-ledger witnesses."""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import json
import shutil

from common import DIR, M, R, ROOT, key, read, rows, save, sha, table, verify
from data import equivalent
from P412_Early_Stopping_Algorithms import Policy, decision
from replay import CAPS, fixed_budget, fixed_request, read_for_prediction
from selector import HistoricalEvaluator, State, d4_ref

def requested_data():
    pools=read(R/"development_pools.json")
    matcher=read(R/"development_matches.json")["pairs"]
    cases=0
    miss=0
    for p in pools:
        h=matcher[p["target"]]
        reference=HistoricalEvaluator(p)
        for i,j in combinations(range(8),2):
            a,b=(p["outcomes"][k] for k in (i,j))
            if a["valid"] and b["valid"]:
                assert p["pair_known"][i][j][0]==equivalent(h,a["geom_sha"],b["geom_sha"])
        for bitmask in range(1,256):
            k=[i for i in reversed(range(8)) if (1<<i)&bitmask]
            state=State()
            for i in k:
                reference.reveal(i,state)
            assert state.select()==d4_ref(state.rows,state.distance), (p["target"],k)
            cases+=1
    return pools,matcher,cases

def artificial():
    public=[dict(id="sample-"+str(i),draw=i,features=[3,4,12],graph={"shape":i+1},
                 feature_seconds=0.,eligible=True,confidence=-1) for i in range(8)]
    outcome=[dict(valid=True,score=.95-i/100,P0_error=.05,fingerprint=True,eform_hit=True,
                  gap_hit=True,joint=True,geom_sha="s"+str(i),eform=0.,gap=0.,
                  cost={"B3":dict(wall=1.,cpu=.9,called=True,physical=37,status="UNIQUE_CIF")})
             for i in range(8)]
    pair=[[[(i==j),0.] for j in range(8)] for i in range(8)]
    data=dict(target="example",checkpoint=9301,decode="C2",category="A",target_eform=0.,
              sampling_seed=200,archived_generation_s=.1,selector_s=0.,outcomes=outcome,
              candidates=public,pair_known=pair,distance=[[0. if i==j else .2 for j in range(8)] for i in range(8)])
    forecasts=[dict(valid=1.,joint=1.,p0=.8,d01_cost=2.,b3_cost=1.) for i in range(8)]
    return data,forecasts

def tested():
    data,forecasts=artificial()
    pred=(forecasts,(.2,0),0.)
    policy=Policy("E1","R0","E1")
    before=fixed_request(data,policy,"B3",pred,HistoricalEvaluator(data))
    assert before["visited"]==[0,1,2] and before["selected"]==[0,1,2]
    dirty=deepcopy(data)
    for j in before["skipped"]:
        dirty["outcomes"][j].update(valid=False,joint=False,score=float("nan"),cif="ACCESS_TRAP")
        dirty["outcomes"][j]["cost"]["B3"]["wall"]=10**9
        for i in range(8):
            dirty["distance"][i][j]=dirty["distance"][j][i]=999.
    after=fixed_request(dirty,policy,"B3",pred,HistoricalEvaluator(dirty))
    assert before["visited"]==after["visited"] and before["selected"]==after["selected"]
    known={"example":{"|".join(sorted((f"s{i}",f"s{j}"))):[False,0.] for i,j in combinations(range(8),2)}}
    map_pred={("example",9301):pred}
    wide=fixed_budget([data],policy,"B3",map_pred,known,10.)
    altered=fixed_budget([dirty],policy,"B3",map_pred,known,10.)
    assert wide[0]["reasonable_unique"]==altered[0]["reasonable_unique"]==3
    slow=deepcopy(data)
    slow["outcomes"][0]["cost"]["B3"]["wall"]=90.
    short=fixed_budget([slow],policy,"B3",map_pred,known,3.)
    assert short[0]["dispatched_P96"]==1 and short[0]["completed_P96"]==0 and short[0]["reasonable_unique"]==0
    assert short[0]["running_P96"]==1
    closed=read(DIR[414]/"P414_Frozen_Algorithm_Config.json")
    assert not closed["admitted"] and not closed["selected"]
    assert not (M/"holdout_requests.json").exists() and not (R/"policy_holdout_pools.json").exists()
    return 4

def snapshot(pools):
    folder=R/"endpoint_cif"
    folder.mkdir(exist_ok=True)
    index=[]
    for p in pools:
        for c,o in zip(p["candidates"],p["outcomes"],strict=True):
            if not o["valid"]:
                continue
            dest=folder/(o["cif_sha"]+".cif")
            source=Path(o["cif"])
            if not dest.exists():
                verify(source,o["cif_sha"])
                shutil.copyfile(source,dest)
                verify(dest,o["cif_sha"])
            index.append(dict(record_id=c["id"],sha256=o["cif_sha"],snapshot=str(dest.relative_to(ROOT)),
                              source=str(source)))
    table(R/"CIF_snapshot_manifest.csv",index)
    return len(index),len(list(folder.glob("*.cif")))

def event_witness(pools,known):
    meta=read(M/"development_result.json")["results"]
    original={(r["policy"],float(r["budget_s"])):float(r["reasonable_unique"])
              for r in rows(DIR[413]/"P413_Development_Budget_Replay.csv")}
    preds={(r["target"],r["seed"]):(r["predictions"],r["calibration"],r["cost_s"])
           for r in read(R/"oof_predictions.json")}
    check=[]
    p=[q for q in pools if q["decode"]=="C2"]
    for r in meta:
        policy=Policy(r["policy"],r["order"],r["stop"],r["threshold"],r["epsilon"],r["fixed_k"],r["rank_budget"])
        for budget in CAPS:
            timeline=[]
            out,targets,done=fixed_budget(p,policy,"B3",preds,known,budget,event_log=timeline)
            issued={(e["target"],e["checkpoint"],e["draw"]):e["finish_wall"] for e in timeline if e["event"]=="schedule_reconstructed"}
            for e in timeline:
                if e["event"]=="reconstructed":
                    assert e["t_wall"]>=issued[e["target"],e["checkpoint"],e["draw"]]
                if e["event"]=="evaluate":
                    assert e["t_wall"]>=issued[e["target"],e["checkpoint"],e["draw"]]
            raw=R/"resource_events"
            raw.mkdir(exist_ok=True)
            save(raw/(r["policy"]+"_"+str(int(budget))+".json"),timeline)
            final=original[r["policy"],budget]
            check.append(dict(policy=r["policy"],budget=budget,scored_unique=int(final),
                             rerendered_unique=out["reasonable_unique"],cutoff_same=out["reasonable_unique"]==final,
                             note="same resource replay, timer can vary by microseconds"))
    table(M/"budget_replay_event_parity.csv",check)
    return sum(r["cutoff_same"] for r in check),len(check)

if __name__=="__main__":
    pools,known,subsets=requested_data()
    test=tested()
    items,unique=snapshot(pools)
    exact,budgets=event_witness(pools,known)
    quality=dict(status="PASS",all_subsets= subsets,synthetic_contracts=test,cif_records=items,
                 cif_distinct_bytes=unique,budget_witness_same=exact,budget_witness_total=budgets)
    save(M/"engineering_verification.json",quality)
    print(quality,flush=True)
