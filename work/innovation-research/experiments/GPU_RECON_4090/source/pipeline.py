"""Measure the frozen online flow with a bounded, auditable CPU work queue."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
from time import perf_counter, sleep

p = argparse.ArgumentParser()
p.add_argument("generation", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--roster", type=Path, required=True)
p.add_argument("--pools", type=int, required=True)
p.add_argument("--workers", type=int, default=8)
p.add_argument("--sequential-stages", action="store_true")
p.add_argument("--generation-barrier", action="store_true")
p.add_argument("--pool-limit", type=int)
p.add_argument("--gpu-sampling", action="store_true")
p.add_argument("--arm", default="capture")
p.add_argument("--generate", nargs=argparse.REMAINDER)
a = p.parse_args()
e = Path(__file__).resolve().parents[1]
base = e.parents[3]
ref = base / "slices-inverse-generation"
assert ref.is_dir(), ref
local = ref / ".rebuild_local"
core = ref / "local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
force = next(ref.glob("recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth"))
evals = next(ref.glob("recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators"))
frozen_script = local / "local-candidate-pool.py"
a.out.mkdir(parents=True, exist_ok=False)
source = {row["structure_group"]: row for row in json.loads(a.roster.read_bytes())}
env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
           CUDA_VISIBLE_DEVICES="", MPLCONFIGDIR=str(e / "environment/matplotlib"),
           N14_PRE_RELAX="1", P96_EXTERNAL_FALLBACK="1", SLICES_UPSTREAM=str(core))
cores = [i for i in (0, 2, 4, 6, 8, 10, 12, 14, 16, 17, 18, 19) if i in os.sched_getaffinity(0)]
if len(cores) < a.workers:
    cores = sorted(os.sched_getaffinity(0))[:a.workers]

def stamp(path, record):
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + "\n")

def cmdline(cmd, log, timeout, cpu_env=env):
    tick = perf_counter()
    with log.open("w") as stream:
        try:
            proc = subprocess.run(("/usr/bin/time", "-f", "%U,%S,%M", "-o", str(log.with_suffix(".time")), *cmd),
                                  stdout=stream, stderr=subprocess.STDOUT, env=cpu_env, timeout=timeout)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            code = 124
    now=perf_counter()
    receipt=log.with_suffix(".time")
    figures={}
    if receipt.exists():
        fields=receipt.read_text().splitlines()[-1].split(",")
        if len(fields)==3:
            user,sys,rss=map(float,fields)
            figures=dict(cpu_user_s=user,cpu_sys_s=sys,cpu_rss_kib=rss)
    return dict(start=tick, end=now, returncode=code, log=str(log), **figures)

def rebuild_one(meta, d, idx, enqueue, slot):
    job = meta["requests"][idx]
    output = d / f"draw-{idx:03d}"
    if job["status"] == "EOS" and job["native_parse"]:
        run = cmdline(("taskset", "-c", str(cores[slot]), e / "source/run_p96.sh",
                       d / "queue.json", output, a.arm, str(idx)), d / f"draw-{idx:03d}.log", 180)
    else:
        run = dict(start=perf_counter(), end=perf_counter(), returncode=0, log="")
    raw_path = output / "receipt.json"
    data = json.loads(raw_path.read_bytes()).get("result", {}) if raw_path.exists() else {}
    status = data.get("status", "RECON_PROCESS_FAILURE" if run["returncode"] else "GENERATION_FILTER")
    cif = Path(data["cif"]) if data.get("cif") else None
    doc = cif.with_suffix(".json") if cif else None
    geometry = dict(valid=status == "UNIQUE_CIF", cif=str(cif) if cif else None,
                    cif_sha256=data.get("cif_sha256"), structure_json=str(doc) if doc else None,
                    structure_sha256=hashlib.sha256(doc.read_bytes()).hexdigest() if doc else None,
                    status=status, parsed=bool(cif), native_valid=data.get("native_pass", False),
                    relax_converged=data.get("diagnostics", {}).get("relax_converged"), seconds=data.get("wall_s"))
    target = source[job["target_id"]]
    words = target["raw"].split()
    first_number = next(i for i,x in enumerate(words) if x.isascii() and x.isdecimal())
    first_element = next(i for i,x in enumerate(words[:first_number]) if x[0].isupper() and len(x)<=2)
    row = dict(request_id=job["request_id"], row_id=job["request_id"], target_id=job["target_id"],
               sampling_seed=job["sampling_seed"], composition=job["target_composition"], reference_gap=target["gap"],
               target_system=target["phase"], atom_symbols=words[first_element:first_number], prompt=words[:first_number]+["0"],
               training_seed=job["seed"], draw_index=idx, condition=job["condition"], category="development",
               geometry=geometry, policy="C2", terminal=job["status"], logical_tokens=job["forward"],
               completion_s=run["end"] - meta["metrics"]["start"])
    run.update(request=job["request_id"], pool=d.name, enqueue=enqueue, cpu_core=cores[slot], outcome=status)
    stamp(d / f"draw-{idx:03d}.runtime.json", run)
    return row

def evaluate(d, rows):
    work = d / "evaluation/work"
    work.mkdir(parents=True)
    stamp(work / "endpoint_records.json", rows)
    if not any(row["geometry"]["valid"] for row in rows):
        stamp(d / "evaluation_runtime.json", {"status":"NO_RECONSTRUCTED_CIF","end":perf_counter()})
        return
    commands = {
        "p0": ("bash", "-c", 'source "$1"; shift; exec python -B "$@"', "_", local / "activate-cpu.sh",
               frozen_script, "p0", d, "--upstream", core, "--model-l", force),
        "alignn": (ref / ".venv-alignn/bin/python", "-B", frozen_script, "alignn", d, "--evaluators", evals),
    }
    with ThreadPoolExecutor(max_workers=2) as ev:
        proxies = {label: ev.submit(cmdline, command, d / (label + ".log"), 240) for label,command in commands.items()}
        measured = {label:f.result() for label,f in proxies.items()}
    if any(v["returncode"] for v in measured.values()):
        measured["status"] = "PROPERTY_FAILURE"
    else:
        measured["d4"] = cmdline(("bash","-c",'source "$1"; shift; exec python -B "$@"', "_", local / "activate-cpu.sh",
                                  e / "source/select_d4.py", frozen_script, core, d, "--select", str(min(3,len(rows)))),
                                 d / "d4.log", 240)
        measured["status"] = "DELIVERED" if measured["d4"]["returncode"] == 0 else "D4_FAILURE"
    measured["end"] = perf_counter()
    stamp(d / "evaluation_runtime.json", measured)

started = perf_counter()
generation = None
sampler = None
if a.gpu_sampling:
    with (a.out / "gpu_samples.csv").open("w") as sink:
        sampler=subprocess.Popen(("nvidia-smi","--query-gpu=timestamp,utilization.gpu,memory.used,temperature.gpu,power.draw",
                                  "--format=csv","-lms","250"),stdout=sink,stderr=subprocess.STDOUT)
if a.generate:
    command=list(a.generate)
    credit=a.out/"credits"
    if a.pool_limit is not None:
        assert not (a.sequential_stages or a.generation_barrier)
        credit.mkdir()
        command += ["--credit-dir",str(credit),"--pool-limit",str(a.pool_limit)]
    with (a.out / "generation.log").open("w") as fp:
        generation = subprocess.Popen(("/usr/bin/time","-f","%U,%S,%M","-o",str(a.out/"generation.time"),*command),
                                      stdout=fp, stderr=subprocess.STDOUT,env=dict(env, CUDA_VISIBLE_DEVICES="0"))
    if a.sequential_stages or a.generation_barrier:
        code = generation.wait(timeout=180)
        stamp(a.out / "generation_process.json", dict(start=started, end=perf_counter(), returncode=code))
        if code:
            raise SystemExit(code)

all_pools = {}
running = {}
evals_running = {}
with ThreadPoolExecutor(max_workers=a.workers) as submit, ThreadPoolExecutor(max_workers=1) as evaluate_pool:
    while len(evals_running) < a.pools:
        for path in sorted(a.generation.glob("pool_*.json")):
            d = a.out / path.stem
            if d in all_pools:
                continue
            meta = json.loads(path.read_bytes())
            d.mkdir()
            stamp(d / "queue.json", meta["requests"])
            stamp(d / "generation_runtime.json", meta["metrics"])
            all_pools[d] = dict(meta=meta, enqueue=perf_counter(), cursor=0, futures=[])
        done={d:info for d,info in all_pools.items()
              if len(info["futures"])==len(info["meta"]["requests"]) and all(f.done() for f in info["futures"])}
        if a.pool_limit is not None:
            for d in done:
                (credit/d.name).touch()
        if not a.sequential_stages or len(done)==a.pools:
            for d,info in done.items():
                if d not in evals_running:
                    evals_running[d] = evaluate_pool.submit(evaluate, d, [f.result() for f in info["futures"]])
        running = {slot:f for slot,f in running.items() if not f.done()}
        for slot in range(a.workers):
            if slot in running:
                continue
            for d, info in all_pools.items():
                idx = info["cursor"]
                if idx < len(info["meta"]["requests"]):
                    f = submit.submit(rebuild_one, info["meta"], d, idx, info["enqueue"], slot)
                    info["futures"].append(f)
                    info["cursor"] += 1
                    running[slot] = f
                    break
        if perf_counter() - started > 900 and len(all_pools) < a.pools:
            raise TimeoutError("Waited 900 s for missing GPU pools")
        if generation and generation.poll() is not None and not (a.out / "generation_process.json").exists():
            stamp(a.out / "generation_process.json", dict(start=started, end=perf_counter(), returncode=generation.returncode))
            if generation.returncode:
                raise SystemExit(generation.returncode)
        sleep(.025)
    for f in evals_running.values():
        f.result()
if generation and not (a.out / "generation_process.json").exists():
    stamp(a.out / "generation_process.json", dict(start=started, end=perf_counter(), returncode=generation.wait(timeout=60)))
ended=perf_counter()
if sampler is not None:
    sampler.terminate()
    sampler.wait(timeout=5)
stamp(a.out / "runtime.json", dict(start=started, end=ended, workers=a.workers, pool_count=a.pools,
                                  mode="staged" if a.sequential_stages else "generation_barrier" if a.generation_barrier else "overlap",
                                  pending_pool_cap=a.pool_limit, arm=a.arm))
