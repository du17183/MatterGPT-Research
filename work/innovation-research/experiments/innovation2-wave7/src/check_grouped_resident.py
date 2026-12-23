"""Compare resident exact-group engines against a prompt-length bucketing baseline."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

import torch

from grouped_device import Decoder,DeviceLoop,GroupedLoop,model_env

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
from audit_pipeline import generation_identity

MODES=("bucket8","length-bucket","grouped","compacted")


def prefix_length(item):
    return next(j for j,w in enumerate(item[1]["raw"].split()) if w.isdecimal())+2


def groups(items):
    buckets=defaultdict(list)
    for item in items:
        buckets[prefix_length(item)].append(item)
    order=[b[i:i+4] for b in buckets.values() for i in range(0,len(b),4)]
    return sorted(order,key=lambda group:group[0][0])


@torch.inference_mode()
def verify(repo,ref,roster,seed,weights,trials):
    env=model_env(repo,ref,weights,incremental=True)
    dec=Decoder(env)
    dec.base_seed=weights
    pools=json.loads(roster.read_bytes())
    assert len(pools)%4==0
    test=[(i,row,seed+i) for i,row in enumerate(pools)]
    initial=groups(test)
    solo=DeviceLoop(dec,3)
    widths={len(group) for group in initial if len(group)>1}|{1,2,4}
    grouped={k:GroupedLoop(dec,k,3) for k in sorted(widths)}
    engines={"serial":solo}
    engines.update({str(k):engine for k,engine in grouped.items()})
    capture={}
    for mode,engine in engines.items():
        start=perf_counter()
        for cap in (112,222,416):
            engine.compile(cap,8)
        capture[mode]=perf_counter()-start

    def run(mode,items):
        torch.cuda.synchronize()
        begin=perf_counter()
        rows,ready={},{}
        migrations=0
        def publish(index,record,draw):
            nonlocal migrations
            rows[index]=[generation_identity(r) for r in draw]
            ready[index]=perf_counter()-begin
            migrations=max(migrations,record.get("migrations",0))
        if mode=="length-bucket":
            schedule=groups(items)
        elif mode in ("grouped","compacted"):
            schedule=[items[i:i+4] for i in range(0,len(items),4)]
        else:
            schedule=[[item] for item in items]
        for batch in schedule:
            if len(batch)==1:
                index,target,s=batch[0]
                publish(index,*solo.run(target,s,"bucket8"))
            else:
                compact={1:grouped[1],2:grouped[2]} if mode=="compacted" else None
                grouped[len(batch)].grouped(batch,publish,compact=compact)
        torch.cuda.synchronize()
        return dict(wall_s=perf_counter()-begin,ready_s=ready,max_migrations=migrations),rows

    series=[]
    for trial in range(trials):
        items=[(i,row,seed+1000*trial+i) for i,row in enumerate(pools)]
        modes=MODES[trial%3:]+MODES[:trial%3]
        arms,outputs={},{}
        for mode in modes:
            arms[mode],outputs[mode]=run(mode,items)
        a=outputs["bucket8"]
        invariant={k:sum(x==y for i in a for x,y in zip(a[i],v[i],strict=True)) for k,v in outputs.items()}
        series.append(dict(trial=trial,order=modes,arms=arms,exact_matches=invariant))
    return dict(gpu=torch.cuda.get_device_name(),weights=env[-1],capture_s=capture,seed=seed,
        baseline_group_sizes=[len(x) for x in initial],requests_per_arm=len(pools)*3,
        trials=series,median_walls={k:median(trial["arms"][k]["wall_s"] for trial in series) for k in MODES},
        peak_allocated_bytes=torch.cuda.max_memory_allocated())


def main():
    p=ArgumentParser()
    for name in ("repo","ref","roster","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--weights",type=int,required=True)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--trials",type=int,default=4)
    a=p.parse_args()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    data=verify(a.repo,a.ref,a.roster,a.seed,a.weights,a.trials)
    a.out.write_text(json.dumps(data,indent=2)+"\n")


if __name__=="__main__":
    main()
