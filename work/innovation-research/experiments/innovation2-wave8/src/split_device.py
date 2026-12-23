"""Move frozen native validation off the GPU process and publish only checked pools."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import select
import subprocess
import sys
from time import perf_counter

from grammar_snapshot import install


class Validator:
    def __init__(self,repo,ref,out):
        self.seq=0
        native=Path(__file__).with_name("native_cpu.py")
        env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="1",
                 OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
        self.log=(out/"validator.log").open("wb")
        self.proc=subprocess.Popen(["taskset","-c","14",sys.executable,"-Bu",str(native),
            str(repo),str(ref),str(out/"validator_ready.json")],env=env,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,text=True)

    def check(self,texts):
        if not texts:
            return []
        self.seq+=1
        self.proc.stdin.write(json.dumps(dict(id=self.seq,texts=texts))+"\n")
        self.proc.stdin.flush()
        if not select.select([self.proc.stdout],[],[],30)[0]:
            raise TimeoutError("Frozen native checker did not return a reply")
        result=json.loads(self.proc.stdout.readline())
        if result["id"]!=self.seq or len(result["flags"])!=len(texts):
            raise RuntimeError("Invalid response from native checker")
        return result["flags"]

    def close(self):
        try:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=3)
            self.proc.stdout.close()
        finally:
            self.log.close()


def main():
    p=ArgumentParser()
    for k in ("repo","ref","roster","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--base-seed",type=int,required=True)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--targets",type=int,required=True)
    p.add_argument("--batch",type=int,default=3)
    p.add_argument("--mode",choices=("bucket8",),default="bucket8")
    p.add_argument("--publish-directly",action="store_true")
    p.add_argument("--sync-native",action="store_true")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    v=Validator(args.repo,args.ref,args.out)
    try:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave5/src"))
        # DeviceLoop uses native() only when finalizing an EOS row. Returning a
        # placeholder is internal; the unpublished row is stamped by the real checker.
        install(args.repo,args.ref,Path(__file__).parents[1]/"config/c2-snapshot.json",lambda _:False)
        from device_graph import Decoder,DeviceLoop,model_env
        import torch

        torch.set_num_threads(1)
        torch.backends.cuda.matmul.fp32_precision="ieee"
        env=model_env(args.repo,args.ref,args.base_seed,incremental=True)
        now=perf_counter()
        ready=args.out/"model_ready.json"
        temp=ready.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(ready=now))+"\n")
        temp.replace(ready)
        dec=Decoder(env)
        dec.base_seed=args.base_seed
        with torch.inference_mode():
            device=DeviceLoop(dec,args.batch)
        roster=json.loads(args.roster.read_bytes())[:args.targets]

        def finalize(j,stats,rows):
            start=perf_counter()
            eos=[row for row in rows if row["status"]=="EOS"]
            valid=v.check([row["slices"] for row in eos])
            for row,flag in zip(eos,valid,strict=True):
                row["native_parse"]=flag
            end=perf_counter()
            stats["native"]=sum(valid)
            stats["native_check_started"]=start
            stats["native_check_finished"]=end
            dest=args.out/f"pool_{j:03d}.json"
            temp=dest.with_suffix(".tmp")
            temp.write_text(json.dumps(dict(metrics=stats,requests=rows),indent=2)+"\n")
            temp.replace(dest)
            return stats

        with ThreadPoolExecutor(max_workers=1) as worker:
            futures=[]
            for i,target in enumerate(roster):
                stats,rows=device.run(target,args.seed+i,args.mode)
                task=worker.submit(finalize,i,stats,rows)
                if args.sync_native:
                    task.result()
                futures.append(task)
            completed=[job.result() for job in futures]
        (args.out/"results.json").write_text(json.dumps(dict(measurements=completed,weights=env[-1],
              device=torch.cuda.get_device_name()),indent=2)+"\n")
    finally:
        v.close()


if __name__=="__main__":
    main()
