"""Budgeted archive pilots for Counterexample Backtracking and Pareto selection."""
import ast
import csv
import hashlib
import json
import random
from collections import defaultdict, Counter
from itertools import combinations
from pathlib import Path

from codecs153 import C2
from core166 import cohort
from formal173 import native_conditions
from periodic166 import parse
from search_repair166 import pick_metrics
from select111 import take

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT.parent

def csv_read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def save(name, rows):
    headers = list(dict.fromkeys(k for row in rows for k in row))
    with (ROOT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, headers)
        w.writeheader()
        w.writerows(rows)

def seed_for(x):
    return int(hashlib.sha256(x.encode()).hexdigest()[:16], 16)

def backtracking():
    parent = next(EX.glob("P190_P194*")) / "P190_failure_attribution"
    reg = {(r["baseline"], r["request"]): r for r in csv_read(parent / "P190_Failure_Registry.csv")}
    attempts = defaultdict(list)
    for r in csv_read(parent / "P190_Oracle_Repair_Attempts.csv"):
        attempts[r["arm"],r["request"]].append(r)
    selection = csv_read(parent / "P190_Oracle_Selection_Per_Request.csv")
    records = []
    for result in selection:
        key = (result["arm"], result["request"])
        source = reg.get(key)
        if source is None:
            # Original registry stores one row per source arm, reject ambiguous joins.
            raise ValueError(f"P190 missing source: {key}")
        if not source["uncovered"]:
            raise ValueError(f"Missing witness metadata: {key}")
        targets = frozenset(ast.literal_eval(source["uncovered"]))
        existing = attempts[key]
        if not existing:
            continue
        def allowed(r):
            added = ast.literal_eval(r["added"])
            addressed = {i for u,v,_ in added for i in (u,v)}
            return targets <= addressed
        options = [r for r in existing if allowed(r)]
        if options:
            # Same observed action set. Coverage witness excludes paths that leave a missing node.
            option = min(options, key=lambda r: (len(ast.literal_eval(r["added"])), float(r["cost"]), int(r["trial"])))
        else:
            option = None
        baseline = min(existing, key=lambda r: int(r["trial"]))
        random_pick = random.Random(seed_for(str(key))).choice(existing)
        for method, chosen in [("fixed_first", baseline), ("random_logged", random_pick), ("witness_min_edges", option)]:
            if chosen:
                _, nodes, edges, _ = parse(chosen["text"])
                seen = {i for u,v,_ in edges for i in (u,v)}
                cover = len(seen) == len(nodes)
                native = bool(C2.native(chosen["text"]))
                assert native == (chosen["native"] == "True"), (key, chosen["trial"])
                old_trial = result["chosen_attempt"]
                quality = (result["added_unique"] == "True") if str(chosen["trial"]) == old_trial else ""
                edge_ops = len(ast.literal_eval(chosen["added"]))
            else:
                cover, native, quality, edge_ops = False, False, "", ""
            records.append(dict(panel="P190 archive action support", arm=result["arm"], request=key[1], target=result["target"],
                                strategy=method, attempted=1 if chosen else 0, covered=cover, native=native,
                                known_reasonable_unique=quality, missing=len(targets), edges_changed=edge_ops,
                                trial=chosen["trial"] if chosen else "", archived_actions=len(existing)))
    old = next(EX.glob("P268_P290*")) / "P272_I04_counterexample_backtracking"
    pool = json.loads((old / "endpoint_repair_retry/discovery/pools.json").read_text())
    endpoints = {r["id"]:r for block in pool for r in block["rows"]}
    for r in csv_read(old/"repair_attempts.csv"):
        label = endpoints.get(r["row_id"])
        records.append(dict(panel="P290 exact recorded costs, unequal arms", arm="I04", request=r["failed_case"],
                            strategy=r["method"], model_forwards=r["model_forwards"],
                            native_validator_calls=r["native_candidates"], elapsed_s=r["decoded_cpu_s"],
                            native=r["native_success"], evaluated_endpoint=(label is not None),
                            valid=(label["valid"] if label is not None else ""), scope=r["scope"]))
    save("P370_Backtracking_Results.csv", records)

def prioritise(pool, indices):
    """Frozen P0 score front. The order only consults evaluated candidates."""
    rows, distances = pool["rows"], pool["distance"]
    eligible = [i for i in indices if rows[i]["valid"] and rows[i]["fingerprint"]
                and rows[i]["P0_error"] is not None and rows[i]["P0_error"] <= .35]
    rank = lambda i: (rows[i]["P0_error"] if rows[i]["P0_error"] is not None else float("inf"), i)
    keep = sorted(eligible, key=rank)[:1]
    if not keep:
        keep = sorted(indices, key=rank)[:1]
    for _ in range(2):
        remaining = [i for i in indices if i not in keep]
        if not remaining:
            break
        candidates = [i for i in remaining if i in eligible] or remaining
        winner = max(candidates, key=lambda i:(min(distances[i][j] for j in keep), -rank(i)[0], -i))
        keep.append(winner)
    return tuple(keep)

def pareto():
    history = next(EX.glob("P160_P166*")) / "P163_N17_N18_search_and_repair/N17_Per_Pool_Results.csv"
    historical = {(r["cohort"],r["target"],str(r["seed"]),r["role"]):int(r["good_e3"]) for r in csv_read(history)}
    records = []
    for name in ("P115_C2_MLE","P116_C2","P159S_BPE","P159S_PEAR"):
        _, pools = cohort(name)
        for pool in pools:
            rows, distances = pool["rows"],pool["distance"]
            key = (name,pool["target_id"],str(pool["seed"]))
            final = take(rows,distances,"D4",3,pool["seed"],pool["target_id"])[0]
            baseline = pick_metrics(rows,distances,final)
            assert baseline["good_e3"] == historical[(*key,"D4")]
            chronological = sorted(range(8),key=lambda i:(rows[i].get("draw",i),i))
            for budget in (4,6,8):
                indices = chronological[:budget]
                rank = lambda i: (not rows[i]["valid"],rows[i]["P0_error"] if rows[i]["P0_error"] is not None else float("inf"),i)
                methods = dict(best_of_k=tuple(sorted(indices,key=rank)[:3]),
                               sequential_diverse=prioritise(pool, indices))
                if budget == 8:
                    methods["D4"] = final
                for method, selected in methods.items():
                    m = pick_metrics(rows,distances,selected)
                    records.append(dict(cohort=name,target=key[1],seed=key[2],arm=method,budget_endpoints=budget,
                                        scope="archived same-pool chronological readout", selected=list(selected),**m))
                if budget == 8:
                    for method in ("endpoint_Pareto","retrospective_oracle"):
                        records.append(dict(cohort=name,target=key[1],seed=key[2],arm=method,budget_endpoints=8,
                                            scope="same-pool historical result",good_e3=historical[(*key,method)]))
    save("P370_Pareto_Search_Results.csv", records)

if __name__ == "__main__":
    import sys
    {"C":backtracking,"E":pareto}[sys.argv[1]]()
