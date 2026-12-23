import os
from time import perf_counter
import sys
import torch
from core159 import ROOT,MAN,DATA,save,read
from decoder159 import identities,quality,NullGuard

assert os.environ["CUDA_VISIBLE_DEVICES"]==""
torch.set_num_threads(int(os.environ.get("P159_TORCH_THREADS","3")))
if sys.argv[1]=="lock":
    save(MAN/"frozen_baselines.json",identities())
elif sys.argv[1]=="smoke":
    quality(("B1","B3"),"smoke_development","cpu",NullGuard(),small=4)
elif sys.argv[1]=="quality":
    arm=sys.argv[2]
    import socket
    expected_host="compute-2" if arm == "B0" else "compute-1"
    if socket.gethostname().split(".")[0]!=expected_host:
        raise SystemExit(f"{arm} is dispatched separately on {expected_host}")
    quality((arm,),"quality_cpu_"+arm,"cpu",NullGuard())
