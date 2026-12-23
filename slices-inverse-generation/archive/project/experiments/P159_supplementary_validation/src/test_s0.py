"""Real CPU checkpoints and synthetic boundary regressions; no old Final."""
import os
import torch,numpy as np
from core159 import *
from dec import arm_resources,NullGuard
from run import gen,panel,locks
from fit import emissions
from train_codec153 import CodecGPT
from mask30 import Masks,Prefix
from codecs153 import C2,TOKENS,EOS,WINDOW
from encoding159 import advance
assert not os.environ["CUDA_VISIBLE_DEVICES"]
torch.set_num_threads(2)
m=CodecGPT().eval()
h=torch.randn((3,192));u=torch.tensor([19,19,19]);v=torch.tensor([19,20,21]);n=torch.tensor([13,27,45])
z=emissions(m,h,u,v,n,"A0")
z1=emissions(m,h,u+1,v+1,n,"A1")
assert all(torch.equal(x,y) for x,y in zip(z1,emissions(m,h,u,v,n,"A1")))
assert not torch.equal(z[0],emissions(m,h,u+1,v,n,"A0")[0])
p=panel()[0]
rows=[]
meta=read(P159/"manifests/frozen_baselines.json")["B3"]
meta["seed"]=153740
res=arm_resources("event",meta,"cpu")
for variant in ("A0","A1","A2","A3","A4","A5"):
    r,s=gen(res,meta|{"field_mode":variant},variant,p,4,"P159S engineering",NullGuard(),device="cpu")
    for a in r:
        q=advance(Prefix(C2),Masks(C2),a["token_ids"],WINDOW)
        assert q is not None and ((q.phase=="ended")==(a["terminal"]=="EOS_FINISHED"))
    rows.append(dict(field_variant=variant,requests=len(r),tracked_terminal={a["terminal"] for a in r},c2_all=True))
table(ROOT/"S0_historical_and_fairness_audit"/"Ablation_Adapter_CPU_Tests.csv",rows)
save(MAN/"s0_compatibility.json",dict(status="PASS",read_only_cpu_check=True,rows=len(rows),protocol="All observed raw transitions matched C2, independent logits invariant to swapped fields"))
