"""Replay the Q critical draw alone or beside the six original first-wave B3 jobs."""
from argparse import ArgumentParser
import ast
import json
import os
from pathlib import Path
from subprocess import Popen
import sys
from time import perf_counter,process_time,sleep

EXP=Path(__file__).resolve().parents[1]
WORKSPACE=EXP.parents[3]
EXPERIMENTS=EXP.parent
ENGINE=EXPERIMENTS/"GPU_RECON_4090"
REF=WORKSPACE/"slices-inverse-generation"
RAW=EXPERIMENTS/"innovation2-r3/raw/cost-q-cost"
CRITICAL="JVASP-119472-2"


def worker(output_box, input_queue, draw, barrier):
    source=ENGINE/"source/p96_worker.py"
    force=REF/"recovery_assets/restored/experiments/P407_P410_final_system_integration_and_thesis_freeze/runtime/nequip"
    upstream=REF/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
    sys.argv=[str(source),str(EXPERIMENTS.parent),str(upstream),str(ENGINE),
              str(next(force.glob("NequIP-OAM-S-*.pth"))),str(next(force.glob("NequIP-OAM-L-*.pth"))),
              str(input_queue),str(output_box/"draw"),"b3",str(draw)]
    measures=[]
    marker=output_box/"ready"
    program=ast.parse(source.read_bytes(),filename=str(source))
    i,=[i for i,node in enumerate(program.body) if isinstance(node,ast.Assign)
        and [ast.unparse(t) for t in node.targets]==["(began, cpu)"]]
    program.body.insert(i,ast.parse("_attach_probe(core)").body[0])

    def attach(core):
        native=core.run_gfnff_helper
        def measure(nbf_text):
            start,cpu=perf_counter(),process_time()
            try:
                return native(nbf_text)
            finally:
                measures.append(dict(start=start,end=perf_counter(),cpu_s=process_time()-cpu))
        core.run_gfnff_helper=measure
        marker.touch()
        timeout=perf_counter()+90
        while not barrier.exists():
            if perf_counter()>timeout:
                raise TimeoutError("Q replay did not release the shared start barrier")
            sleep(.02)

    try:
        exec(compile(ast.fix_missing_locations(program),str(source),"exec"),
             {"__name__":"__main__","__file__":str(source),"_attach_probe":attach})
    finally:
        (output_box/"helper_timing.json").write_text(json.dumps(measures,indent=2)+"\n")


def launch(plates, tag):
    out=EXP/"raw"/f"Q-inner-probe-{tag}"
    out.mkdir()
    barrier=out/"start"
    children=[]
    jobs=[]
    env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="1",
             OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
    for row in plates:
        name=f"{row['pool']}-{row['draw']}"
        box=out/name
        box.mkdir()
        log=(box/"worker.log").open("w")
        queue=RAW/row["pool"]/"queue.json"
        cmd=["taskset","-c",str(row["core"]),sys.executable,"-B",__file__,
             "--worker",str(box),str(queue),str(row["draw"]),str(barrier)]
        children.append((Popen(cmd,env=env,stdout=log,stderr=log),box,log,row))
    try:
        deadline=perf_counter()+75
        while not all((box/"ready").is_file() for _,box,_,_ in children):
            if any(p.poll() is not None for p,_,_,_ in children) or perf_counter()>deadline:
                raise RuntimeError(f"Q probe workers did not reach their barrier: {out}")
            sleep(.02)
        barrier.touch()
        for p,box,_,row in children:
            if p.wait(timeout=90):
                raise RuntimeError(f"Q probe failed: {box}")
            r=json.loads((box/"draw/receipt.json").read_bytes())
            helper=json.loads((box/"helper_timing.json").read_bytes())
            original=json.loads((RAW/row["pool"]/f"draw-{row['draw']:03d}"/"receipt.json").read_bytes())
            fields=("trace_sha","grad_trace_sha","point_trace_sha","physical_scalar_evaluations","final_parameters_sha256")
            trace=lambda values:[{k:x[k] for k in fields if k in x} for x in values]
            assert trace(r["stages"])==trace(original["stages"])
            assert r["result"].get("cif_sha256")==original["result"].get("cif_sha256")
            jobs.append(dict(request=row["request"],core=row["core"],full_s=r["full_wall_s"],
               geometry_target_s=sum(x["seconds"] for x in r["events"] if x["stage"]=="get_inner_p_target"),
               helper_s=sum(x["end"]-x["start"] for x in helper),native_calls=helper))
    finally:
        for p,_,log,_ in children:
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=10)
            log.close()
    (out/"result.json").write_text(json.dumps(jobs,indent=2)+"\n")
    print(tag,next(x for x in jobs if x["request"]==CRITICAL),flush=True)


def main():
    p=ArgumentParser()
    p.add_argument("--worker",nargs=4)
    a=p.parse_args()
    if a.worker:
        out,queue,draw,barrier=a.worker
        worker(Path(out),Path(queue),int(draw),Path(barrier))
        return
    trace=json.loads((RAW/"adaptive_trace.json").read_bytes())
    first=[row for row in trace if row["action"]=="dispatch"][:6]
    solo=[x for x in first if x["request"]==CRITICAL]
    assert len(solo)==1 and len({r["core"] for r in first})==6
    for tag,plates in (("solo1",solo),("parallel1",first),("parallel2",first),("solo2",solo)):
        result=EXP/"raw"/f"Q-inner-probe-{tag}"/"result.json"
        if not result.exists():
            launch(plates,tag)


if __name__=="__main__":
    main()
