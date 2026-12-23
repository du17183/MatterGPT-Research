"""Independent CPU validation of the selected pilot checkpoint and trained auxiliary heads."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import numpy as np
import torch

from p141core import DATA, MAN, SUB, gzip_rows, identity, read, sha, table
from model141 import EventModel, native_dual, preference_logprob, rank_forward, event_forward


def cut(rows,n,scope):
    return sorted(rows,key=lambda r:identity(scope+"|"+r.get("id",r.get("chosen",""))))[:n]


@torch.inference_mode()
def job(task):
    phase,arm,ck,receipt,rows=task
    torch.set_num_threads(1)
    m=native_dual(ck).eval()
    obs=[]
    if phase==142:
        for i in range(0,len(rows),4):
            for u in rows[i:i+4]:
                _,stats=rank_forward(m,[u],"cpu",arm if arm!="FrozenDual" else "T01_MLE")
                obs.append(stats)
    elif phase==143:
        m=EventModel(m,arm if arm!="FrozenDual" else "T02_MLE").eval()
        if receipt:
            p=torch.load(receipt["checkpoint"],map_location="cpu",weights_only=True)
            aux=p["aux"]
            expected={k for k in m.state_dict() if not k.startswith("base.")}
            assert expected==set(aux)
            missing_keys,extras=m.load_state_dict(aux,strict=False)
            assert not extras and all(k.startswith("base.") for k in missing_keys)
        for i in range(0,len(rows),4):
            _,x=event_forward(m,rows[i:i+4],"cpu");obs.append(x)
    else:
        rs=[]
        for i in range(0,len(rows),4):
            c=rows[i:i+4]
            v,l=preference_logprob(m,c,"cpu")
            pos,neg=v.chunk(2)
            np0,nn0=l.chunk(2)
            rs.extend((float(a),float(b),int(z),int(t)) for a,b,z,t in zip(pos,neg,np0,nn0))
        return dict(arm=arm,step=receipt["step"] if receipt else 0,records=len(rows),paired_relative=rs,
                    true_suffix_preference_rate=sum(a/np0>b/nn0 for a,b,np0,nn0 in rs)/len(rs))
    aggregate={}
    for k in {k for r in obs for k in r}:
        valid=[q[k] for q in obs if q.get(k) is not None]
        aggregate[k]=float(np.mean(valid)) if valid else None
    return dict(arm=arm,step=receipt["step"] if receipt else 0,records=len(rows),**aggregate)


def main():
    ck=read(MAN/"baseline_checkpoints.json")["dual"][0]
    a=list(gzip_rows(DATA/"dataset_A_snapshot.jsonl.gz"))
    by={r["id"]:r for r in a}
    rank=[by[q["id"]]|q for q in gzip_rows(DATA/"T01_queries.jsonl.gz") if q["split"] in ("Validation","Calibration")]
    val={r["id"]:r["seq_sha"] for r in gzip_rows(DATA/"dataset_B_events.jsonl.gz") if r["split"] in ("Validation","Calibration")}
    events=cut([r for r in a if val.get(r["id"])==r["seq_sha"]],48,"P143_val")
    pref=cut([r for r in gzip_rows(DATA/"dataset_C_preferences_v2.jsonl.gz") if r["fold"] in ("Validation","Calibration")],64,"P144_val")
    outputs=defaultdict(list)
    tasks=[]
    for phase,rows in ((142,rank),(143,events),(144,pref)):
        root=SUB[phase]
        tasks.append((phase,"FrozenDual",ck,None,rows))
        for file in sorted((root/"training").glob("*/training_receipt.json")):
            cfg=read(file)
            b=cfg["validation_selected"]
            ident=ck|{"sha256":b["checkpoint_sha256"],"path":b["checkpoint"]}
            tasks.append((phase,cfg["arm"],ident,b,rows))
    with ProcessPoolExecutor(max_workers=6) as ex:
        for task,r in zip(tasks,ex.map(job,tasks),strict=True):
            outputs[task[0]].append(r)
            print("validation",task[0],task[1],r["records"],flush=True)
    for n,rows in outputs.items():
        if n==144:
            native=rows[0]["paired_relative"]
            for r in rows:
                p=r.pop("paired_relative")
                d=np.array([(a-b)-(aa-bb) for (a,b,*_),(aa,bb,*_) in zip(p,native,strict=True)])
                r["reference_adjusted_preference_rate"]=float((d>0).mean())
                r["mean_reference_adjusted_logp_margin"]=float(d.mean())
        table(SUB[n]/"Validation_Results.csv",rows)

if __name__=="__main__":main()
