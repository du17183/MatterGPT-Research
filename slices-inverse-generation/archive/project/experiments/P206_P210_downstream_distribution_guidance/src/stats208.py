"""Score paired discovery outputs with all failures and same-work replay."""
import json
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from data189 import dump,write_csv,sha
from paths206 import D,REPORT
import stats200 as p200
from stats200 import stats, sign_flip, holm, lines

TAG="p208_guidance"
p200.D=D
root=D/TAG
groups,chosen,allocated=p200.collect(TAG)
assert len(groups)==16*8*3
write_csv(REPORT/"P210_Guided_Generation_Results.csv",groups)
write_csv(REPORT/"P208_Guided_Generation_Results.csv",p200.summarize(groups))
write_csv(REPORT/"P210_Composition_Diversity.csv",[r for r in groups if r["mode"]=="RAW"])
write_csv(REPORT/"P208_Composition_Diversity.csv",[r for r in groups if r["mode"]=="RAW"])
write_csv(REPORT/"P208_Actual_Aggregate_Costs.csv",allocated)
for z in groups:
    assert z["input"]==8 and z["output"]==(8 if z["mode"]=="RAW" else 3)
raw={r["row_id"]:r for r in json.loads((root/"evaluation/work/endpoint_records.json").read_text())}
cost={}
for n in ("p0","alignn"):
    cost[n]={r["structure_sha256"]:r["eval_wall_s"] for r in lines(root/f"evaluation/work/{n}/predictions.jsonl")}
per_req_dedup=json.loads((root/"metric_receipt.json").read_text())["seconds"]/len(raw)
cases=defaultdict(list)
for z in chosen:
    if z["mode"]!="RAW":continue
    r=raw[z["row_id"]]
    geo=r["geometry"]
    key=(z["target"],z["arm"])
    evaluate=sum(t.get(geo["structure_sha256"],0) for t in cost.values())
    spent=r["generation_share_s"]+geo["wall_s"]+evaluate+per_req_dedup
    cases[key].append(dict(z,work_s=spent,setup_share_s=r["composition_share_s"]+r["value_choice_s"]))
assert len(cases)==128 and all(len(g)==8 for g in cases.values())
S={k:sum(q["work_s"]+q["setup_share_s"] for q in v) for k,v in cases.items()}
min_b={t:min(v for (u,g),v in S.items() if u==t) for t in {t for t,_ in S}}
replay=[]
for (t,arm),v in sorted(cases.items()):
    budget=min_b[t]
    done=[]
    spent=sum(q["setup_share_s"] for q in v)
    for q in sorted(v,key=lambda x:x["draw"]):
        left=budget-spent-q["work_s"]
        if left< -1e-10:break
        spent+=q["work_s"]
        done.append(q)
    nn=len({q["e3"] for q in done if q["joint"] and q["valid"]})
    replay.append(dict(target=t,arm=arm,common_budget_work_s=budget,spent_work_s=spent,
      complete_full_arm_work_s=S[t,arm],number_slots_completed=len(done),fixed_divisor=8,qualified_unique=nn,
      q_rate=nn/8,status="MEASURED_COMPONENT_COST_REPLAY"))
write_csv(REPORT/"P208_Equal_Budget_Comparison.csv",replay)
diag=[]
Q={ (r["target"],r["arm"],r["mode"]):r for r in groups}
for scope,table in (("RAW",[r for r in groups if r["mode"]=="RAW"]),("D2",[r for r in groups if r["mode"]=="D2"]),
                    ("D4",[r for r in groups if r["mode"]=="D4"]),("same_work_replay",replay)):
    G={ (r["target"],r["arm"]):r for r in table}
    targets=sorted({r["target"] for r in table})
    metrics=("q_rate",) if scope=="same_work_replay" else p200.FEATURES
    for arm in ("G0","G1","G2","G3","G4","G6","G7"):
        for name in metrics:
            v=[G[t,"G5"][name]-G[t,arm][name] for t in targets if G[t,"G5"][name] is not None and G[t,arm][name] is not None]
            r=dict(scope=scope,test="G5",control=arm,metric=name,**stats(v),p=sign_flip(v),
                win=sum(x>1e-9 for x in v),tie=sum(abs(x)<=1e-9 for x in v),loss=sum(x< -1e-9 for x in v))
            diag.append(r)
main={r["control"]:r for r in diag if r["scope"]=="RAW" and r["metric"]=="q_rate"}
corr=holm({k:main[k]["p"] for k in ("G0","G2","G3","G4","G6")})
for k,v in corr.items():main[k]["Holm_p"]=v
write_csv(REPORT/"P208_Paired_Effects.csv",diag)
beta=json.loads((D/"p208_beta_lock.json").read_text())
strong=beta["strong_alternative"]
ref=[r for r in groups if r["arm"]==strong and r["mode"]=="RAW"]
guard={r["metric"]:r for r in diag if r["scope"]=="RAW" and r["control"]==strong}
def allowed(k,loss):
    return guard[k]["mean"] is not None and guard[k]["mean"]>=-loss
practical=(allowed("valid",.02) and allowed("unique_ratio",.02) and allowed("joint",.02) and allowed("unique_reduced",.05)
       and allowed("composition_entropy",.10*np.mean([r["composition_entropy"] for r in ref])))
vb=[r["within_composition_distance"] for r in ref if r["within_composition_distance"] is not None]
structure_guard=bool(vb and guard["within_composition_distance"]["n"]>=4 and
         allowed("within_composition_distance",.05*np.mean(vb)))
efficacy=all(main[x]["lo"]>0 and main[x]["mean"]>=.03 and corr[x]<=.05 for x in ("G0",strong))
out=dict(released=bool(efficacy and practical and structure_guard),strongest=strong,primary=main,gates=dict(
        efficacy=bool(efficacy),quality=bool(practical),paired_within_composition_guard=structure_guard),
         group_replay_sha=sha(REPORT/"P208_Equal_Budget_Comparison.csv"))
dump(D/"P208_decision.json",out)
print("P208 DECISION",out,flush=True)
