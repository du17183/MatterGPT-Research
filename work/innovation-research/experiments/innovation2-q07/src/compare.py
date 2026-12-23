"""Measure frozen endpoints, candidate pool ceilings, and paired cold-start throughput."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
from statistics import mean
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT.parent
sys.path[:0] = [str(EXPERIMENTS / "innovation2-q01-oracle/src"),
                str(EXPERIMENTS / "innovation2-routing-confirm/src"),
                str(EXPERIMENTS / "innovation2-routing-ablation/src")]
import oracle
from audit import receipts, row_id
from verify import check_c2, Grammar, Masks, snapshot

# The frozen P15 evaluator imports its own unrelated module named audit.
sys.modules.pop("audit")
oracle.ROOT = ROOT
read = oracle.read
save = oracle.save


def full_pool(directory, endpoints, props, selector):
    work = directory / "evaluation/work"
    work.mkdir(parents=True, exist_ok=False)
    save(work / "endpoint_records.json", endpoints)
    keys = dict.fromkeys(row["geometry"]["structure_sha256"] for row in endpoints if row["geometry"]["valid"])
    for kind, values in props.items():
        path = work / kind
        path.mkdir()
        (path / "predictions.jsonl").write_text("".join(values[k] + "\n" for k in keys))
    if not keys:
        return dict(reasonable=0, unique=0, mean_distance=None)
    original, paths = sys.argv, sys.path.copy()
    try:
        sys.argv = list(map(str, (oracle.SELECTOR, oracle.FROZEN_SCRIPT, oracle.UPSTREAM, directory, "--select", 3)))
        with (directory / "e3-d4.log").open("w") as log, redirect_stdout(log):
            exec(selector, {"__file__": str(oracle.SELECTOR), "__name__": "__main__"})
    finally:
        sys.argv, sys.path[:] = original, paths
    pool, = read(directory / "pools.json")
    valid = [i for i, row in enumerate(pool["rows"]) if row["valid"]]
    distances = [pool["distance"][i][j] for i, j in combinations(valid, 2)]
    return dict(reasonable=len(valid), unique=pool["pool_e3"], mean_distance=mean(distances) if distances else None)


def audit_target(payload):
    phase, block, arm, i = payload
    stem = f"{phase}-{block}-{arm}"
    raw = ROOT / "raw"
    online = raw / stem / f"pool_{i:03d}"
    complement = raw / f"{stem}-complement" / f"pool_{i:03d}"
    generation = raw / f"{stem}-generate"
    directory = raw / "pool-audit" / f"{stem}-{i:03d}"
    directory.mkdir(parents=True, exist_ok=True)
    summary = directory / "summary.json"
    if summary.is_file():
        return read(summary)
    selector = compile(oracle.SELECTOR.read_bytes(), str(oracle.SELECTOR), "exec")
    ledger = read(generation / "proposal-ledger" / f"{i:03d}.json")
    original = {row["request_id"]: row for row in ledger["proposals"]}
    service = {}
    cache = {}
    proxies = {"p0": {}, "alignn": {}}
    for pool in (online, complement):
        endpoints = read(pool / "evaluation/work/endpoint_records.json")
        submitted = read(pool / "queue.json")
        assert len(submitted) == len(endpoints) == 3
        for kind, values in proxies.items():
            values.update(oracle.predictions(pool, endpoints, kind))
        for slot, (request, row) in enumerate(zip(submitted, endpoints, strict=True)):
            identity = request.get("proposal_request_id", request["request_id"])
            assert row_id(dict(request, request_id=identity)) == row_id(original[identity])
            assert identity not in cache
            real = original[identity]["proposal_index"]
            cache[identity] = dict(row, row_id=identity, request_id=identity, draw_index=real)
            runtime = read(pool / f"draw-{slot:03d}.runtime.json")
            assert runtime["returncode"] == 0, (pool, slot, runtime)
            service[identity] = runtime["end"] - runtime["start"]
    assert original.keys() == cache.keys()
    endpoints = [cache[row["request_id"]] for row in ledger["proposals"]]
    full = full_pool(directory / "six", endpoints, proxies, selector)
    chosen = tuple(ledger["selected"])
    subsets = []
    for slots in oracle.TRIPLES:
        order = chosen if tuple(sorted(chosen)) == slots else slots
        value = oracle.evaluate_subset(directory, "set-" + "".join(map(str, slots)), order, endpoints, proxies, selector)
        subsets.append(value)
    max_unique = max(value["unique"] for value in subsets)
    comparison, = [value for value in subsets if value["order"] == chosen]
    delivered_file = online / "pipeline_result.json"
    live = read(delivered_file)["pools"][0] if delivered_file.exists() else dict(unique_reasonable=0, selected_unique=0)
    assert comparison["unique"] == live["unique_reasonable"], (stem, i)
    assert comparison["d4_unique"] == live["selected_unique"], (stem, i)
    measurement = read(online / "generation_runtime.json")
    prompt = len(endpoints[0]["prompt"]) + 1
    result = dict(target=endpoints[0]["target_id"], full=full, oracle=max_unique, selected=comparison,
                  subsets=subsets, diagnostic_b3_service_s=sum(service.values()),
                  tokens=sum(row["forward"] for row in ledger["proposals"]),
                  packed_generation_steps=measurement["launches"] * measurement["chunk"],
                  packed_prefill_steps=prompt,
                  generation_s=measurement["wall_s"],
                  interventions=sum(measurement.get("peer_interventions", [])))
    save(summary, result)
    return result


def gain(candidate, base):
    return 100 * (candidate / base - 1) if base else None


def evaluate(phase):
    config = read(ROOT / "config" / f"{phase}.json")
    tasks = [(phase, block, arm, i) for block, case in config["cohorts"].items()
             for arm in case["order"] for i in range(config["targets_per_block"])]
    snapshot_data = read(snapshot)
    grammar = Grammar(snapshot_data["stoi"])
    mask = Masks(grammar)
    runs = {}
    from collections import Counter
    for block, case in config["cohorts"].items():
        roster = read(ROOT / "config" / f"roster-{block}.json")
        runs[block] = {}
        paired = {}
        for arm in case["order"]:
            stats, _, rows = receipts(ROOT / "raw" / f"{phase}-{block}-{arm}", roster, case)
            counts = Counter()
            for i, target in enumerate(roster):
                tapes = np.random.default_rng(case["seed"] + i).random((6, 416))
                assert len(rows[i]) == 6
                for row, tape in zip(rows[i], tapes, strict=True):
                    assert row["tape_sha"] == sha256(tape.astype("<f8").tobytes()).hexdigest()
                    check_c2(row, target, grammar, mask, counts)
            paired[arm] = rows
            stats["c2"] = counts
            runs[block][arm] = stats
        assert all(data["clock"]["weights"] == runs[block]["g0"]["clock"]["weights"]
                   for data in runs[block].values())
        if "g3" in paired:
            assert all(row_id(paired["g3"][i][0]) == row_id(paired["g0"][i][0]) for i in range(len(roster)))
    with ProcessPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(audit_target, tasks))
    by_run = {}
    for (_, block, arm, _), result in zip(tasks, results, strict=True):
        by_run.setdefault((block, arm), []).append(result)
    per_arm = {}
    for (block, arm), items in by_run.items():
        stat = runs[block][arm]
        stat["pool_metrics"] = items
        per_arm.setdefault(arm, []).append(stat)
    totals = {}
    metrics = ("reasonable_unique", "total_s", "gpu_seconds", "reconstruction_cpu_s", "d4_unique")
    sum_fields = ("tokens", "packed_generation_steps", "packed_prefill_steps", "diagnostic_b3_service_s", "interventions")
    for arm, arms in per_arm.items():
        items = [x for stat in arms for x in stat["pool_metrics"]]
        stat = {key: sum(row[key] for row in arms) for key in metrics}
        stat.update({key: sum(row[key] for row in items) for key in sum_fields})
        stat.update(compositions=len(items), proposals=len(items)*6, online_b3_slots=len(items)*3,
                    diagnostic_remaining_b3_slots=len(items)*3,
                    c2_chosen_tokens=sum(row["c2"]["chosen_tokens"] for row in arms),
                    raw_reasonable=sum(row["full"]["reasonable"] for row in items),
                    pool_unique=sum(row["full"]["unique"] for row in items),
                    oracle=sum(row["oracle"] for row in items),
                    oracle_full=sum(row["oracle"] == 3 for row in items),
                    route_full=sum(row["selected"]["unique"] == 3 for row in items),
                    joint_unique=sum(row["selected"]["joint_unique"] for row in items),
                    eform_hit=sum(row["selected"]["eform_hit"] for row in items),
                    gap_hit=sum(row["selected"]["gap_hit"] for row in items))
        distances = [row["full"]["mean_distance"] for row in items if row["full"]["mean_distance"] is not None]
        stat.update(cif_per_min=60*stat["reasonable_unique"]/stat["total_s"],
                    reasonable_fraction=stat["raw_reasonable"]/stat["proposals"],
                    joint_fraction=stat["joint_unique"]/max(stat["d4_unique"], 1),
                    mean_pool_distance=mean(distances), distance_targets=len(distances))
        totals[arm] = stat
    baseline = totals["g0"]
    gates = {}
    for arm, row in totals.items():
        if arm == "g0":
            continue
        volume = gain(row["reasonable_unique"], baseline["reasonable_unique"])
        speed = gain(row["cif_per_min"], baseline["cif_per_min"])
        blocks = {key: gain(pack[arm]["cifs_min"], pack["g0"]["cifs_min"]) for key, pack in runs.items()}
        guards = dict(reasonable=row["reasonable_fraction"] >= baseline["reasonable_fraction"]-.02,
                      properties=row["joint_fraction"] >= baseline["joint_fraction"]-.05,
                      diversity=row["mean_pool_distance"] >= baseline["mean_pool_distance"]-.01,
                      pool_oracle=row["oracle"] >= baseline["oracle"],
                      identical_budget=row["online_b3_slots"] == baseline["online_b3_slots"] and
                          row["proposals"] == baseline["proposals"])
        primary = (volume >= 5 and speed >= 5) if phase == "pilot" else (
            len(blocks) == 6 and all(x > 10 for x in blocks.values()))
        gates[arm] = dict(volume_gain_pct=volume, throughput_gain_pct=speed, blocks_pct=blocks,
                          guardrails=guards, passed=primary and all(guards.values()))
    report = dict(phase=phase, totals=totals, runs=runs, gates=gates, frozen_c2=snapshot_data["stamps"])
    save(ROOT / "raw" / f"{phase}-comparison.json", report)
    print(json.dumps(dict(totals=totals, gates=gates), indent=2))


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("phase", choices=("pilot", "holdout"))
    args = parser.parse_args()
    assert os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    evaluate(args.phase)
