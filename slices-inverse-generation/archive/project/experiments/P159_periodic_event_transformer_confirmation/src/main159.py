"""Authorized H20 dispatch. No CUDA initialization without a live exclusive lease."""
import json, os, sys, subprocess
from collections import Counter
from time import perf_counter,sleep,time
from core159 import ROOT,DATA,MAN,identity,read,save,table,sha
from decoder159 import configured_guard,arm_decode,identities,quality
from training159 import fit_B4,fit_mechanism,profiler
from performance159 import perf


def armset():
    base=identities()
    lock=read(MAN/"frozen_baselines.json")
    assert all(base[a]["sha256"]==lock[a]["sha256"] for a in ("B0","B1","B2","B3"))
    assert "B4" in base
    return base


def run_full(stage,arms,panel,g,wait_for_cpu):
    base=armset()
    scope="P159|quality|independent" if stage=="quality_gpu" else "P159|end_to_end|independent"
    for a in arms:
        begin=time()
        instance=stage+"_"+a
        d=DATA/instance
        d.mkdir()
        rows,timing=arm_decode(a,panel,base[a],g,"cuda",scope)
        table(d/(a+"_timing.csv"),timing)
        save(d/(a+"_outputs.json"),rows)
        save(d/(a+"_receipt.json"),dict(arm=a,device="cuda",requests=len(rows),weight=base[a]["sha256"],terminal=Counter(r["terminal"] for r in rows)))
        gate=time()
        if wait_for_cpu:
            p=subprocess.Popen(["bash","src/gpu_quality_pipeline.sh",instance],cwd=ROOT,start_new_session=True)
            try:
                while p.poll() is None:
                    g.check()
                    sleep(.8)
                if p.returncode:raise RuntimeError("Frozen endpoint evaluation failed")
            except BaseException:
                import signal
                if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
                p.wait(timeout=10)
                raise
            end=time()
            save(d/"pipeline_wall_receipt.json",dict(engine="H20+CPU",start_epoch=begin,decode_end_epoch=gate,end_epoch=end,
                decode_wall_s=gate-begin,evaluation_wall_s=end-gate,actual_end_to_end_wall_s=end-begin,backend_workers=16))


def main():
    lease,task=sys.argv[1:3]
    g=configured_guard(lease)
    assert (MAN/"history_verification.json").is_file()
    if task=="fit":
        if g.lk["host"]!="compute-1":
            raise ValueError("Cumulative wall-time match with historical compute-1 needs same host")
        fit_B4(g)
        fit_mechanism(g,"B5")
        fit_mechanism(g,"BW")
    elif task=="profile":profiler("cuda",g)
    elif task=="performance":perf("cuda",g)
    elif task=="quality":
        run_full("quality_gpu",tuple(armset().keys()),read(MAN/"selected_targets.json"),g,False)
    elif task=="e2e":
        panel=sorted(read(MAN/"selected_targets.json"),key=lambda x:identity("P159 E2E block|"+x["target_id"]))[:64]
        for i in range(4):
            arms=("B4","B3") if i%2 else ("B3","B4")
            run_full(f"e2e_gpu_{i}",arms,panel[i*16:(i+1)*16],g,True)
    else:raise ValueError(task)


if __name__=="__main__":main()
