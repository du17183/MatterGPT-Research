"""Dispatch exact geometry jobs using measured graph cost and downstream pool joins."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from math import exp,log
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from staged_bootstrap import main as pipeline


def attributes(row):
    words=row["slices"].split()
    point=next((i for i,w in enumerate(words) if w.isdecimal()),len(words))
    edges=[(int(a),int(b),tag) for a,b,tag in zip(words[point::3],words[point+1::3],words[point+2::3])
           if a.isdecimal() and b.isdecimal()]
    pairs={tuple(sorted((a,b))) for a,b,_ in edges}
    n=max((max(a,b)+1 for a,b,_ in edges),default=1)
    count=max(len(edges),1)
    return (1.,log(count),log(n),len(pairs)/count,sum(a==b for a,b,_ in edges)/count,
            sum(tag=="ooo" for _,_,tag in edges)/count,log(count/n))


def training(raw,out):
    import numpy as np

    samples=defaultdict(list)
    for family in ("336-live-*-*", "353-live-*-*", "354-live-*-*"):
        for arm in sorted(raw.glob(family)):
            if not (arm/"runtime.json").is_file():
                continue
            runs=[]
            for d in sorted(arm.glob("pool_*")):
                queue=json.loads((d/"queue.json").read_bytes())
                for i,row in enumerate(queue):
                    rec=json.loads((d/f"draw-{i:03d}.runtime.json").read_bytes())
                    if rec["outcome"]!="UNIQUE_CIF" or rec.get("worker_sequence",1)<=1:
                        continue
                    runs.append((row,rec["end"]-rec["start"]))
            for row,latency in runs:
                k=(row["request_id"],row["sampling_seed"],row["slices"])
                samples[k].append((row,latency))
    data=[(items[0][0],median(sec for _,sec in items)) for items in samples.values()]
    assert len(data)>50, len(data)
    x=np.asarray([attributes(row) for row,_ in data])
    y=np.log([t for row,t in data])
    ridge=np.diag([0.,2.,2.,2.,2.,2.,2.])
    w=np.linalg.solve(x.T@x+ridge,x.T@y)
    out.write_text(json.dumps(dict(weights=w.tolist(),real_unique_requests=len(data),
        residual_median_relative_abs=float(np.median(np.abs(np.exp(x@w)-np.exp(y))/np.exp(y)))),indent=2)+"\n")


class Dispatch:
    def __init__(self,mode,weights):
        self.mode=mode
        self.weights=weights

    def duration(self,row):
        if not row["native_parse"] or row["status"]!="EOS":
            return 0.15
        if self.mode=="length":
            return len(row["slices"].split())/60
        return exp(sum(a*b for a,b in zip(attributes(row),self.weights,strict=True)))

    def __call__(self,count,pools,running,executor,run):
        for folder,info in pools.items():
            if "scheduling" not in info:
                times=[self.duration(row) for row in info["meta"]["requests"]]
                info["scheduling"]=dict(times=times,waiting=set(range(len(times))),work={})
        for slot in range(count):
            if slot in running:
                continue
            now=perf_counter()
            eligible=[]
            for folder,info in pools.items():
                state=info["scheduling"]
                waiting=state["waiting"]
                if not waiting:
                    continue
                times=state["times"]
                age=now-info["enqueue"]
                for i in waiting:
                    bonus=0.
                    if self.mode=="critical":
                        # Counter the queue tail without deferring a nearly deliverable pool.
                        incomplete=sum(not f.done() for f in state["work"].values())
                        bonus=.09*age+.65/(len(waiting)+incomplete)
                    eligible.append((times[i]+bonus,folder,i))
            if not eligible:
                break
            _,folder,i=max(eligible,key=lambda item:(item[0],-int(item[1].name.rsplit("_",1)[1]),-item[2]))
            info=pools[folder]
            state=info["scheduling"]
            f=executor.submit(run,info["meta"],folder,i,info["enqueue"],slot)
            state["waiting"].remove(i)
            state["work"][i]=f
            info["futures"]=[state["work"][j] for j in sorted(state["work"])]
            running[slot]=f


def main():
    if sys.argv[1]=="train":
        p=ArgumentParser()
        p.add_argument("phase")
        p.add_argument("raw",type=Path)
        p.add_argument("out",type=Path)
        a=p.parse_args()
        training(a.raw,a.out)
        return
    mode,path=sys.argv[1:3]
    if mode not in ("fifo","length","critical"):
        raise ValueError(mode)
    sys.argv=[sys.argv[0],*sys.argv[3:]]
    data=json.loads(Path(path).read_bytes())
    method=None if mode=="fifo" else Dispatch(mode,data["weights"])
    pipeline(method)


if __name__=="__main__":
    main()
