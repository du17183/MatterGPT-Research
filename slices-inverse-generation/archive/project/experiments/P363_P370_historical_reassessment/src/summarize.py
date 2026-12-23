"""Read result receipts, calculate paired effects and preserve missing rows."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean, median

import numpy as np

OUT = Path(__file__).resolve().parents[1]
EX = OUT.parent
RAW = OUT/"raw"
EFFECTS = []

def read_csv(path):
    with Path(path).open(newline="") as f:
        return list(csv.DictReader(f))

def emit(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    assert keys
    with Path(path).open("w",newline="") as f:
        w = csv.DictWriter(f,keys)
        w.writeheader()
        w.writerows(rows)

def stats(rows, direction, cohort, baseline, candidate, metric, kind, group_name):
    """Input tuples (reference, candidate, stratum); one row per independent or technical pair."""
    rng = np.random.default_rng(363370)
    groups = defaultdict(list)
    for a,b,g in rows:
        groups[g].append([a,b])
    totals = np.zeros((20000,2))
    for group in groups.values():
        a = np.asarray(group)
        totals += a[rng.integers(len(a),size=(len(totals),len(a)))].sum(axis=1)
    a = np.array([(a,b) for a,b,_ in rows]).sum(axis=0)
    if kind=="reduction":
        v, draws = 1-a[1]/a[0], 1-totals[:,1]/totals[:,0]
    else:
        v, draws = (a[1]-a[0])/len(rows), (totals[:,1]-totals[:,0])/len(rows)
    ci = np.quantile(draws,[.025,.975])
    data = dict(direction=direction,cohort=cohort,reference=baseline,candidate=candidate,
                metric=metric,effect_type=kind,n_pairs=len(rows),unit=group_name,estimate=float(v),
                lo95=float(ci[0]),hi95=float(ci[1]),bootstrap=20000,seed=363370,
                base_total=round(float(a[0]),12),candidate_total=round(float(a[1]),12))
    EFFECTS.append(data)
    return data

def c2():
    grouped = defaultdict(dict)
    for r in read_csv(OUT/"P370_C2_Runtime_Results.csv"):
        grouped[r["panel"],r["repeat"]][r["arm"]] = float(r["elapsed_s"])
    for panel in sorted({x[0] for x in grouped}):
        for a,b in (("B0","B1"),("B0","B2"),("B0","B3"),("B0","B4"),("B0","B5"),("B2","B5")):
            stats([(x[a],x[b],"repeat") for (u,_),x in grouped.items() if u==panel],
                  "A",panel,a,b,"CPU replay wall","reduction","repeat on same panel")
    return {panel:{arm:median([x[arm] for (u,_),x in grouped.items() if u==panel])
                    for arm in ("B0","B1","B2","B3","B4","B5")} for panel in sorted({x[0] for x in grouped})}

def fd():
    historical = next(EX.glob("P348_P352*"))
    res = {}
    trials = []
    check = []
    for mode, file in (("development","p351_run_lock.json"),("independent","reserved64.json"),("tiling_confirm","reserved64.json")):
        roster = json.loads((historical/"manifests"/file).read_text())
        if mode=="development":
            roster = [r for name in ("fast","slow","failure") for r in
                      [q for q in roster["roster"] if q["stratum"]==name][:2]]
        groups = defaultdict(dict)
        expected = ("B6","B11") if mode=="tiling_confirm" else ("B0","B1","B6","B8","B2")
        for row in roster:
            case = row["case_id"]
            for arm in expected:
                path = RAW/"ordered_fd"/mode/"replays"/case/arm/"receipt.json"
                if not path.is_file():
                    trials.append(dict(panel=mode,case=case,arm=arm,stratum=row["stratum"],status="NOT_RUN_OR_PENDING"))
                    continue
                j = json.loads(path.read_text())
                op = j.get("optimizer",[])
                trial = dict(panel=mode,case=case,arm=arm,stratum=row["stratum"],status=j["status"],
                             request=row["request"],wall_s=j["wall_s"],cpu_s=j.get("cpu_s"),
                             cif_sha=j.get("cif_sha"),peak_kib=j.get("peak_kib"),scratch_bytes=max((x.get("working_array_estimated_bytes",0) for x in op),default=0),materialized_F=sum(x["materialized_f_values"] for x in op),
                             gradient_requests=sum(x["n_gradient"] for x in op),stage2_s=sum(x["stage2_wall_s"] for x in op),
                             optimized=len(op),optimization_identity=json.dumps([(x["x_end_sha"],x["f_end"],x["task"],
                               x["materialized_f_values"],x["nit"]) for x in op]),
                             receipt=str(path.relative_to(OUT)))
                groups[case][arm]=trial
                trials.append(trial)
        comparisons = {}
        pairs = (("B6","B11"),) if mode=="tiling_confirm" else (("B0","B1"),("B0","B6"),("B1","B6"),("B8","B6"),("B2","B6"))
        for a,b in pairs:
            together = [v for v in groups.values() if a in v and b in v]
            fair=[]
            for v in together:
                z,y=v[a],v[b]
                valid=z["status"] not in {"TIMEOUT","WORKER_DIED","WORKER_EXCEPTION"} and y["status"] not in {"TIMEOUT","WORKER_DIED","WORKER_EXCEPTION"}
                gate=dict(panel=mode,case=z["case"],reference=a,candidate=b,
                          same_status=z["status"]==y["status"],same_cif=z["cif_sha"]==y["cif_sha"],
                          same_optimizer=z["optimization_identity"]==y["optimization_identity"],
                          both_completed=valid)
                check.append(gate)
                if valid:
                    fair.append(v)
            strict = sum(r["same_status"] and r["same_cif"] and r["same_optimizer"] and r["both_completed"]
                         for r in check if r["panel"]==mode and r["reference"]==a and r["candidate"]==b)
            item = dict(attempted_pairs=len(together),terminal_pairs=len(fair),strict_pairs=strict,
                        candidate_with_cif=sum(bool(v[b]["cif_sha"]) for v in together),
                        reference_peak_workspace_bytes=max((v[a]["scratch_bytes"] for v in together),default=0),
                        candidate_peak_workspace_bytes=max((v[b]["scratch_bytes"] for v in together),default=0),
                        reference_peak_worker_rss_kib=max((v[a]["peak_kib"] or 0 for v in together),default=0),
                        candidate_peak_worker_rss_kib=max((v[b]["peak_kib"] or 0 for v in together),default=0),
                        same_cif_written=sum(bool(v[b]["cif_sha"]) and v[b]["cif_sha"]==v[a]["cif_sha"] for v in together))
            if together:
                item["wall"] = stats([(v[a]["wall_s"],v[b]["wall_s"],v[a]["stratum"]) for v in together],
                                       "B",mode,a,b,"full P96 wall","reduction","structure, stratified")
            if fair:
                if all(v[a]["cpu_s"] is not None and v[b]["cpu_s"] is not None for v in fair):
                    stats([(v[a]["cpu_s"],v[b]["cpu_s"],v[a]["stratum"]) for v in fair],
                          "B",mode,a,b,"full P96 process CPU; completed pairs","reduction","structure, stratified")
                valid_stage = [v for v in fair if v[a]["optimized"] and v[b]["optimized"]]
                if valid_stage:
                    stats([(v[a]["stage2_s"],v[b]["stage2_s"],v[a]["stratum"]) for v in valid_stage],
                          "B",mode,a,b,"Stage 2 wall; optimized pairs","reduction","structure, stratified")
            comparisons[a+" vs "+b]=item
        res[mode]=comparisons
    emit(OUT/"P370_Ordered_FD_Results.csv",trials)
    emit(OUT/"P367_FD_Strict_Equivalence.csv",check)
    return res

def archive():
    result={}
    for f,d,key,arm,measure,comparisons,group in [
        ("P370_Tokenizer_Results.csv","D",("seed","selection","target"),"policy","valid",
         (("E1C","size_route_12"),("BWC","size_route_12"),("E2","size_route_12")),("seed","selection")),
        ("P370_Tokenizer_Results.csv","D",("seed","selection","target"),"policy","joint",
         (("E1C","size_route_12"),("BWC","size_route_12"),("E2","size_route_12")),("seed","selection")),
        ("P370_Pareto_Search_Results.csv","E",("cohort","target","seed"),"arm","good_e3",
         (("D4","sequential_diverse"),("D4","endpoint_Pareto"),("D4","retrospective_oracle"),("D4","best_of_k")),("cohort",))]:
        raw=read_csv(OUT/f)
        pair=defaultdict(dict)
        for r in raw:
            if r.get("budget_endpoints","8")!="8":
                continue
            cell = tuple(r[k] for k in group)
            observation=tuple(r[k] for k in key)
            pair[cell][observation] = pair[cell].get(observation,{}) | {r[arm]:float(r[measure])}
        for cell,obs in pair.items():
            for a,b in comparisons:
                # Aggregate historical repeated sampling/training weights within target first.
                target=defaultdict(list)
                for k,v in obs.items():
                    if a in v and b in v:
                        target[k[key.index("target")]].append((v[a],v[b]))
                if target:
                    complete=[(mean(x for x,_ in values),mean(y for _,y in values),"target")
                              for values in target.values()]
                    stats(complete,d,"/".join(cell),a,b,measure,"difference","target (paired within seed)")
    return result

def endpoints():
    by_token = {}
    for mode in ("endpoints","repair_endpoints"):
        root = RAW/"ordered_fd"/mode/"replays"
        for path in root.glob("*/*/receipt.json"):
            record = json.loads(path.read_text())
            by_token[record["case"]]=record
    rows=[]
    s=json.loads((RAW/"online_search.json").read_text())
    data = [("E",r["target"],r["arm"],r["native"]) for r in s["receipts"]]
    source=RAW/"online_repair.json"
    if source.is_file():
        data.extend(("C",r["original"],r["arm"],[r["raw"]] if r.get("raw") else [])
                    for r in json.loads(source.read_text()))
    for direction,t,a,strings in data:
        checked=[by_token.get(hashlib.sha256(x.encode()).hexdigest()) for x in sorted(set(strings))]
        m=[q for q in checked if q]
        rows.append(dict(direction=direction,target=t,arm=a,unique_native_strings=len(checked),
                         P96_receipts=len(m),reasonable_unique_CIF_bytes=len({j["cif_sha"] for j in m
                           if j["status"]=="UNIQUE_CIF" and j.get("cif_sha")}),geometry_not_run=len(checked)-len(m),
                         property="NOT_EVALUATED",status_counts=json.dumps(Counter(j["status"] for j in m))))
    emit(OUT/"P365_Actual_Geometry_Pilots.csv",rows)
    groups=defaultdict(dict)
    for r in rows:
        if r["direction"]=="C" and not r["geometry_not_run"]:
            groups[r["target"]][r["arm"]]=r["reasonable_unique_CIF_bytes"]
    for a in ("fixed_latest","random_local"):
        selected=[(v[a],v["clause_order"],"case") for v in groups.values() if a in v and "clause_order" in v]
        if selected:
            stats(selected,"C","P290 four exploratory cases",a,"clause_order","P96 reasonable CIF",
                  "difference","historical failure case; exploratory")
    return rows

def main():
    summary=dict(c2_median_s=c2(),fd=fd(),archive=archive(),new_geometry=endpoints())
    j=RAW/"c2_gauge_check.json"
    if j.is_file():
        summary["c2_gauge"]=json.loads(j.read_text())
    emit(OUT/"P370_Paired_Effects.csv",EFFECTS)
    (RAW/"pilot_summary.json").write_text(json.dumps(summary,indent=2))

if __name__ == "__main__":
    main()
