"""Budgeted exclusive-H20 resource and identity helpers."""
import os, sys, subprocess, socket, time, json
from core159 import ROOT,MAN,read,save,sha
caps={"S1":18000,"S2":10800,"S3":14400,"S4":3600,"S5":3600,"S6":7200}

def query(*args):
    return subprocess.check_output(["nvidia-smi",*args,"--format=csv,noheader,nounits"],text=True,timeout=8).strip()

def start(idx,name,task):
    assert task in caps and not (ROOT/"STOP_GPU").exists()
    evidence=[]
    for i in range(3):
        g=query("-i",idx,"--query-gpu=index,uuid,name,memory.used,utilization.gpu").split(", ")
        p=query("-i",idx,"--query-compute-apps=gpu_uuid,pid,used_memory")
        evidence.append(dict(epoch=time.time(),gpu=g,procs=p))
        time.sleep(1)
    save(ROOT/"logs"/f"{name}_idle.json",evidence)
    assert len({v["gpu"][1] for v in evidence})==1
    if not all(v["gpu"][2]=="NVIDIA H20" and int(v["gpu"][3])<=64 and int(v["gpu"][4])==0 and not v["procs"] for v in evidence):
        close_gpu("GPU preflight failed: the authorized card is occupied or has the wrong identity", name)
        raise RuntimeError("Requested H20 did not pass the idle-resource gate")
    opened=list(MAN.glob("*_lease.json"))
    receipts=[read(p) for p in MAN.glob("*_receipt_gpu.json")]
    assert len(opened)==len(receipts)
    remaining=16*3600-sum(r["wall_s"] for r in receipts)
    stage_rem=caps[task]-sum(r["wall_s"] for r in receipts if r["task"]==task)
    secs=int(min(remaining,stage_rem))-30
    assert secs>0
    save(MAN/f"{name}_lease.json",dict(host=socket.gethostname().split(".")[0],uuid=evidence[-1]["gpu"][1],index=int(idx),
         idle_resident_pids=[],wall_s=secs,start_epoch=time.time(),declaration=name,task=task))

def end(name,rc):
    r=read(MAN/f"{name}_lease.json")
    release=query("-i",r["uuid"],"--query-compute-apps=gpu_uuid,pid,used_memory")
    save(MAN/f"{name}_receipt_gpu.json",dict(host=r["host"],index=r["index"],uuid=r["uuid"],wall_s=time.time()-r["start_epoch"],
        task=r["task"],exit=int(rc),after=release))

def close_gpu(reason, job):
    stop=ROOT/"STOP_GPU"
    try:
        with stop.open("x") as f:
            json.dump(dict(reason=reason,job=job,epoch=time.time()),f)
    except FileExistsError:
        pass

def guard(path):
    import torch,train141
    assert (MAN/"historical_audit.json").is_file()
    train141.ROOT=ROOT
    class ExclusiveGuard(train141.GpuGuard):
        def check(self, force=False, allow_own=True):
            try:
                super().check(force, allow_own)
            except (AssertionError, subprocess.SubprocessError) as exc:
                close_gpu(f"GPU resource validation failed: {exc}", self.phase)
                raise
            except RuntimeError as exc:
                if "External GPU job" in str(exc):
                    close_gpu(str(exc), self.phase)
                raise
    g=ExclusiveGuard(path,allow_own=False)
    assert str(torch.cuda.get_device_properties(0).uuid) in (g.uuid,g.uuid.removeprefix("GPU-"))
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    return g

if __name__=="__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
