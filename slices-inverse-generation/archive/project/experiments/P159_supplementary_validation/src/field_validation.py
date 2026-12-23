"""Measure per-edge teacher-forced entropy terms using only frozen validation."""
from pathlib import Path
import os
import sys
import numpy as np
import torch
from torch.nn.functional import cross_entropy

from core159 import DATA, ROOT, read, sha, table
from fit import batch, emissions, setup
from prep import corpus
from train_codec153 import CodecGPT

assert not os.environ["CUDA_VISIBLE_DEVICES"]
torch.set_num_threads(2)
dest=ROOT/"S3_event_field_ablation"
_, validation = corpus()
from codecs153 import NATIVE, PAD
result=[]
model_dirs=sorted((DATA/"training").glob("15950*/*"))
with torch.inference_mode():
    for loc in model_dirs:
        p=loc/"weights.json"
        if not p.exists() or loc.name not in ("E2","A1","A2","A3","A4","A5"):
            continue
        q=read(p)["same_exposure"]
        assert sha(q["path"])==q["sha256"]
        model=CodecGPT().eval()
        model.load_state_dict(torch.load(q["path"], map_location="cpu", weights_only=True)["model"],strict=True)
        cfg,_,v=setup(loc.name,[],validation)
        totals=np.zeros(9,dtype=float)
        for i in range(0,len(validation),64):
            x,y,props,system,_,_=batch(cfg,v,np.arange(i,min(i+64,len(validation))),"cpu")
            z,_=model(x,model.encode_condition(props,system))
            f1,f2,f3=y.unbind(-1)
            k=f2!=PAD
            real=[u[k] for u in (f1,f2,f3)]
            a=model.distribution(z[k],NATIVE)
            b,c=emissions(model,z[k],*real,cfg["field_mode"])
            assert all(torch.isfinite(t).all() for t in (a,b,c))
            good=[log.argmax(1)==target for log,target in zip((a,b,c),real,strict=True)]
            ll=[cross_entropy(log,target,reduction="sum").item() for log,target in zip((a,b,c),real,strict=True)]
            totals+=np.asarray([int(k.sum()), *(int(t.sum()) for t in good),int((good[0]&good[1]&good[2]).sum()),*ll,sum(ll)])
        n=int(totals[0])
        result.append(dict(seed=q["seed"],mode=cfg["field_mode"],n_structures=len(validation),n_edges=n,sha256=q["sha256"],
            first_accuracy=totals[1]/n,second_accuracy=totals[2]/n,image_accuracy=totals[3]/n,
            joint_teacher_forced_accuracy=totals[4]/n,first_nll=totals[5]/n,second_nll=totals[6]/n,image_nll=totals[7]/n,
            joint_nll=totals[8]/n))
        print(q["seed"],cfg["field_mode"],totals[4]/n,totals[8]/n,flush=True)
table(dest/"Teacher_Forced_Full_Event_Validation.csv",result)
