"""Audit parity and compute the measured static-grid oracle with both cold repeats."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import importlib.util
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent
CORES = (0, 2, 4, 6, 8, 10)
ARMS = ("b6g6", "b6g3", "b6g2", "b6g1", "b3g3", "b3g1")
REPEATS = ("r1", "r2")
BLOCKS = "abcdef"
spec = importlib.util.spec_from_file_location("frozen_sweep_audit", BASE / "innovation2-wave8/src/audit.py")
frozen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)
read = frozen.read


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def inclusive_percentile(values, percentile):
    values = sorted(values)
    if not values:
        return None
    position = (len(values)-1) * percentile
    lower = int(position)
    upper = min(lower+1, len(values)-1)
    return values[lower] + (position-lower) * (values[upper]-values[lower])


def distributions(values):
    return dict(n=len(values), p50=median(values) if values else None,
                p95=inclusive_percentile(values, .95), max=max(values, default=None), sum=sum(values))


def peak(intervals):
    events = sorted((time, delta) for interval in intervals if interval["start"] < interval["end"]
                    for time, delta in ((interval["start"], 1), (interval["end"], -1)))
    current = greatest = 0
    for _, delta in events:
        current += delta
        greatest = max(greatest, current)
    assert current == 0
    return greatest


def inspect(folder, repeat, block, arm, case):
    stats, logical = frozen.digest(folder)
    clock = read(folder / "runtime.json")
    generation = folder.with_name(folder.name+"-generate")
    device = read(generation / "results.json")["device"]
    assert clock["workers"] == 6 and clock["arm"] == "b3" and "4090" in device
    assert len(stats["pools"]) == 8 and all(v["requests"] == 3 and v["end_state"] in frozen.TERMINAL
                                           for v in stats["pools"])
    trace = frozen.optimizer(folder)
    timeline = frozen.progress(folder)
    workers = read(folder / "resident_workers/shared/ready.json")
    jobs, calls = [], []
    queue_records = []
    for pool in sorted(folder.glob("pool_*")):
        index = int(pool.name.split("_")[-1])
        queue = read(pool/"queue.json")
        assert queue == read(generation / f"{pool.name}.json")["requests"]
        queue_records.extend(queue)
        for i, job in enumerate(queue):
            core = CORES[(3*index+i) % 6]
            rt = read(pool / f"draw-{i:03d}.runtime.json")
            assert rt["request"] == job["request_id"] and rt["cpu_core"] == core
            assert job["seed"] == case["weights"] and job["sampling_seed"] == case["seed"] + index
            assert job["reconstruction_seed"] == case["seed"] + index + i
            accepted = job["status"] == "EOS" and job["native_parse"]
            metrics = None
            if accepted:
                assert rt["worker_pid"] == workers["workers"][str(core)], (folder, job["request_id"])
                sub = pool / f"draw-{i:03d}"
                metrics = read(sub / "gfnff_probe.json")
                assert metrics["core"] == [core] and metrics["configured_cap"] == int(arm[-1])
                receipt = read(sub / "receipt.json")
                assert receipt["arm"] == "b3" and receipt["input_sha256"] == sha256(job["slices"].encode()).hexdigest()
                stages = [x for x in receipt["events"] if x["stage"] == "get_inner_p_target"]
                target = sum(x["seconds"] for x in stages)
                for num, call in enumerate(metrics["calls"]):
                    assert metrics["entered"] <= call["ready"] <= call["start"] <= call["end"] <= metrics["exited"]
                    calls.append(dict(call, index=num, request=rt["request"], core=core, pool=pool.name,
                                      q_s=call["start"]-call["ready"], service_s=call["end"]-call["start"]))
            else:
                target = 0.
                assert rt["outcome"] == "GENERATION_FILTER"
            events = metrics["calls"] if metrics else []
            jobs.append(dict(request=rt["request"], pool=pool.name, core=core, outcome=rt["outcome"],
                             start=rt["start"], end=rt["end"], enqueued=rt["enqueue"], service_s=rt["end"]-rt["start"],
                             queue_s=rt["start"]-rt["enqueue"], target_s=target,
                             helper_s=sum(v["end"]-v["start"] for v in events),
                             helper_wait_s=sum(v["start"]-v["ready"] for v in events)))
    b_peak = peak(jobs)
    g_peak = peak(calls)
    assert b_peak <= int(arm[1]) and g_peak <= int(arm[-1]), (folder, b_peak, g_peak)
    terminal = {}
    for v in stats["pools"]:
        terminal[v["pool"]] = v["d4_finished"]
    last_job = max(jobs, key=lambda row: row["end"])
    last_pool = max(terminal, key=terminal.get)
    critical = max((j for j in jobs if j["pool"] == last_pool), key=lambda row: row["end"])
    d4_passes = [read(p/"evaluation_runtime.json").get("d4") for p in folder.glob("pool_*")]
    for call in calls:
        call["d4_dispatch_overlap_s"] = sum(
            max(0., min(call["end"], stage["end"])-max(call["start"], stage["start"]))
            for stage in d4_passes if stage
        ) if call["core"] == 10 else 0.
    samples = [json.loads(line) for line in folder.with_suffix(".telemetry.jsonl").read_text().splitlines()]
    samples = [x for x in samples if clock["start"] <= x["at"] <= clock["end"]]
    available_cores = {str(c) for c in CORES}
    khz = [v for item in samples for k, v in item["core_khz"].items() if k in available_cores and v]
    out = dict(repeat=repeat, block=block, arm=arm, stats=stats, timeline=timeline,
               b3_peak=b_peak, gfn_peak=g_peak, b3_jobs=jobs, gfn_calls=calls,
               gfn_service=distributions([v["service_s"] for v in calls]),
               gfn_wait=distributions([v["q_s"] for v in calls]),
               b3_wall=distributions([j["service_s"] for j in jobs]),
               b3_queue=distributions([j["queue_s"] for j in jobs]),
               samples=len(samples), b3_core_freq_median_ghz=median(khz)/1e6 if khz else None,
               last_b3=last_job, last_pool_critical_b3=critical,
               final_d4_s=max(terminal.values()), clocks=clock)
    return out, logical, trace, queue_records


def primary(all_runs, repetitions):
    def cost(block, arm):
        return sum(all_runs[(r, block, arm)]["stats"]["total_s"] for r in repetitions)

    fixed = {arm: sum(cost(block, arm) for block in BLOCKS) for arm in ARMS}
    best = min(fixed, key=fixed.get)
    blocks = {}
    for block in BLOCKS:
        fastest = min(ARMS, key=lambda arm: cost(block, arm))
        base_t, oracle_t = cost(block, best), cost(block, fastest)
        blocks[block] = dict(recommended=fastest, fixed_s=base_t, oracle_s=oracle_t,
                             gain_pct=100*(base_t/oracle_t-1),
                             per_repetition={r: {arm: all_runs[(r, block, arm)]["stats"]["total_s"]
                                                  for arm in ARMS} for r in repetitions})
    totals_t = sum(v["oracle_s"] for v in blocks.values())
    return dict(best_fixed=best, per_fixed_seconds=fixed, blocks=blocks, oracle_seconds=totals_t,
                oracle_gain_pct=100*(fixed[best]/totals_t-1),
                baseline_b6g6_gain_pct=100*(fixed["b6g6"]/totals_t-1),
                passes_all=all(v["gain_pct"] > 10 for v in blocks.values()))


def cross_selection(runs, train, test):
    learned = primary(runs, (train,))
    fixed = learned["best_fixed"]
    groups = {}
    for b, decision in learned["blocks"].items():
        picked = decision["recommended"]
        base = runs[(test,b,fixed)]["stats"]["total_s"]
        treated = runs[(test,b,picked)]["stats"]["total_s"]
        groups[b] = dict(picked=picked, baseline_s=base, candidate_s=treated, gain_pct=100*(base/treated-1))
    return dict(selection=train, measured=test, best_fixed=fixed, blocks=groups,
                pooled_pct=100*(sum(v["baseline_s"] for v in groups.values()) /
                               sum(v["candidate_s"] for v in groups.values())-1),
                all_above_10=all(v["gain_pct"] > 10 for v in groups.values()))


def summarize_native(runs):
    groups = defaultdict(list)
    pairs = defaultdict(list)
    def key(c):
        return c["request"], c["index"], c["nbf_sha256"]

    for (repeat, block, arm), case in runs.items():
        groups[arm].extend(case["gfn_calls"])
        control = {key(v):v for v in runs.get((repeat,block,"b6g6"), {}).get("gfn_calls", [])}
        for call in case["gfn_calls"]:
            if key(call) in control:
                baseline = control[key(call)]
                assert baseline["core"] == call["core"]
                pairs[arm].append((baseline, call))
    answer = {}
    for arm in ARMS:
        calls = groups[arm]
        matching = pairs[arm]
        samples = [v for (repeat, block, name), v in runs.items() if name == arm]
        if not calls:
            continue
        tail_matching = [(a,b) for a,b in matching if a["service_s"] >= .05]
        answer[arm] = dict(
            helper_service=distributions([v["service_s"] for v in calls]),
            helper_wait=distributions([v["q_s"] for v in calls]),
            run_queue=distributions([v["run_queue_s"] for v in calls]),
            b3_wait=distributions([j["queue_s"] for v in samples for j in v["b3_jobs"]]),
            observed_gfn_peaks=Counter(v["gfn_peak"] for v in samples),
            observed_b3_peaks=Counter(v["b3_peak"] for v in samples),
            matched_calls=len(matching), matched_above_50ms=len(tail_matching),
            matched_above_50ms_service_ratio_median=median(b["service_s"]/a["service_s"]
                                                          for a,b in tail_matching) if tail_matching else None,
            matched_service_sec=sum(b["service_s"] for a,b in matching),
            matched_reference_sec=sum(a["service_s"] for a,b in matching),
            matched_wait_sec=sum(b["q_s"] for a,b in matching),
        )
    return answer


def canonical_proxy(values):
    return {name: None if rows is None else sorted(json.dumps(row, sort_keys=True) for row in rows)
            for name, rows in values.items()}


def main(partial=False):
    cases = {repeat: read(ROOT / "config" / f"{repeat}.json")["cohorts"] for repeat in REPEATS}
    records, parity, baselines = {}, {}, {}
    for b in BLOCKS:
        for r in REPEATS:
            for name in ARMS:
                run = ROOT / "raw" / f"{r}-{b}-{name}"
                if not (run/"runtime.json").is_file():
                    if partial:
                        continue
                    raise FileNotFoundError(run)
                data, logical, steps, queue = inspect(run, r, b, name, cases[r][b])
                if b not in baselines:
                    baselines[b] = logical, steps, queue, data["timeline"]["weights"]
                base, expected_steps, expected_queue, expected_weights = baselines[b]
                checked = frozen.compare(base, logical)
                # Proxy workers publish in completion order. Compare values by content.
                checked["proxy_publication_order"] = checked.get("proxy", False)
                checked["proxy"] = all(
                    canonical_proxy(base[pool]["proxy"]) == canonical_proxy(logical[pool]["proxy"])
                    for pool in base
                )
                checked.update(optimizer_trace=steps == expected_steps,
                               queue_exact=queue == expected_queue,
                               weights=data["timeline"]["weights"] == expected_weights)
                parity[run.name] = checked
                records[(r,b,name)] = data
    native = summarize_native(records)
    full = len(records) == 72
    report = dict(completed=len(records), parity=parity, samples={f"{r}-{b}-{a}":v for (r,b,a),v in records.items()},
                  helper_summary=native)
    if full:
        report["best"] = primary(records, REPEATS)
        report["cross_selection"] = [cross_selection(records, "r1", "r2"),
                                     cross_selection(records, "r2", "r1")]
        report["total_unique_check"] = sum(records[("r1",b,"b6g6")]["stats"]["reasonable_unique"] for b in BLOCKS)
    dest = ROOT / "raw" / ("partial-audit.json" if partial else "sweep-audit.json")
    save(dest, report)
    keys = ("new_requests", "geometry", "proxy", "d4", "optimizer_trace", "queue_exact", "weights")
    mismatches = {name: [key for key in keys if not att.get(key, False)]
                  for name,att in parity.items() if any(not att.get(key, False) for key in keys)}
    print(json.dumps(dict(completed=len(records), parity_mismatches=mismatches,
                          best=report.get("best"), helper_summary=native), indent=2))


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--partial", action="store_true")
    main(parser.parse_args().partial)
