"""Recompute paired delivery and locate the Q tail using per-request receipts."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import importlib.util
import json
from math import isclose
from pathlib import Path
from statistics import mean, median

EXPERIMENT = Path(__file__).resolve().parents[1]
PREVIOUS = EXPERIMENT.parent / "innovation2-r3"
reference = EXPERIMENT.parent / "innovation2-wave8/src/audit.py"
spec = importlib.util.spec_from_file_location("_frozen_audit", reference)
frozen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)
compare_block = frozen.compare_block

READINESS_PATH = Path("resident_workers/shared/ready.json")
GEOMETRY_STAGES = ("get_inner_p_target", "lbfgsb", "relax")
TOLERANCE = .06


def read(path):
    return json.loads(path.read_bytes())


def geometry(path):
    result = {}
    for clock_path in path.glob("pool_*/draw-*.runtime.json"):
        row = read(clock_path)
        details = clock_path.with_name(clock_path.name.removesuffix(".runtime.json")) / "receipt.json"
        extra = {}
        if details.exists():
            receipt = read(details)
            extra = dict(full_wall_s=receipt["full_wall_s"], process_cpu_s=receipt["python_cpu_s"],
                         stage_s={stage: sum(r["seconds"] for r in receipt["events"] if r["stage"] == stage)
                                  for stage in GEOMETRY_STAGES},
                         b3_evaluations=sum(s["physical_scalar_evaluations"] for s in receipt["stages"]))
        row.update(extra)
        result[row["request"]] = row
    return result


def timeline(path):
    clock = read(path/"runtime.json")
    base, end = clock["start"], clock["end"]
    jobs = list(geometry(path).values())
    completed_at = {p.parent.name:read(p) for p in path.glob("pool_*/evaluation_runtime.json")}
    last_pool, last_eval = max(completed_at.items(), key=lambda item:item[1]["end"])
    first = min(j["enqueue"] for j in jobs)
    starts = [j["start"] for j in jobs if j["outcome"] != "GENERATION_FILTER"]
    last_geometry = max(j["end"] for j in jobs)
    pool_join = max(j["end"] for j in jobs if j["pool"] == last_pool)
    broker = path/READINESS_PATH
    ready = read(broker)["ready"]-base if broker.exists() else None
    last_validations = read(path/"generation_process.json")["end"]-base
    stages = dict(start_to_first_s=first-base, first_to_last_geometry_s=last_geometry-first,
                  last_geometry_to_last_d4_s=end-last_geometry)
    assert isclose(sum(stages.values()),end-base,abs_tol=TOLERANCE)
    final_stages = {stage:dict(start_s=r["start"]-base,
                        active_end_s=r.get("last_proxy_finished",r["end"])-base,
                        wrapper_end_s=r["end"]-base)
                  for stage in ("p0","alignn","d4") if (r:=last_eval.get(stage))}
    final_wait = None
    if final_stages:
        joined=max(pool_join-base, *(final_stages[x]["active_end_s"] for x in ("p0","alignn")))
        final_wait=final_stages["d4"]["start_s"]-joined
    latest=sorted(jobs,key=lambda j:j["end"],reverse=True)[:3]
    return dict(**stages,first_native_checked_pool_s=first-base,first_B3_start_s=min(starts)-base if starts else None,
       geometry_broker_ready_s=ready, generation_process_finished_s=last_validations,
       last_B3_s=last_geometry-base,last_D4_s=end-base,last_pool=last_pool,last_pool_B3_join_s=pool_join-base,
       last_pool_stages=final_stages,last_pool_dispatch_wait_s=final_wait,
       p50_geometry_queue_s=median(j["start"]-j["enqueue"] for j in jobs),
       last_jobs=[dict(request=j["request"], pool=j["pool"],core=j["cpu_core"],
                       start_s=j["start"]-base,end_s=j["end"]-base,
                       service_s=j["end"]-j["start"]) for j in latest])


def savings(arm, baseline):
    keys=("start_to_first_s","first_to_last_geometry_s","last_geometry_to_last_d4_s")
    values={k:baseline[k]-arm[k] for k in keys}
    values["total_s"]=sum(values.values())
    return values


def validate_input(paths, name, case, per_pool):
    cfg=EXPERIMENT/"config"
    roster=read(cfg/f"roster-{name}.json")
    assert len(roster)==12
    for path in paths.values():
        for i,target in enumerate(roster):
            rows=read(path/f"pool_{i:03d}"/"queue.json")
            assert len(rows)==per_pool
            assert all(row["target_id"]==target["structure_group"] and row["seed"]==case["weights"]
                       and row["sampling_seed"]==case["seed"]+i for row in rows)


def collect(phase):
    q=phase=="qdiag"
    config=read(EXPERIMENT/"config"/("q-diagnostic.json" if q else "confirmation.json"))
    blocks={}
    for name,case in config["cohorts"].items():
        paths={arm:EXPERIMENT/"raw"/f"{phase}-{name}-{arm}" for arm in case["order"]}
        if not all((r/"runtime.json").is_file() and (r/"startup_schedule.json").is_file() for r in paths.values()):
            continue
        validate_input(paths,name,case,config["draws_per_target"])
        block=compare_block(paths,"fixed",config["targets_per_block"],config["draws_per_target"], -100 if q else 10)
        stage_paths={name:timeline(path) for name,path in paths.items()}
        block["component_clocks"]=stage_paths
        block["time_saved"]={k:savings(stage_paths["fixed"],v) for k,v in stage_paths.items() if k!="fixed"}
        for arm,path in paths.items():
            selected=0
            for r in path.glob("pool_*/pipeline_result.json"):
                selected+=sum(p["selected_unique"] for p in read(r)["pools"])
            block["arms"][arm]["d4_selected_unique"]=selected
        blocks[name]=block
        print(name, "outputs",block["parity_ok"],"gate" if not q else "complete diagnostic",
              block["passes"],{a:round(s["total_s"],2) for a,s in block["arms"].items()},
              {a:round(x,2) if x is not None else None for a,x in block["changes_pct"].items()})
    status=dict(phase=phase,blocks=blocks,complete=len(blocks)==len(config["cohorts"]),
                passes=len(blocks)==len(config["cohorts"]) and all(x["passes"] for x in blocks.values()))
    if blocks:
        names=next(iter(blocks.values()))["arms"]
        status["totals"]={}
        for arm in names:
            seconds=sum(b["arms"][arm]["total_s"] for b in blocks.values())
            cifs=sum(b["arms"][arm]["reasonable_unique"] for b in blocks.values())
            status["totals"][arm]=dict(seconds=seconds,reasonable_unique=cifs,cifs_min=60*cifs/seconds,
                d4_unique=sum(b["arms"][arm]["d4_selected_unique"] for b in blocks.values()))
        status["effect"]={}
        for arm in names:
            if arm=="fixed":
                continue
            paired=[(b["arms"][arm]["total_s"],b["arms"]["fixed"]["total_s"]) for b in blocks.values()]
            dist=sorted(100*(sum(a for a,_ in res)/sum(b for _,b in res)-1) for res in product(paired,repeat=len(paired)))
            status["effect"][arm]=dict(
                pooled_pct=100*(status["totals"]["fixed"]["cifs_min"]/status["totals"][arm]["cifs_min"]-1),
                block_bootstrap_ci_pct=[dist[int((len(dist)-1)*q)] for q in (.025,.975)],
                mean_timing_s={k:mean(b["time_saved"][arm][k] for b in blocks.values())
                               for k in next(iter(blocks.values()))["time_saved"][arm]})
    if q:
        status["independent_confirmation"]=False
        historical={"cost original":"cost-q-cost", "shared original":"cost-q-shared",
                    "cost repeat 1":"q-replay1-q-cost", "cost repeat 2":"q-replay2-q-cost"}
        qpaths={name:PREVIOUS/"raw"/directory for name,directory in historical.items()}
        if blocks:
            qpaths.update({k:EXPERIMENT/"raw"/f"qdiag-q-{k}" for k in config["cohorts"]["q"]["order"]})
        detail={}
        for name,path in qpaths.items():
            clk=timeline(path)
            jobs=geometry(path)
            qjob=jobs["JVASP-119472-2"]
            detail[name]=dict(clock=clk,heavy_request={k:v for k,v in qjob.items()
                                                       if k not in ("log","enqueue")})
        status["Q_timeline"]=detail
    out=EXPERIMENT/"raw"/f"{phase}-audit.json"
    tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps(status,indent=2)+"\n")
    tmp.replace(out)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("phase",choices=("qdiag","independent"))
    collect(p.parse_args().phase)
