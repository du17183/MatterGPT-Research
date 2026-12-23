"""Evaluate correct and nearby conditions at identical visible prefixes."""
from collections import defaultdict
import os
import numpy as np
import torch
from scipy.stats import spearmanr
from model141 import batch,nll,native_dual
from p146 import *
from train146 import D_ARMS

@torch.inference_mode()
def one(rows,ck,name,step):
    x=native_dual(ck,"cpu").eval()
    res=[]
    for j in range(0,len(rows),8):
        ss=rows[j:j+8]
        a,b,c,d,*_=batch(ss,"cpu")
        views=torch.tensor([[r["prop"],r["mid"],r["far"]] for r in ss],dtype=torch.float32)
        z=x(a.repeat_interleave(3,dim=0),prop=views.flatten(0,1),sym=d.repeat_interleave(3,dim=0))[0]
        val,num=nll(z,b.repeat_interleave(3,dim=0))
        vals=(-val/num).view(-1,3).numpy()
        for r,v in zip(ss,vals,strict=True):
            res.append(dict(model=name,step=step,ck_sha=ck["sha256"],id=r["id"],composition=r["composition"],split=r["split"],support=r["scope"],
              correct=float(v[0]),mid=float(v[1]),far=float(v[2]),mid_dist=r["distance"][1],far_dist=r["distance"][2],
              correct_above_mid=int(v[0]>v[1]),correct_above_far=int(v[0]>v[2]),strict_order=int(v[0]>v[1]>v[2]),
              margin_correct_mid=float(v[0]-v[1]),margin_mid_far=float(v[1]-v[2]),
              spearman=float(spearmanr((0,r["distance"][1],r["distance"][2]),v).statistic) if np.ptp(v)>0 else None))
    return res

def main():
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS",1)))
    ds=rank_data(authentic())
    r=[x for x in ds if x["split"]!="Train"]
    z=one(r,INIT,"T0",0)
    for arm in (*D_ARMS,"C_MLE"):
        for aa in csv_rows(DATA/"training"/arm/"validation.csv"):
            step=int(aa["step"])
            if aa["condition"]!="correct" or aa["fold"]!="validation" or step not in (128,384,512,628,5000):continue
            if step==384 and arm!="T01_MLE_single":continue
            z+=one(r,INIT|{"path":aa["checkpoint"],"sha256":aa["checkpoint_sha256"]},arm,step)
        print(arm,len(z),flush=True)
    t=SEC["D"];table(t/"all_heldout_condition_score_rows.csv",z)
    by=defaultdict(list)
    for q in z:by[q["model"],q["step"],q["split"],q["support"]].append(q)
    stat=[]
    for k,v in sorted(by.items()):
        g=dict(zip(("model","step","split","support"),k))
        g.update(rows=len(v),compositions=len({r["composition"] for r in v}))
        for f in ("correct_above_mid","correct_above_far","strict_order","margin_correct_mid","margin_mid_far","spearman"):
            zz=[x[f] for x in v if x[f] is not None]
            g[f]=float(np.mean(zz)) if zz else None
        stat.append(g)
    table(t/"heldout_ranking_by_scope.csv",stat)
    margins=[]
    for r in ds:
        d=np.diff(r["distance"])
        m=np.clip(.02*d,.005,.08)
        margins.extend(dict(id=r["id"],split=r["split"],support=r["scope"],pair=p,
             distance=v,continuous_margin=w,fixed_margin=.02,clipped=w in (.005,.08)) for p,v,w in zip(("correct_mid","mid_far"),d,m))
    table(t/"margin_support.csv",margins)
if __name__=="__main__":main()
