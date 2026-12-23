"""Run frozen P96, proxy and D4 modules on one small generated candidate pool."""

import argparse
import difflib
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
EXPERIMENTS = REPO / "archive/project/experiments"
PILOT = next(EXPERIMENTS.glob("P116_*/manifests/pilot_requests.json"))


def phase(number):
    return next(EXPERIMENTS.glob(f"P{number}_*"))


def add_sources(*numbers):
    sys.path[:0] = [str(phase(number) / "src") for number in numbers]


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reconstruct(args):
    phase_dir = phase("443_P445") / "scripts"
    original = (phase_dir / "frozen_physics.py").read_text()
    loop = "    for method in ('serial','original','hard_serial','hard_original'):"
    assert original.count(loop) == 1
    # Keep the original per-candidate implementation and run its B3 arm.
    adapter = original.replace(loop, "    for method in ('original',):")
    adapter = adapter[:adapter.index("    summary=[]")] + "\n\n" + original[original.index("if __name__=='__main__':"):]
    jobs = sorted(
        (row for row in read(args.generation) if row["seed"] == 9301), key=lambda row: row["draw"],
    )[:args.candidates]
    assert len(jobs) == args.candidates and [row["draw"] for row in jobs] == list(range(args.candidates))
    assert len({row["target_id"] for row in jobs}) == len({row["sampling_seed"] for row in jobs}) == 1
    tape = {row["request_id"]: row for row in read(PILOT)}
    work = args.output / "evaluation/work"
    work.mkdir(parents=True)
    worker = args.output / "frozen_native_b3.py"
    worker.write_text(adapter)
    (args.output / "adapter.diff").write_text("".join(difflib.unified_diff(
        original.splitlines(keepends=True), adapter.splitlines(keepends=True),
        fromfile="frozen_physics.py", tofile="local_candidate_pool_p96.py",
    )))
    records = []
    for job in jobs:
        spec = tape[job["request_id"]]
        for name in ("target_id", "sampling_seed", "condition"):
            assert spec[name] == job[name]
        assert spec["tape_sha256"] == job["tape_sha"]
        draw = spec["draw_index"]
        submitted = args.output / f"draw-{draw}.generation.json"
        write(submitted, [job])
        eligible = job["status"] == "EOS" and job["native_parse"]
        if eligible:
            out = args.output / f"draw-{draw}"
            # The historical geometry initializer mutates its process-local force plan.
            subprocess.run(
                [sys.executable, "-B", worker, REPO, args.upstream, submitted, args.model_s, args.model_l, out],
                env=dict(os.environ, PYTHONPATH=str(phase_dir)), check=True, timeout=120,
            )
            raw = read(out / "receipt.json")[0]["result"]
        else:
            raw = {"status": job["status"], "native_pass": False, "cif": None, "wall_s": 0, "diagnostics": {}}
        cif = Path(raw["cif"]) if raw["cif"] else None
        structure = cif.with_suffix(".json") if cif else None
        assert structure is None or structure.is_file()
        geometry = dict(
            valid=raw["status"] == "UNIQUE_CIF", cif=str(cif) if cif else None,
            cif_sha256=sha(cif) if cif else None, structure_json=str(structure) if structure else None,
            structure_sha256=sha(structure) if structure else None,
            status=raw["status"], parsed=bool(cif), native_valid=raw["native_pass"],
            relax_converged=raw["diagnostics"].get("relax_converged"), seconds=raw["wall_s"],
        )
        records.append(dict(spec, row_id=job["request_id"], geometry=geometry,
                            policy="C2", terminal=job["status"], logical_tokens=job["forward"],
                            completion_s=job["wall_s"], generation=job))
    write(work / "endpoint_records.json", records)
    assert any(row["geometry"]["valid"] for row in records)


def p0(args):
    sys.path.insert(0, str(args.upstream / "src"))
    add_sources(97, 111, 110)
    import proxy97
    from property111 import p0 as predict

    # Provide the two names the frozen P0 initializer resolves relative to ROOT.
    root = args.output / "p0-runtime"
    weights = root / "runtime/cache/slices_nequip"
    weights.mkdir(parents=True)
    (weights / args.model_l.name).symlink_to(args.model_l)
    repositories = root / "repositories"
    repositories.mkdir()
    (repositories / "SLICES-v4.0.2").symlink_to(args.upstream, target_is_directory=True)
    proxy97.ROOT = root
    proxy97.init("P0")
    predictions(args.output, "p0", predict)


def alignn(args):
    add_sources(76, 110)
    import alignn_eval
    import properties110

    source = phase(76)
    root = args.output / "alignn-runtime"
    identity = root / source.name / "evaluators"
    identity.mkdir(parents=True)
    for name in ("mp_e_form_alignnn_candidate.zip", "mp_gappbe_alignnn_candidate.zip"):
        (identity / name).symlink_to((args.evaluators / name).resolve(strict=True))
    (identity / "alignn_runtime_identity.json").symlink_to(source / "evaluators/alignn_runtime_identity.json")
    alignn_eval.OUT = identity.parent
    properties110.E = root
    properties110.setup()
    predictions(args.output, "alignn", properties110.job)


def predictions(output, label, predict):
    work = output / "evaluation/work"
    dest = work / label
    dest.mkdir()
    rows = read(work / "endpoint_records.json")
    with (dest / "predictions.jsonl").open("x") as stream:
        for row in rows:
            if row["geometry"]["valid"]:
                start = time.perf_counter()
                result = predict(row["geometry"])
                result["wall_s"] = time.perf_counter() - start
                stream.write(json.dumps(result, allow_nan=False) + "\n")
                print(label, row["row_id"], result.get("P0", (result.get("eform"),result.get("gap"))), flush=True)


def select(args):
    add_sources(111, 38, 65, 28)
    upstream = Path(os.environ["SLICES_UPSTREAM"]).resolve(strict=True)
    sys.path[:0] = [str(path) for path in (
        EXPERIMENTS / "P30_constrained_curriculum/src", REPO / "archive/project/p15_20261122/src",
        upstream / "src", upstream / "MatterGPT/1_train_generate",
    )]
    import metrics111
    from select111 import take

    metrics111.D = args.output.parent
    metrics111.prepare(args.output.name)
    pool, = read(args.output / "pools.json")
    rows = pool["rows"]
    assert len(rows) >= args.select
    assert all(row["P0"] is not None and row["eform"] is not None and row["gap"] is not None
               and row["fingerprint"] for row in rows if row["valid"])
    selected, steps = take(rows, pool["distance"], "D4", args.select, pool["seed"], pool["target_id"])
    write(args.output / "pipeline_result.json", dict(
        target=pool["target_id"], seed=pool["seed"], candidates=len(rows),
        reasonable_cifs=sum(row["valid"] for row in rows), unique_reasonable=pool["pool_e3"],
        selected_ids=[rows[i]["id"] for i in selected], decisions=steps, candidates_with_properties=rows,
    ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(required=True)
    stages = {"reconstruct": reconstruct, "p0": p0, "alignn": alignn, "select": select}
    for name, action in stages.items():
        sub = tasks.add_parser(name)
        sub.add_argument("output", type=lambda value: Path(value).resolve())
        sub.set_defaults(action=action)
        if name in ("reconstruct", "p0"):
            sub.add_argument("--upstream", required=True, type=lambda value: Path(value).resolve(strict=True))
            sub.add_argument("--model-l", required=True, type=lambda value: Path(value).resolve(strict=True))
        if name == "reconstruct":
            sub.add_argument("--model-s", required=True, type=lambda value: Path(value).resolve(strict=True))
            sub.add_argument("--generation", required=True, type=lambda value: Path(value).resolve(strict=True))
            sub.add_argument("--candidates", required=True, type=int, choices=(1, 8))
        if name == "alignn":
            sub.add_argument("--evaluators", required=True, type=Path)
        if name == "select":
            sub.add_argument("--select", required=True, type=int, choices=(1, 3))
    args = parser.parse_args()
    assert os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    args.action(args)


if __name__ == "__main__":
    main()
