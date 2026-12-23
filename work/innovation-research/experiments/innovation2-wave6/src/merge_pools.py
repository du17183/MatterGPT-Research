"""Recompute frozen E3 and D4 on both actual generation rounds together."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys


def stage(path):
    by={}
    for d in sorted(path.glob("pool_*")):
        q=json.loads((d/"queue.json").read_bytes())
        keys={x["target_id"] for x in q}
        assert len(keys)==1
        by[keys.pop()]=d
    return by


def merge(dirs,out,seed):
    aggregate=[]
    preds={k:{} for k in ("p0","alignn")}
    work=out/"evaluation/work"
    work.mkdir(parents=True,exist_ok=True)
    for suffix,source in enumerate(dirs):
        base=source/"evaluation/work"
        xy=json.loads((base/"endpoint_records.json").read_bytes())
        for item in xy:
            x=dict(item,sampling_seed=seed,draw_index=len(aggregate))
            aggregate.append(x)
        for k in preds:
            file=base/k/"predictions.jsonl"
            if not file.is_file():
                assert not any(x["geometry"]["valid"] for x in xy)
                continue
            for row in map(json.loads,file.read_text().splitlines()):
                preds[k][row["structure_sha256"]]=row
    assert len({x["row_id"] for x in aggregate})==len(aggregate)
    (work/"endpoint_records.json").write_text(json.dumps(aggregate,ensure_ascii=False)+"\n")
    for k,rows in preds.items():
        where=work/k
        where.mkdir(exist_ok=True)
        (where/"predictions.jsonl").write_text("".join(json.dumps(row)+"\n" for row in rows.values()))
    return aggregate


def main():
    p=ArgumentParser()
    for name in ("repo","reference","roster","pilot","raw","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--arms",nargs="+",default=("uniform","gt","spectrum"))
    a=p.parse_args()
    stages={m:stage(a.raw/f"253-extra-p96-{m}") for m in a.arms}
    pilot=stage(a.pilot)
    targets=json.loads(a.roster.read_bytes())
    assert all(set(s)==set(pilot) for s in stages.values())
    src=a.repo/"experiments/GPU_RECON_4090/source/select_d4.py"
    script=a.reference/".rebuild_local/local-candidate-pool.py"
    up=a.reference/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
    def run(mode,target,i):
        uid=target["structure_group"]
        d=a.out/mode/f"pool_{i:03d}"
        merged=merge((pilot[uid],stages[mode][uid]),d,963253+i)
        env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
        with (d/"merged_d4.log").open("w") as fp:
            subprocess.run([sys.executable,"-B",str(src),str(script),str(up),str(d),"--select","3"],
                           stdout=fp,stderr=subprocess.STDOUT,env=env,check=True,timeout=120)
        value,=json.loads((d/"pipeline_result.json").read_bytes())["pools"]
        detail,=json.loads((d/"pools.json").read_bytes())
        return dict(value,block=target["block"],joint=sum(x["joint"] for x in detail["rows"]),
                    native=sum(x["terminal"]=="EOS" and x["geometry"]["native_valid"] for x in merged))
    plan=[(m,t,i) for m in stages for i,t in enumerate(targets)]
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        raw=list(pool.map(lambda x:run(*x),plan))
    result={m:[a for x,a in zip(plan,raw,strict=True) if x[0]==m] for m in stages}
    for m,rows in result.items():
        for b in set(r["block"] for r in rows):
            assert sum(r["candidates"] for r in rows if r["block"]==b)==6*sum(r["block"]==b for r in rows)
    (a.out/"paired.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    main()
