"""Analyze frozen pilot banks and bind the validation choice before discovery."""
import csv
import sys
from collections import defaultdict
from itertools import combinations
from time import perf_counter
import numpy as np
from pymatgen.core import Structure
from reference65 import matcher, pair
from assets import ROOT, read, write
from branch import BOUNDARIES, sha
from selection import choose, cost, funded_prefix, score

OUT=ROOT/"P218_pilot_generation"
CORE=set(("M0","M1","M2","M3","M4","M5","M7","E2E_replay","M2_unguarded"))


def map_jsonl(path):
    import json
    with path.open() as stream:
        return {r["structure_sha256"]:r for r in map(json.loads,stream)}


def table(path, rows):
    if not rows:
        raise ValueError(f"Explicit NOT_RUN required for {path}")
    with path.open("x",newline="") as stream:
        writer=csv.DictWriter(stream, list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)


def start(scope):
    loc=ROOT/"data"/scope
    work=loc/"evaluation/work"
    endpoints={e["row_id"]:e for e in read(work/"endpoint_records.json")}
    a,b=(map_jsonl(work/p/"predictions.jsonl") for p in ("alignn","p0"))
    grouped={}
    metric=read(loc/"metric_receipt.json")["seconds"]/len(endpoints)
    for block in read(loc/"pools.json"):
        result={}
        pos={}
        for q in block["rows"]:
            e=endpoints[q["id"]]; k=e["geometry"]["structure_sha256"]
            q.update(path_role=e["path_role"],c2_pass=e["c2_pass"],native_pass=e["native_pass"],
                reconstruction_s=e["geometry"]["wall_s"],
                structure_json=e["geometry"]["structure_json"],
                generation_share_s=e["generation_share_s"],endpoint_check_s=e["endpoint_check_s"],
                p0_s=b.get(k,{}).get("eval_wall_s",0),alignn_s=a.get(k,{}).get("eval_wall_s",0),metric_s=metric)
            result[e["path_role"]]=q
            pos[q["id"]]=q["draw"]
        grouped[block["target_id"]]=(result,block["distance"],pos)
    if sum(len(a) for a,_,_ in grouped.values())!=len(endpoints):
        raise ValueError("Incomplete request linkage")
    return grouped


def branches(all_rows, boundary, strategy):
    return [all_rows[f"{boundary}:{strategy}:{j}"] for j in range(2)]


def qualified(row):
    return bool(row["valid"] and row["c2_pass"] and row["native_pass"] and row["joint"])


class Uniqueness:
    def __init__(self):
        self.cache={}
        self.structures={}
        self.matcher=matcher()

    def same(self,a,b):
        key=tuple(sorted((a,b)))
        if a==b:
            return True
        if key not in self.cache:
            for p in key:
                if p not in self.structures:
                    self.structures[p]=Structure.from_dict(read(ROOT/p))
            sa,sb=(self.structures[p] for p in key)
            self.cache[key]=bool(pair(self.matcher,sa,sb)[0])
        return self.cache[key]

    def mark(self, rows):
        before=perf_counter()
        reps=[]
        flags=[]
        for row in rows:
            p=row["structure_json"]
            if not qualified(row) or p is None:
                flags.append(False)
                continue
            fresh=not any(self.same(p,q) for q in reps)
            flags.append(fresh)
            if fresh:
                reps.append(p)
        return flags,perf_counter()-before


def validations(grouped):
    gate=[]
    uniq=Uniqueness()
    for boundary in BOUNDARIES:
        for strategy in ("same","offset"):
            chosen=[]; reached=0; elapsed=0.
            for target in sorted(grouped):
                rows,_,_=grouped[target]
                ref=rows["C0"]
                sub=branches(rows,boundary,strategy)
                reached+=not all(r["terminal"]=="NO_SEMANTIC_BOUNDARY" for r in sub)
                before=perf_counter()
                chosen.append(choose(ref,sub)[0])
                elapsed+=sum(cost(r) for r in [ref,*sub])+perf_counter()-before
            flags,c=uniq.mark(chosen)
            elapsed+=c
            gate.append(dict(boundary=boundary,strategy=strategy,reached=reached,
                 eligible=reached>=12,qualified_unique=sum(flags),request_count=len(chosen),
                 audited_component_seconds=elapsed,
                 qualified_unique_per_component_s=sum(flags)/max(elapsed,1e-6)))
    table(OUT/"P218_Validation_Strategy_Selection.csv",gate)
    eligible=[g for g in gate if g["eligible"]]
    if not eligible:
        write(OUT/"P218_validation_gate.json",dict(status="STOP_NO_ELIGIBLE_BOUNDARY"))
        return
    winner=min(eligible,key=lambda q:(-q["qualified_unique_per_component_s"],q["strategy"]!="same",
                                      BOUNDARIES.index(q["boundary"])))
    write(ROOT/"manifests/strategy_lock.json",winner|dict(status="PASS",
        development_bank_sha=sha(ROOT/"data/validation/raw.jsonl")))


def bootstrap(x):
    rng=np.random.default_rng(216220)
    s=rng.integers(0,len(x),size=(20000,len(x)))
    q=x[s].mean(1)
    return np.quantile(q,[.025,.975]).tolist()


def discovery(groups):
    lock=read(ROOT/"manifests/strategy_lock.json")
    gate=lock["boundary"]; strategy=lock["strategy"]
    dist_rows=[]; picks=defaultdict(list)
    for t in sorted(groups):
        z,dist,ix=groups[t]
        c0=z["C0"]; independent=[z[f"I{j}"] for j in range(1,6)]
        same=branches(z,gate,"same")
        offset=branches(z,gate,"offset")
        random=branches(z,gate,"random")
        active=same if strategy=="same" else offset
        tcost=sum(cost(r) for r in [c0,*active])
        equal,_=funded_prefix(c0,independent,tcost)
        full=dict(M0=[c0],M1=[c0,independent[0]],M2=[c0,*independent[:2]],M3=[c0,*same],
                  M4=[c0,*offset],M5=[c0,*active],M7=[c0,*random],E2E_replay=equal,
                  M2_unguarded=[c0,*independent[:2]])
        for arm,pool in sorted(full.items()):
            before=perf_counter()
            if arm in ("M3","M4","M2_unguarded"):
                row=min(pool,key=lambda q:(score(q),q["id"]))
                audit={"fallback":False}
            else:
                row,audit=choose(c0,pool[1:])
            elapsed=perf_counter()-before
            picks[arm].append((t,row,audit,pool,elapsed))
            for a,b in combinations(pool,2):
                dist_rows.append(dict(target=t,arm=arm,candidate_a=a["id"],candidate_b=b["id"],
                    same_e3=a["e3"] is not None and a["e3"]==b["e3"],
                    fingerprint_distance=dist[ix[a["id"]]][ix[b["id"]]],
                    formation_energy_abs_diff=None if a["eform"] is None or b["eform"] is None else abs(a["eform"]-b["eform"]),
                    gap_abs_diff=None if a["gap"] is None or b["gap"] is None else abs(a["gap"]-b["gap"])))
    assert set(picks)==CORE
    table(OUT/"P218_Branch_Diversity.csv",dist_rows)
    valid={}; U={}; summaries=[]; details=[]
    uniq=Uniqueness()
    for arm, vals in sorted(picks.items()):
        flags,uniq_s=uniq.mark([v[1] for v in vals])
        U[arm]=np.asarray(flags,dtype=float)
        valid[arm]=np.asarray([v[1]["valid"] for v in vals],dtype=float)
        total=uniq_s+sum(sum(cost(r) for r in pool)+elapsed for t,r,audit,pool,elapsed in vals)
        for flag,(target,row,proof,pool,elapsed) in zip(flags,vals,strict=True):
            details.append(dict(target=target,arm=arm,qualified_unique=flag,qualified=qualified(row),
                row=row["id"],valid=row["valid"],C2=row["c2_pass"],parsed=row["parsed"],native=row["native_pass"],
                relax=row["relax"],eform_error=row["eform_error"],gap_error=row["gap_error"],
                joint=row["joint"],C0_fallback=proof["fallback"],reasons=proof.get("reasons"),
                selectors="|".join(r["path_role"] for r in pool),cost_s=sum(cost(r) for r in pool)+elapsed))
        ea=[v[1]["eform_error"] for v in vals if v[1]["eform_error"] is not None]
        eb=[v[1]["gap_error"] for v in vals if v[1]["gap_error"] is not None]
        summaries.append(dict(arm=arm,n=len(vals),valid_rate=valid[arm].mean(),qualified_unique_rate=U[arm].mean(),
            joint_rate=np.mean([v[1]["joint"] for v in vals]),eform_mae_on_finite=np.mean(ea) if ea else None,
            gap_mae_on_finite=np.mean(eb) if eb else None,n_eform=len(ea),n_gap=len(eb),
            component_s=total,qualified_unique_per_component_s=sum(flags)/max(total,1e-6)))
    table(OUT/"P218_Pilot_Results.csv",summaries)
    table(OUT/"P218_Per_Target.csv",details)
    effects=[]
    for baseline in ("M0","M1","M2","E2E_replay"):
        d=U["M5"]-U[baseline]
        l,h=bootstrap(d)
        effects.append(dict(reference=baseline,mean_difference_pp=d.mean()*100,lower=l*100,upper=h*100,
            reasonable_pp=(valid["M5"]-valid[baseline]).mean()*100,n=len(d),
            win=int((d>0).sum()),tie=int((d==0).sum()),loss=int((d<0).sum())))
    table(OUT/"P218_Equal_Budget_Results.csv",effects)
    write(OUT/"P218_discovery_decision.json",dict(status="INCONCLUSIVE",
        reason="Component-work replay only; a live equal-end-to-end-budget control is not established",
        strength="discovery", effects=effects,DFT_VERIFIED=False))


if __name__=="__main__":
    scope=sys.argv[1]
    group=start(scope)
    if scope=="validation":
        validations(group)
    elif scope=="discovery":
        discovery(group)
    else:
        raise ValueError(scope)
