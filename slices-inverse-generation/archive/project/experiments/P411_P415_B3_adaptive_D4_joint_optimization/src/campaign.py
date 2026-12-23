"""Locked P116 replay, paired physical CPU execution, and separate robustness work."""
from collections import Counter, deque
from math import ceil
from pathlib import Path
from queue import Empty
from time import monotonic, time
import os
import socket

import numpy as np
from p400_common import OUT, EX, key, read, put, sha, table
from run400 import base, cpu_map
from replay_model import historical_costs, replay

P116 = EX / "P116_independent_target_generalization"
P406 = EX / "P401_P406_ordered_fp64_algorithm_refinement"
PHASE = OUT / "P407_evidence_audit_and_protocol"
ARMS = ("native_serial", "native_original")
LOCKED = {
    "data/test/generated.json": "dc65f5f38b231630228e4ea22da3904f6943dfec18a74199b5905c1ca4f870ad",
    "data/test/pools.json": "d1d62aae467329e8257586384bed57dee50a2f9d3ccc3cf5b2ea2f28f264e220",
    "manifests/test_targets.json": "48fbe1395bd3c636b0905db6084618f3e6520f8c79b009c45fb9defb9a8f6643",
}

def prepare():
    for name, digest in LOCKED.items():
        assert sha(P116 / name) == digest, name
    p116_lock = read(P116 / "manifests/experiment_lock.json")
    for model in p116_lock["models"]:
        assert sha(model["path"]) == model["sha256"], model["training_seed"]
    roster = read(P116 / "manifests/test_targets.json")
    targets = []
    for category in "AB":
        ranked = sorted((row for row in roster if row["category"] == category),
                        key=lambda row: key("P407 target v1|" + row["target_id"]))
        assert len(ranked) == 64
        for i, row in enumerate(ranked):
            phase = "pilot" if i < 6 else "formal" if i < 22 else "not_selected"
            targets.append(dict(target=row["target_id"], category=category, phase=phase,
                                rank=i+1, composition=row["composition"], condition=row["target"],
                                gap=row["reference_gap"], system=row["system"],
                                prompt_sha256=row["prompt_sha256"]))
    table(PHASE / "P407_Target_Manifest.csv", targets)
    roster_by_target = {row["target"]: row for row in targets}
    jobs = {"pilot": [], "formal": []}
    raw = read(P116 / "data/test/generated.json")
    pairing = {}
    for row in raw:
        phase = roster_by_target[row["target_id"]]["phase"]
        if phase == "not_selected":
            continue
        pid = (row["target_id"], row["training_seed"], row["draw_index"])
        block = pairing.setdefault(pid, {})
        assert row["policy"] not in block
        block[row["policy"]] = row
        eligible = row["terminal"] == "EOS_FINISHED" and row["readout_status"] == "OK" and bool(row["slices"])
        jobs[phase].append(dict(id=row["record_id"], raw=row["slices"], id_source=row["request_id"],
                                seed=row["reconstruction_seed"], index=0, eligible=eligible,
                                target=row["target_id"], category=roster_by_target[row["target_id"]]["category"],
                                ckpt=row["training_seed"], sampling_seed=row["sampling_seed"],
                                draw=row["draw_index"], decode=row["policy"], terminal=row["terminal"],
                                readout=row["readout_status"], token_ids=row["token_ids"],
                                tokens=row["logical_tokens"], tape_sha=row["tape_sha256"],
                                condition=row["condition"], prompt_sha=row["prompt_sha256"]))
    for block in pairing.values():
        assert set(block) == {"C0", "C2"}
        for name in ("sampling_seed", "tape_sha256", "reconstruction_seed", "prompt_sha256",
                     "condition", "reference_gap", "request_id"):
            assert block["C0"][name] == block["C2"][name], name
    for phase, expected in (("pilot", 576), ("formal", 1536)):
        assert len(jobs[phase]) == expected
        put(OUT / "manifests" / (phase+"_jobs.json"), jobs[phase])
    robust = read(P406 / "manifests/independent.json")
    source = {}
    for p in (P406 / "raw").glob("*/**/native_serial/receipt.json"):
        row = read(p)
        if row["case"] in {job["id"] for job in robust}:
            source[row["case"]] = row
    atoms = sorted(robust, key=lambda row: (row["atoms"], key(row["id"])))
    witnesses = []
    for group, sub in enumerate(np.array_split(np.asarray(atoms, dtype=object), 3)):
        stage = [row for row in sub if source.get(row["id"], {}).get("optimizer")]
        def value(row):
            return sum(x["stage2_wall_s"] for x in source[row["id"]]["optimizer"])
        stage.sort(key=value)
        for speed, rows in zip(("fast", "slow"), np.array_split(np.asarray(stage, dtype=object), 2)):
            pick = sorted(rows, key=lambda row: key("P409 witness|" + row["id"]))[:2]
            assert len(pick) == 2, (group, speed, len(pick))
            witnesses.extend(row | dict(size_tertile=group+1, speed=speed) for row in pick)
    put(OUT / "manifests/robustness_jobs.json", witnesses)
    limit = read(EX / "P396_P400_final_second_contribution_validation/manifests/limit_jobs.json")
    put(OUT / "manifests/boundary_jobs.json", limit)
    print("Prepared", {k:len(v) for k,v in jobs.items()}, "witnesses",len(witnesses), flush=True)

def paired(pool, name, jobs, arms=ARMS, verbose=False):
    """Keep both sides and their CPU affinity paired while other workers run independently."""
    root = OUT / "raw" / name
    root.mkdir()
    workers = list(pool.workers)
    pending = deque(sorted(jobs, key=lambda job: key(job["id"]+name)))
    active = {}
    complete = 0
    start = monotonic()
    load_begin = os.getloadavg()
    total = len(jobs)*len(arms)

    def send(worker, job, variants):
        arm = variants[0]
        dest = root / key(job["id"]) / arm
        dest.mkdir(parents=True)
        worker.send(dict(case_id=job["id"], raw=job["raw"], seed=job["seed"],
                         index=job.get("index", 0), eligible=job["eligible"],
                         arm=arm, folder=str(dest), order=len(arms)-len(variants),
                         staged=False, verbose=verbose, batch_policy="ordered_c"))
        active[worker] = job, variants, dest, monotonic()

    def failed(job, arm, where, reason, began):
        put(where / "receipt.json", dict(case=job["id"],arm=arm,status=reason,optimizer=[],
                                        result={},cif=None,cif_sha=None,wall_s=monotonic()-began))
    while pending or active:
        for worker in workers:
            if pending and worker not in active:
                job = pending.popleft()
                order = tuple(arms) if int(key(job["id"]+name)[0], 16) < 8 else tuple(reversed(arms))
                send(worker, job, order)
        if not active:
            raise RuntimeError("All workers stopped")
        try:
            worker, event = pool.queue.get(timeout=.2)
        except Empty:
            worker = event = None
        lost = [w for w, v in active.items() if monotonic()-v[3] > 94]
        if worker in active and event["event"] == "eof":
            lost.append(worker)
        for w in set(lost):
            job, variants, dest, began = active.pop(w)
            w.terminate()
            workers.remove(w)
            if not (dest / "receipt.json").exists():
                failed(job, variants[0], dest, "WORKER_UNAVAILABLE", began)
            for arm in variants[1:]:
                dest = root/key(job["id"])/arm
                dest.mkdir()
                failed(job, arm, dest, "PAIRED_ARM_NOT_RUN", monotonic())
            complete += len(variants)
        if worker in active and event["event"] == "done":
            job, variants, _, _ = active.pop(worker)
            complete += 1
            if len(variants) > 1:
                send(worker, job, variants[1:])
            if complete % 48 == 0 or complete == total:
                print(name, complete, total, round(monotonic()-start,2), flush=True)
    data=dict(n=complete, wall_s=monotonic()-start, cpu_cores=pool.cores, gpu_h=0,
              load_begin=load_begin, load_end=os.getloadavg(), workers_remaining=len(workers))
    put(root / "batch.json", data)

def results(phase, jobs, arms=ARMS):
    return {job["id"]:{arm:read(OUT/"raw"/phase/key(job["id"])/arm/"receipt.json") for arm in arms}
            for job in jobs if job["eligible"]}

def exact_pair(a, b):
    fields = ("warnflag", "task", "physical_evals", "physical_stop_nfev", "nit",
              "trace_sha", "point_trace_sha", "grad_trace_sha", "objectives_sha",
              "x0_sha", "x_end_sha", "f_end", "gradient_sha", "failed_evaluations",
              "target_sha", "bounds_sha", "physical_scalar_evaluations", "physical_lower_bound", "complete_gradients",
              "complete_gradient_requests", "partial_gradient_requests", "failure")
    trace = len(a["optimizer"]) == len(b["optimizer"]) and all(
        all(x.get(field) == y.get(field) for field in fields) for x,y in zip(a["optimizer"], b["optimizer"]))
    return (a["status"] == b["status"] and a["cif_sha"] == b["cif_sha"]
            and a.get("native_forces") == b.get("native_forces") and trace)

def execute():
    origin=monotonic()
    n=10
    cores=cpu_map(n)
    os.sched_setaffinity(0,{cores[-1]})
    put(OUT/"manifests/resource_start.json",dict(host=socket.gethostname(),cores=cores,
                                                started_unix=time(),load=os.getloadavg(),gpu_h=0))
    print("Starting CPU workers", cores, flush=True)
    with_pool = base.Pool(OUT/"runtime/workers_final",cores[:-1],n)
    try:
        put(OUT/"manifests/resources.json",dict(host=socket.gethostname(),cores=cores,
                                               startup_s=monotonic()-origin,gpu_h=0))
        pilot=read(OUT/"manifests/pilot_jobs.json")
        paired(with_pool,"pilot",[j for j in pilot if j["eligible"]])
        pd=results("pilot",pilot)
        mismatches=[rid for rid, pair in pd.items() if not exact_pair(*(pair[a] for a in ARMS))]
        # Cost definition is frozen before formal timing; historical source cost unaffected by either backend.
        costs=historical_costs(P116)
        trial=replay(pilot,pd,costs,n,0)
        med=float(np.median([row["finish_s"] for row in trial]))
        unit=med/max(1,len({row["target"] for row in pilot}))
        budgets=[float(max(1,ceil(32*unit*ratio))) for ratio in (.5,.75,1.)]
        put(OUT/"manifests/budget_lock.json",dict(status="PASS" if not mismatches else "STOP",
             pilot_request_count=len(pilot), pilot_measured=len(pd), mismatches=mismatches,
             pilot_median_pool_finish_s=med,budgets_s=budgets,
             formula="ceil(32 * median(144 pilot pool completion times) / 12 * factor)"))
        if mismatches:
            print("Pilot numeric/status counterexample",len(mismatches),flush=True)
        else:
            formal=read(OUT/"manifests/formal_jobs.json")
            paired(with_pool,"formal",[j for j in formal if j["eligible"]])
        robust=read(OUT/"manifests/robustness_jobs.json")
        for index in range(1,4):
            paired(with_pool,"repeat"+str(index),robust)
        limit=read(OUT/"manifests/boundary_jobs.json")
        for cap in ("cap","budget3000","hard","budget20000"):
            paired(with_pool,"limit_"+cap,limit,(cap+"_serial",cap+"_original"),True)
    finally:
        with_pool.close()
        put(OUT/"manifests/run_end.json",dict(wall_s=monotonic()-origin,end_unix=time(),gpu_h=0))


if __name__ == "__main__":
    import sys
    {"prepare": prepare, "execute": execute}[sys.argv[1]]()
