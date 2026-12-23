"""Audit the frozen P410 request tape, solver receipts and actual CIF bytes."""

import argparse
import ast
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from heapq import heapify, heappop, heappush
from pathlib import Path

import numpy as np

from replay_public_metrics import ROOT, frozen_function, read_rows


def sha(data):
    return hashlib.sha256(data).hexdigest()


def cif_bytes(directory, receipt):
    files = list((directory / "structures").glob("*.cif"))
    if receipt["cif_sha"] is None:
        assert not files, directory
        return None
    assert len(files) == 1, directory
    data = files[0].read_bytes()
    assert sha(data) == receipt["cif_sha"], files[0]
    return data


def read_json(path):
    return json.loads(Path(path).read_bytes())


def replay_system(phase, sources, p116, jobs, outcomes):
    sys.path.insert(0, str(next(ROOT.glob("P111_*/src"))))
    from select111 import take

    public = phase / "P410_final_thesis_experiments"
    runtime = {
        row["arm"]: row for row in read_rows(public / "P410_End_to_End_Runtime.csv") if row["phase"] == "formal"
    }
    released_budget = {
        (row["arm"], float(row["budget_s"])): int(row["reasonable_unique"])
        for row in read_rows(public / "P410_Fixed_Budget_Results.csv") if row["phase"] == "formal"
    }
    replay_source = sources / "src/replay_analysis.py"
    constants = ast.parse(replay_source.read_bytes()).body
    config = next(
        ast.literal_eval(node.value) for node in constants
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CONFIGS" for t in node.targets)
    )
    scope = dict(CONFIGS=config, defaultdict=defaultdict, heapify=heapify, heappop=heappop, heappush=heappush,
                 Path=Path, csvrows=read_rows, read=read_json, key=lambda value: sha(str(value).encode()))
    for name in ("historical_costs", "property_cost", "replay"):
        frozen_function(replay_source, name, scope)
    cpu_workers = {int(row["fixed_resources_cpu_workers"]) for row in runtime.values()}
    assert cpu_workers == {10}
    replay = scope["replay"](jobs, outcomes, scope["historical_costs"](p116), 10)

    test = p116 / "data/test"
    pools_by_candidate = {
        row["id"]: pool for pool in read_json(test / "pools.json") for row in pool["rows"]
    }
    classes = {
        (row["cell"], row["id"]): row["e3_pooled_class"] for row in read_rows(test / "global_unique_ledger.csv")
    }
    by_pool = defaultdict(list)
    for job in jobs:
        by_pool[job["target"], job["ckpt"], job["decode"]].append(job)
    slots = {}
    for key, contents in by_pool.items():
        target, seed, decoder = key
        pool = pools_by_candidate[contents[0]["id"]]
        assert {job["id"] for job in contents} == {row["id"] for row in pool["rows"]}
        for candidate in pool["rows"]:
            if candidate["valid"]:
                assert all(record["cif_sha"] == candidate["cif_sha"] for record in outcomes[candidate["id"]].values())
        chosen, _ = take(pool["rows"], pool["distance"], "D4", 3, seed, target)
        chosen_rows = [pool["rows"][i] for i in chosen if pool["rows"][i]["valid"]]
        cell = "B" if decoder == "C0" else "D"
        slots[key] = {classes[cell, row["id"]] for row in chosen_rows}

    result = {}
    for arm, decoder, _ in config:
        rows = [row for row in replay if row["arm"] == arm]
        finish = max(row["finish_s"] for row in rows)

        def unique(limit):
            return len({(row["target"], item) for row in rows if row["finish_s"] <= limit
                        for item in slots[row["target"], row["ckpt"], decoder]})

        budgets = {str(cap): unique(cap) for cap in sorted(cap for a, cap in released_budget if a == arm)}
        for cap, count in budgets.items():
            assert count == released_budget[arm, float(cap)], (arm, cap, count)
        throughput = 60 * unique(finish) / finish
        assert math.isclose(throughput, float(runtime[arm]["replay_d4_reasonable_unique_per_min"]), rel_tol=1e-12)
        result[arm] = dict(wall_s_replay=finish, unique=unique(finish), unique_per_min_replay=throughput,
                           unique_by_budget_s=budgets)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extracted", type=Path, help="directory extracted from p410-formal-results.tar.gz")
    parser.add_argument("output", type=Path)
    parser.add_argument("--p116", type=Path, help="verified P116 original experiment root for D4 service replay")
    args = parser.parse_args()
    for row in read_rows(args.extracted / "_migration_manifest_p410-formal-results.csv"):
        file = args.extracted / row["path"]
        assert file.resolve().is_relative_to(args.extracted.resolve()) and not file.is_symlink()
        data = file.read_bytes()
        assert len(data) == int(row["size"]) and sha(data) == row["sha256"], file
    phase = next((args.extracted / "experiments").glob("P407_P410_*"))
    jobs = json.loads((phase / "manifests/formal_jobs.json").read_bytes())
    assert len(jobs) == len({row["id"] for row in jobs}) == 1536
    categories = {job["target"]: job["category"] for job in jobs}
    targets = sorted(categories, key=lambda target: (categories[target], target))
    assert len(targets) == 32 and {job["ckpt"] for job in jobs} == {9301, 9302, 9303}
    assert set(Counter((j["target"],j["decode"],j["ckpt"]) for j in jobs).values()) == {8}

    sources = next(ROOT.glob("P407_P410_*"))
    exact_pair = frozen_function(sources / "src/campaign.py", "exact_pair", {})
    scope = {"np": np, "N": 20000, "SEED": 407410}
    weights = frozen_function(sources / "src/analyze.py", "weights", scope)
    weights_by_target = weights([categories[target] for target in targets])
    times = defaultdict(lambda: np.zeros(2))
    candidate_counts = Counter(job["decode"] for job in jobs)
    valid_counts = Counter()
    identity = Counter()
    outcomes = {}
    for job in jobs:
        if not job["eligible"]:
            continue
        directory = phase / "raw/formal" / sha(job["id"].encode())
        pairs = []
        outcome = outcomes.setdefault(job["id"], {})
        for method in ("native_serial", "native_original"):
            case = directory / method
            receipt = json.loads((case / "receipt.json").read_bytes())
            assert receipt["case"] == job["id"] and receipt["arm"] == method
            assert receipt["result"]["input_sha256"] == sha(job["raw"].encode())
            outcome[method] = receipt
            pairs.append((receipt, cif_bytes(case, receipt)))
        (left, original), (right, new) = pairs
        identity["eligible_pairs"] += 1
        identity["frozen_exact_pairs"] += exact_pair(left, right)
        if left["optimizer"]:
            identity["solved_pairs"] += 1
            identity["trace_pairs"] += [x["trace_sha"] for x in left["optimizer"]] == [
                x["trace_sha"] for x in right["optimizer"]
            ]
        if original is not None:
            identity["cif_pairs"] += 1
            identity["cif_bytes_exact"] += original == new
            valid_counts[job["decode"]] += 1
        times[job["decode"], job["target"]] += [left["wall_s"], right["wall_s"]]
    assert dict(identity) == dict(eligible_pairs=1525, frozen_exact_pairs=1525, solved_pairs=1180,
                                  trace_pairs=1180, cif_pairs=1180, cif_bytes_exact=1180)

    published = read_rows(phase / "P410_final_thesis_experiments/P410_Paired_Effects.csv")
    reductions = {}
    for decoder, contrast in (("C0", "A2-A0"), ("C2", "A3-A1")):
        data = np.stack([times[decoder, target] for target in targets])
        delta = 1 - data[:, 1].sum() / data[:, 0].sum()
        lo, hi = np.quantile(1 - (weights_by_target @ data[:, 1]) / (weights_by_target @ data[:, 0]), [.025, .975])
        details = {"effect": float(delta), "lo": float(lo), "hi": float(hi)}
        expected = next(row for row in published if row["metric"] == "p96_relative_time_reduction" and row["contrast"] == contrast)
        for key, value in details.items():
            assert math.isclose(value, float(expected[key]), rel_tol=0, abs_tol=1e-13), (decoder, key)
        reductions[decoder] = details

    pooled = next(ROOT.glob("P116_*/data/test/global_unique_ledger.csv"))
    selected = defaultdict(set)
    for row in read_rows(pooled):
        if row["target"] in categories and row["cell"] in {"B", "D"}:
            selected[row["cell"]].add((row["target"], row["e3_pooled_class"]))
    assert {key: len(values) for key, values in selected.items()} == {"B": 226, "D": 263}
    result = dict(targets=len(targets), requests_by_decode=candidate_counts, accepted_cifs=valid_counts,
                  identity=identity, b3_timing=reductions,
                  unique_cifs_d4_from_p116_ledger={key: len(values) for key, values in selected.items()})
    if args.p116:
        result["historical_service_replay"] = replay_system(phase, sources, args.p116, jobs, outcomes)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
