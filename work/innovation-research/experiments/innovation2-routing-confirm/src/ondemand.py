"""Generate a second three-lane batch only if the first batch cannot fill a diverse pool."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
from inspect import getsource, unwrap
import json
from pathlib import Path
import sys
from textwrap import dedent
from time import perf_counter

EXPERIMENTS = Path(__file__).resolve().parents[2]
WAVE = EXPERIMENTS / "innovation2-wave8"
sys.path[:0] = [str(WAVE / "src"), str(EXPERIMENTS / "innovation2-routing-ablation/src")]
from pool_selection import publish, structure
from split_device import Validator, install

SLOTS = 3


def distinct_eligible(rows):
    graphs = set()
    for row in rows:
        if row["native_parse"]:
            graph, components, rank = structure(row["slices"].split())
            if components == 1 and rank == 3:
                graphs.add(graph)
    return len(graphs)


def offset_device(device_type):
    """Keep the frozen loop and use lanes 3–5 of the same seed for replenishment."""
    original = unwrap(device_type.run)
    tree = ast.parse(dedent(getsource(original)))
    run, = tree.body
    run.args.args.append(ast.arg(arg="offset"))
    run.args.defaults.append(ast.Constant(0))
    source = "tapes = np.random.default_rng(seed).random((self.size, 416))"
    tape_index, = [i for i, statement in enumerate(run.body)
                   if ast.unparse(statement) == source]
    run.body[tape_index] = ast.parse(
        "tapes = np.random.default_rng(seed).random((self.size + offset, 416))[offset:]"
    ).body[0]
    scope = dict(original.__globals__)
    exec(compile(ast.fix_missing_locations(tree), original.__code__.co_filename, "exec"), scope)
    return type("OffsetDeviceLoop", (device_type,), {"run": scope["run"]})


def validate(validator, rows):
    start = perf_counter()
    eos = [row for row in rows if row["status"] == "EOS"]
    flags = validator.check([row["slices"] for row in eos])
    for row, flag in zip(eos, flags, strict=True):
        row["native_parse"] = flag
    return start, perf_counter()


def submit_pool(out, index, rows, rounds, checks, initial_unique):
    stats = dict(rounds[0])
    for key in ("wall_s", "capture_s", "launches", "short_blocks", "native_and_result_readback_s"):
        stats[key] = sum(item[key] for item in rounds)
    stats.update(end=rounds[-1]["end"], native_check_started=checks[0][0],
                 native_check_finished=checks[-1][1], proposal_rounds=rounds,
                 initial_eligible_graphs=initial_unique)
    routed = publish(rows, stats, out, index, "ondemand-g1")
    dest = out / f"pool_{index:03d}.json"
    temp = dest.with_suffix(".tmp")
    temp.write_text(json.dumps(dict(metrics=stats, requests=routed), indent=2) + "\n")
    temp.replace(dest)
    return stats


def main():
    parser = argparse.ArgumentParser()
    for name in ("repo", "ref", "roster", "out"):
        parser.add_argument(name, type=Path)
    for name in ("base-seed", "seed", "targets", "batch"):
        parser.add_argument(f"--{name}", required=True, type=int)
    parser.add_argument("--mode", choices=("bucket8",), required=True)
    parser.add_argument("--publish-directly", required=True, action="store_true")
    args = parser.parse_args()
    if args.batch != SLOTS:
        parser.error("On-demand sampling uses three lanes in each round")
    args.out.mkdir(parents=True, exist_ok=False)
    validator = Validator(args.repo, args.ref, args.out)
    try:
        sys.path.insert(0, str(EXPERIMENTS / "innovation2-wave5/src"))
        install(args.repo, args.ref, WAVE / "config/c2-snapshot.json", lambda _: False)
        import torch
        from device_graph import Decoder, DeviceLoop, model_env

        torch.set_num_threads(1)
        torch.backends.cuda.matmul.fp32_precision = "ieee"
        env = model_env(args.repo, args.ref, args.base_seed, incremental=True)
        ready = args.out / "model_ready.json"
        temp = ready.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(ready=perf_counter())) + "\n")
        temp.replace(ready)
        decoder = Decoder(env)
        decoder.base_seed = args.base_seed
        with torch.inference_mode():
            device = offset_device(DeviceLoop)(decoder, SLOTS)
        roster = json.loads(args.roster.read_bytes())[:args.targets]

        def probe(index, stats, rows):
            """Validate and publish immediately when no second decode is needed."""
            check = validate(validator, rows)
            available = distinct_eligible(rows)
            if available == SLOTS:
                return submit_pool(args.out, index, rows, [stats], [check], available), None
            return None, (index, stats, rows, check, available)

        def resolve(future):
            completed, retry = future.result()
            if retry is None:
                return completed
            index, first, rows, check, available = retry
            target = roster[index]
            second, extra = device.run(target, args.seed + index, args.mode, offset=SLOTS)
            for lane, row in enumerate(extra, start=SLOTS):
                row.update(draw=lane, request_id=f"{row['target_id']}-{lane}",
                           reconstruction_seed=row["sampling_seed"] + lane)
            extra_check = validate(validator, extra)
            return submit_pool(args.out, index, rows + extra, [first, second],
                               [check, extra_check], available)

        completed = []
        with ThreadPoolExecutor(max_workers=1) as worker:
            pending = None
            for index, target in enumerate(roster):
                stats, rows = device.run(target, args.seed + index, args.mode)
                # One-pool lookahead overlaps checking with independent GPU work.
                if pending is not None:
                    completed.append(resolve(pending))
                pending = worker.submit(probe, index, stats, rows)
            if pending is not None:
                completed.append(resolve(pending))
        (args.out / "results.json").write_text(json.dumps(
            dict(measurements=completed, weights=env[-1], device=torch.cuda.get_device_name()),
            indent=2,
        ) + "\n")
    finally:
        validator.close()


if __name__ == "__main__":
    main()
