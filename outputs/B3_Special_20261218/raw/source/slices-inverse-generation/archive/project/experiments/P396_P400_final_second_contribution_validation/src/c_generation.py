"""Attributable CPU redraw service under the actual frozen C2 model for each block."""
from collections import defaultdict
import hashlib, os
from time import perf_counter,process_time

from p400_common import OUT,EX,key,put,read,sha,table
from generate113 import Scheduler112, SchedulerConfig, load_model, p16, stream
from generate115 import setup
from b2_prompt import ScopedScheduler

FIELDS=("request_id","candidate_id","rng","target_id","draw_index","target_system","condition","sampling_seed",
        "prompt","prompt_sha256","reference_gap","composition","atom_symbols","reconstruction_seed","stage",
        "method","tape_sha256","training_seed")


def main():
    import torch
    assert os.environ["CUDA_VISIBLE_DEVICES"]=="" and not torch.cuda.is_initialized()
    allowed=sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{allowed[-3]})
    torch.set_num_threads(1)
    src=read(OUT/"manifests/c_source_lock.json")
    dst=OUT/"raw/c_redraw_CPU"
    dst.mkdir()
    tapes=defaultdict(dict)
    for x in read(OUT/"manifests/c_redraw_tape.json"):
        row=x["row"]
        tapes[x["cohort"],x["weight"]["training_seed"]][row["record_id"]]=x
    out=[]
    for (cohort,seed),vals in sorted(tapes.items()):
        r=next(iter(vals.values()))
        cp=r["weight"]
        assert sha(cp["path"])==cp["sha256"]
        path=EX/cohort/"manifests/experiment_lock.json"
        assert sha(path)==src[cohort][str(path)]
        lk=read(path)
        if cohort.startswith("P113"):
            cfg=lk["config"]
            home=EX/"P108_b2_grouped_prefix_drift"
            vp=(home/cfg["files"]["vocabulary"]).resolve()
            cd=(home/cfg["files"]["c2"]).resolve()
            assert sha(vp)==cfg["service"]["vocabulary_sha256"]
            assert sha(cd)==cfg["service"]["c2_source_sha256"]
            g=p16.p15.Grammar(read(vp))
            config=SchedulerConfig(**(cfg["service"]|{"checkpoint_sha256":cp["sha256"]}))
            model=load_model(cp,"cpu").base
            factory=Scheduler112
        else:
            model,g,config=setup(lk,cp,"cpu")
            factory=ScopedScheduler
        with torch.inference_mode():
            for rid,x in sorted(vals.items()):
                archived=x["row"]
                spec={k:archived[k] for k in FIELDS}
                assert hashlib.sha256(stream(spec).astype("<f8").tobytes()).hexdigest()==spec["tape_sha256"]
                st=perf_counter()
                cpu=process_time()
                scheduler=factory(model,g,config,"cpu",trace=False)
                scheduler.submit_request(spec)
                while scheduler.waiting or scheduler.active:scheduler.schedule_iteration()
                result=scheduler.collect_metrics()
                x,=result["records"]
                matches=(x["token_ids"]==archived["token_ids"] and x["terminal"]==archived["terminal"] and
                         (x["terminal"]!="EOS_FINISHED" or x["slices"]==archived["slices"]))
                row=dict(id=rid,checkpoint=cp["sha256"],serial_cpu_s=perf_counter()-st,process_cpu_s=process_time()-cpu,
                         terminal=x["terminal"],exact_match=matches, train_seed=seed,cohort=cohort,
                         iterations=len(result["iterations"]),physical_rows=sum(i["physical_rows"] for i in result["iterations"]))
                put(dst/(key(rid)+".json"),dict(receipt=row,generated=x))
                out.append(row)
                if len(out)%10==0:print("CPU redraw exact",sum(y["exact_match"] for y in out),len(out),flush=True)
        del model,g
    table(OUT/"raw/c_redraw_cost.csv",out)
    print("C CPU generation",sum(x["exact_match"] for x in out),len(out),flush=True)


if __name__=="__main__":
    main()
