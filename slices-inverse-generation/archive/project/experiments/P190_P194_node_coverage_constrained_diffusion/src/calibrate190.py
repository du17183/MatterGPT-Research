"""Same-state CPU scoring to separate teacher-forced calibration and free generation."""
import json
from collections import defaultdict
import numpy as np
import torch

from audit190 import DATA,A,P184
from codec184 import read_rows,write_csv
from data189 import seed
from sample189 import model_for


@torch.inference_mode()
def run():
    torch.set_num_threads(2)
    cfg=json.loads((P184/"data/domain.json").read_text())
    x=np.load(P184/"data/graphs.npz")
    rows=list(read_rows())
    group={}
    selected=[]
    for i in sorted(cfg["indices"]["Validation"],key=lambda j:seed("P190 equal snapshot",rows[j]["id"])):
        comp=rows[i]["composition"]
        if comp not in group:
            group[comp]=i
            selected.append(i)
        if len(selected)==128:
            break
    assert len(selected)==len(group)==128
    atoms=torch.as_tensor(x["nodes"][selected],dtype=torch.long)
    event=torch.as_tensor(x["raw"][selected],dtype=torch.long)
    levels=(.25,.5,.9)
    report=[]
    by_request=[]
    for arm,step in (("B1_historical",2000),("M0",24000)):
        model,identity=model_for(arm,step,dev="cpu")
        for noise in levels:
            rng=torch.Generator().manual_seed(seed("P190 equal noise",noise))
            masking=torch.rand(event.shape[:2],generator=rng)<noise
            pred=[]
            truth=[]
            top=[]
            for i in range(0,len(event),16):
                clean=event[i:i+16]
                a=atoms[i:i+16]
                unknown=masking[i:i+16]
                z=torch.where(unknown[...,None],-2,clean)
                h=model(a,z,torch.full((len(a),),noise))
                st,u,v,*gains=model.endpoints(h,a,clean,torch.ones(len(a),dtype=torch.long))
                q=st.softmax(-1)[...,1]
                y=clean[...,0].ge(0)
                yq=unknown&y
                full=(q>.5)&(u.argmax(-1)==clean[...,0])&(v.argmax(-1)==clean[...,1])
                for j,p in enumerate(gains):
                    full&=(p.argmax(-1)-model.spec.bound==clean[...,j+2])
                pred.extend(q[unknown].tolist())
                truth.extend(y[unknown].tolist())
                top.extend(full[yq].tolist())
                for j,s in enumerate(selected[i:i+16]):
                    op=unknown[j]
                    by_request.append(dict(arm=arm,noise=noise,id=rows[s]["id"],composition=rows[s]["composition"],
                       checkpoint=identity,masks=int(op.sum()),actual_positives=int(y[j,op].sum()),
                       pred_prob_sum=float(q[j,op].sum()),brier_sum=float(((q[j,op]-y[j,op].float()).square()).sum()),
                       event_correct=int(full[j,yq[j]].sum())))
            p=np.array(pred); label=np.array(truth,dtype=float)
            assert len(p)==len(label) and len(top)>0
            c=np.clip(p,1e-12,1-1e-12)
            ece=0.
            for b in np.array_split(np.argsort(p),10):
                ece+=len(b)/len(p)*abs(p[b].mean()-label[b].mean())
            report.append(dict(arm=arm,noise=noise,targets=128,slot_predictions=len(p),positive_predictions=len(top),
                       model_mean_positive=float(p.mean()), observed_positive=float(label.mean()), marginal_log_loss=float(np.mean(-label*np.log(c)-(1-label)*np.log1p(-c))),
                       brier=float(np.mean((p-label)**2)),ECE_10equalmass=ece,teacherforced_joint_exact_positive=float(np.mean(top))))
    write_csv(A/"P190_B1_Frozen_Probability_Calibration.csv",report)
    write_csv(A/"P190_B1_Calibration_Per_Structure.csv",by_request)

if __name__=="__main__":
    run()
