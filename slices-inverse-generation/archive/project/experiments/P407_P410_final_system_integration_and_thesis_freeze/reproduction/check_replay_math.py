"""Tiny deterministic test for the service replay and its budget/cost boundary."""
import math
from replay_analysis import replay

jobs = [
    dict(id=f"{decode}:{draw}", decode=decode, target="target", ckpt=9301, sampling_seed=45,
         draw=draw, eligible=draw<2)
    for decode in ("C0","C2") for draw in range(8)
]
raw={r["id"]:{arm:dict(wall_s=cost,cpu_s=cost/2)
              for arm,cost in (("native_serial",2),("native_original",1))}
     for r in jobs if r["eligible"]}
rates={(9301,d):.5 for d in ("C0","C2")}
selectors={("target",9301,d):1 for d in ("C0","C2")}
resources={}
out=replay(jobs,raw,(rates,selectors,{"p0":{"wall_s":768.}}),2,ledger=resources)
assert [r["finish_s"] for r in out]==[8,8,7,7]
assert all(r["generation_gpu_s"]==4 and r["proxy_service_s"]==1 for r in out)
assert ([r["reconstruct_cpu_s"] for r in out]==[2,2,1,1])
assert all(resources[x][0]==("gpu",0.,4.,4.) for x in resources)
print("PASS: replay lane closure, pairing, training-seed selector join, eligibility, and separate CPU/GPU service")
