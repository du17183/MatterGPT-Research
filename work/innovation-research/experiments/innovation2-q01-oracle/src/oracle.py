"""Replay frozen E3/D4 for every budget-feasible trio of actual B3 endpoints."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
from random import Random
from statistics import fmean
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT.parent
REF = ROOT.parents[3] / "slices-inverse-generation"
GPU_RECON = EXPERIMENTS / "GPU_RECON_4090/source"
UPSTREAM = REF / "local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
SELECTOR = GPU_RECON / "select_d4.py"
FROZEN_SCRIPT = REF / ".rebuild_local/local-candidate-pool.py"
sys.path[:0] = [str(EXPERIMENTS / "innovation2-routing-ablation/src"),
                str(EXPERIMENTS / "innovation2-routing-diverse-select/src")]
from pool_selection import choose, structure
from canonical_voltage import canonical
from diverse_subset import dissimilarity, select

TRIPLES = tuple(combinations(range(6), 3))
ARMS = tuple(f"A{i}" for i in range(7))


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def predictions(pool, endpoints, kind):
    path = pool / "evaluation/work" / kind / "predictions.jsonl"
    if not path.exists() and not any(row["geometry"]["valid"] for row in endpoints):
        return {}
    by_hash = {}
    for line in path.read_text().splitlines():
        item = json.loads(line)
        by_hash[item["structure_sha256"]] = line
    assert {row["geometry"]["structure_sha256"] for row in endpoints
            if row["geometry"]["valid"]} <= by_hash.keys(), (pool, kind)
    return by_hash


def greedy_maxmin(rows, evaluations):
    keys = {i: canonical(key) if rows[i]["native_parse"] and components else key
            for i, key, components, _, _ in evaluations}
    profiles = {i: Counter(keys[i][1]) for i, _, _, _, good in evaluations if good}
    chosen = []
    for _ in range(3):
        seen = {keys[i] for i in chosen if rows[i]["native_parse"]}

        def priority(i):
            value = min((dissimilarity(profiles[i], profiles[j]) for j in chosen
                         if i in profiles and j in profiles), default=0.0)
            return (i in profiles, rows[i]["native_parse"], keys[i] not in seen, value, -i)

        chosen.append(max((i for i in range(6) if i not in chosen), key=priority))
    return tuple(sorted(chosen))


def choices(rows, target_name):
    evaluations, a3, _ = choose(rows, 3, True, True)
    a2 = choose(rows, 3, True, False)[1]
    detailed = [(i, *structure(row["slices"].split()), evaluations[i]["eligible"])
                for i, row in enumerate(rows)]
    seed = int.from_bytes(sha256(f"Q01/A1/{target_name}/{rows[0]['sampling_seed']}".encode()).digest(), "big")
    return dict(A0=(0, 1, 2), A1=Random(seed).choice(TRIPLES),
                A2=tuple(a2), A3=tuple(a3), A4=greedy_maxmin(rows, detailed),
                A5=tuple(sorted(select(detailed, rows, 3))))


def evaluate_subset(root, name, order, endpoints, props, selector):
    dest = root / name
    work = dest / "evaluation/work"
    work.mkdir(parents=True, exist_ok=False)
    subset = [dict(endpoints[i], draw_index=j) for j, i in enumerate(order)]
    save(work / "endpoint_records.json", subset)
    hashes = dict.fromkeys(row["geometry"]["structure_sha256"] for row in subset
                           if row["geometry"]["valid"])
    for kind, by_hash in props.items():
        output = work / kind
        output.mkdir()
        (output / "predictions.jsonl").write_text("".join(by_hash[key] + "\n" for key in hashes))
    argv, paths = sys.argv, sys.path.copy()
    with (dest / "e3-d4.log").open("w") as log, redirect_stdout(log):
        sys.argv = list(map(str, (SELECTOR, FROZEN_SCRIPT, UPSTREAM, dest, "--select", 3)))
        try:
            exec(selector, {"__file__": str(SELECTOR), "__name__": "__main__"})
        except ValueError as exc:
            if hashes or str(exc) != "No valid structure fingerprints":
                raise
            # The frozen online pipeline terminates this case before selection.
            # Record that E3 evaluated the empty pool and exercise frozen D4 fallback.
            from select111 import take
            fallback = [{"valid": False, "score": None, "fingerprint": False} for _ in subset]
            selected, steps = take(fallback, [[0.0] * 3 for _ in subset], "D4", 3,
                                   subset[0]["sampling_seed"], subset[0]["target_id"])
            save(dest / "pipeline_result.json", dict(pools=[dict(
                target=subset[0]["target_id"], candidates=3, reasonable_cifs=0,
                unique_reasonable=0, selected_ids=[subset[i]["row_id"] for i in selected],
                selected_valid=0, selected_unique=0, decisions=steps,
                status="NO_RECONSTRUCTED_CIF")]))
            log.write("Frozen E3 reached the empty fingerprint terminal; frozen D4 fallback evaluated.\n")
        finally:
            sys.argv, sys.path[:] = argv, paths
    result, = read(dest / "pipeline_result.json")["pools"]
    assert set(result["selected_ids"]) == {row["row_id"] for row in subset}, dest
    measured = dest / "pools.json"
    if measured.is_file():
        pool, = read(measured)
        rows = pool["rows"]
        receipt = read(dest / "metric_receipt.json")
        assert receipt["requests"] == 3 and pool["pool_e3"] == result["unique_reasonable"]
    else:
        assert not hashes
        rows = []
        receipt = {"errors": 0}
    return dict(order=order, reasonable=result["reasonable_cifs"], unique=result["unique_reasonable"],
                d4_unique=result["selected_unique"],
                joint_unique=len({row["e3"] for row in rows if row["joint"] and row["valid"]}),
                eform_hit=sum(row["eform_hit"] for row in rows),
                gap_hit=sum(row["gap_hit"] for row in rows), metric_errors=receipt["errors"],
                frozen_empty_terminal=not hashes, path=str(dest.relative_to(ROOT)))


def evaluate_target(item):
    block, index = item
    pool = ROOT / "raw" / f"block-{block}" / f"pool_{index:03d}"
    root = ROOT / "raw/combination-replay" / f"{block}-{index:03d}"
    root.mkdir(parents=True, exist_ok=True)
    complete = root / "summary.json"
    if complete.is_file():
        return read(complete)
    selector = compile(SELECTOR.read_bytes(), str(SELECTOR), "exec")
    endpoints = read(pool / "evaluation/work/endpoint_records.json")
    original = read(pool / "queue.json")
    assert len(original) == len(endpoints) == 6
    assert [row["request_id"] for row in original] == [row["row_id"] for row in endpoints]
    target = endpoints[0]["target_id"]
    methods = choices(original, target)
    service = []
    outcomes = []
    for index, proposal in enumerate(original):
        runtime = read(pool / f"draw-{index:03d}.runtime.json")
        receipt = read(pool / f"draw-{index:03d}/receipt.json")
        assert runtime["returncode"] == 0 and receipt["arm"] == "b3", (pool, index, runtime)
        assert runtime["request"] == receipt["case"] == proposal["request_id"]
        accepted = proposal["status"] == "EOS" and proposal["native_parse"]
        assert bool(receipt.get("skip")) != accepted
        if accepted:
            assert receipt["input_sha256"] == sha256(proposal["slices"].encode()).hexdigest()
        outcomes.append(runtime["outcome"])
        service.append(runtime["end"] - runtime["start"])
    props = {kind: predictions(pool, endpoints, kind) for kind in ("p0", "alignn")}
    outcomes_by_set = {}
    a3 = tuple(methods["A3"])

    def replay(name, order):
        score = evaluate_subset(root, name, order, endpoints, props, selector)
        score["b3_service_s_sum"] = sum(service[i] for i in order)
        return score

    for triple in TRIPLES:
        order = a3 if tuple(sorted(a3)) == triple else triple
        outcomes_by_set[triple] = replay("set-" + "".join(map(str, triple)), order)
    assigned = {}
    for arm, order in methods.items():
        value = outcomes_by_set[tuple(sorted(order))]
        if arm in ("A0", "A2") and value["order"] != order:
            value = replay(f"{arm}-online-order", order)
        assigned[arm] = value
    assigned["A6"] = max(outcomes_by_set.values(), key=lambda v: (
        v["unique"], v["d4_unique"], v["joint_unique"], v["reasonable"],
        -v["b3_service_s_sum"], tuple(-i for i in sorted(v["order"]))))
    uniform = {metric: fmean(score[metric] for score in outcomes_by_set.values())
               for metric in ("reasonable", "unique", "d4_unique", "joint_unique")}
    target_record = dict(target=target, block=block, proposals=6, outcomes=outcomes,
                         service_s=service, selected=assigned, uniform=uniform,
                         combinations=list(outcomes_by_set.values()))
    save(complete, target_record)
    return target_record


def aggregate(targets):
    assert len(targets) == len({t["target"] for t in targets}) == 64
    assert sum(len(t["combinations"]) for t in targets) == 1280
    assert sum(t["proposals"] for t in targets) == 384
    for target in targets:
        assert target["selected"]["A6"]["unique"] >= target["selected"]["A3"]["unique"]
        assert {tuple(sorted(v["order"])) for v in target["combinations"]} == set(TRIPLES)
    metrics = ("reasonable", "unique", "d4_unique", "joint_unique", "eform_hit", "gap_hit", "b3_service_s_sum")
    totals = {arm: {metric: sum(t["selected"][arm][metric] for t in targets) for metric in metrics}
              for arm in ARMS}
    gaps = Counter(t["selected"]["A6"]["unique"] - t["selected"]["A3"]["unique"] for t in targets)
    primary = totals["A3"]["unique"]
    oracle = totals["A6"]["unique"]
    return dict(totals=totals, targets=targets, counts=dict(
        compositions=64, proposals=384, reconstruction_submissions=384, combinations=1280,
        all_invalid_combinations=sum(v["frozen_empty_terminal"] for t in targets for v in t["combinations"]),
        combo_with_metric_diagnostics=sum(v["metric_errors"] > 0 for t in targets for v in t["combinations"]),
        proposal_outcomes=Counter(o for t in targets for o in t["outcomes"])),
        gap_histogram=gaps, relative_oracle_gain_pct=(100 * (oracle - primary) / primary if primary else None),
        slot_use_gain_pp=100 * (oracle - primary) / 192, paired_ordinal_playbacks=sum(
            not Path(t["selected"][a]["path"]).name.startswith("set-") for t in targets for a in ("A0", "A2")),
        uniform_expected={k: sum(t["uniform"][k] for t in targets) for k in targets[0]["uniform"]})


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    assert os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    tasks = [(block, index) for block in "abcdefgh" for index in range(8)]
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        targets = list(executor.map(evaluate_target, tasks))
    report = aggregate(targets)
    save(ROOT / "raw/oracle-audit.json", report)
    print(json.dumps({k: v for k, v in report.items() if k != "targets"}, indent=2))
