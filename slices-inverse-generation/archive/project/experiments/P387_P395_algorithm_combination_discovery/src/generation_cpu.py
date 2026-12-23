"""Measure attributable serial CPU generation on the frozen P113 request/tape schedule."""
import json, os
from time import perf_counter, process_time

from combo387 import OUT, P113, put, read, sha, table
from generate113 import Scheduler112, SchedulerConfig, load_model, p16, stream

FIELDS=("request_id","candidate_id","rng","target_id","draw_index","target_system","condition","sampling_seed",
        "prompt","prompt_sha256","reference_gap","composition","atom_symbols","reconstruction_seed","stage",
        "method","tape_sha256")


def main():
    import torch, hashlib
    assert not torch.cuda.is_initialized()
    allowed=sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{allowed[-3]})
    torch.set_num_threads(1)
    lock=read(P113/"manifests/experiment_lock.json")
    entry=next(x for x in lock["models"] if (x["method"],x["training_seed"])==("MLE",9301))
    cfg=lock["config"]
    home=P113.parent/"P108_b2_grouped_prefix_drift"
    v=(home/cfg["files"]["vocabulary"]).resolve()
    c=(home/cfg["files"]["c2"]).resolve()
    assert sha(v)==cfg["service"]["vocabulary_sha256"]
    assert sha(c)==cfg["service"]["c2_source_sha256"]
    g=p16.p15.Grammar(read(v))
    config=SchedulerConfig(**(cfg["service"]|{"checkpoint_sha256":entry["sha256"]}))
    model=load_model(entry,"cpu").base
    plan=read(OUT/"manifests/panel.json")
    folder=OUT/"raw"/"generation_cpu"
    folder.mkdir()
    rows=[]
    with torch.inference_mode():
        for group in plan.values():
            for archived in group:
                spec={k:archived[k] for k in FIELDS}
                assert hashlib.sha256(stream(spec).astype("<f8").tobytes()).hexdigest()==spec["tape_sha256"]
                t=perf_counter()
                cpu0=process_time()
                scheduler=Scheduler112(model,g,config,"cpu",trace=False)
                scheduler.submit_request(spec)
                while scheduler.waiting or scheduler.active:
                    scheduler.schedule_iteration()
                result=scheduler.collect_metrics()
                x,=result["records"]
                matches=(x["token_ids"]==archived["token_ids"] and x["terminal"]==archived["terminal"]
                         and (x["terminal"]!="EOS_FINISHED" or x["slices"]==archived["slices"]))
                evidence=dict(id=archived["record_id"],target=archived["target_id"],draw=archived["draw_index"],
                    terminal=x["terminal"],sha_match=matches,seconds=perf_counter()-t,cpu_s=process_time()-cpu0,
                    physical_rows=sum(i["physical_rows"] for i in result["iterations"]),
                    original_token_length=archived["logical_tokens"],cpu_token_length=x["logical_tokens"])
                put(folder/f"{len(rows):03d}.json",dict(receipt=evidence,cpu=x,expected_id=archived["record_id"]))
                rows.append(evidence)
                if len(rows)%12==0:print("matched",sum(y["sha_match"] for y in rows),len(rows),flush=True)
    table(OUT/"raw"/"generation_cpu_cost.csv",rows)
    put(OUT/"raw"/"generation_cpu_status.json",dict(n=len(rows),matched=sum(q["sha_match"] for q in rows),gpu_h=0))
    assert not torch.cuda.is_initialized()


if __name__=="__main__":
    main()
