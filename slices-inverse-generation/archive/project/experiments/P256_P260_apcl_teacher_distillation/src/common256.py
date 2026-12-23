"""Common frozen inputs and disjoint public target panels."""
from pathlib import Path
import csv
import json
import numpy as np
import torch
import campaign
from campaign import ar, CP, LABELS, key, sha, dump, read_rows, write_csv, tensors, replay, Masks, Prefix, C2, TOKENS, WINDOW, composition

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
P225=EXP/"P225_P246_twenty_algorithm_discovery"
P255=EXP/"P251_P255_eaml_gco_discovery"
A=ROOT/"P256_i13_failure_attribution"
B=ROOT/"P257_apcl_implementation"
C=ROOT/"P258_apcl_training_generation"
K=ROOT/"P259_best_of_k_teacher_distillation"
D=ROOT/"data"
FINAL=ROOT/"P260_final_decision"
AP=D/"apcl"
KD=D/"teacher"

def load(p):
    return json.loads(p.read_text())

def csv_rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def lock():
    assert sha(ROOT/"prereg.md")== (ROOT/"prereg.sha256").read_text().split()[0]
    campaign.check_locks()

def start(threads=4):
    torch.set_num_threads(threads)
    assert not torch.cuda.is_initialized()

def conditions():
    lab=np.load(LABELS)
    return lab,torch.tensor((lab["y"]-lab["loc"])/lab["scale"],dtype=torch.float32)

def panel(salt,exclude=()):
    label,_=conditions()
    x=label["y"]
    train=x[label["Train"]]
    candidates=csv_rows(P225/"P225_shared_audit/Discovery_manifest.csv")
    known=load(P225/"P225_shared_audit/Discovery_panel.json")+load(
        P255/"P252_eaml_training/P252_new_generation_targets.json")+list(exclude)
    known_ids={r["id"] for r in known}
    comps={r["reduced_composition_identity"] for r in candidates if r["material_id"] in known_ids}
    values={tuple(np.round([r["e"],r["b"]],9)) for r in known}
    needed={True:6,False:6}
    lo,hi=np.quantile(train,[.01,.99],axis=0)
    result=[]
    for r in sorted(candidates,key=lambda x:key(salt,x["material_id"])):
        i=int(r["index"])
        y=x[i]; tag=bool(y[1]>.2)
        z=tuple(np.round(y,9)); comp=r["reduced_composition_identity"]
        if comp in comps or z in values or not needed[tag] or not ((y>=lo)&(y<=hi)).all():
            continue
        support=int(((abs(train-y)<=np.array([.35,.50])).all(-1)).sum())
        if support<8:
            continue
        needed[tag]-=1
        comps.add(comp); values.add(z)
        result.append(dict(id=r["material_id"],i=i,comp=comp,e=float(y[0]),b=float(y[1]),
           cond=((y-label["loc"])/label["scale"]).tolist(),support=support))
        if len(result)==12:
            break
    assert len(result)==12
    return result

def model_logits(net,x,p):
    return net(x,prop=p,sym=p.new_zeros((len(p),7)))[0]

def lm(trainset,arm,device="cpu"):
    m=campaign.Predictor(arm,ar.load(CP,device))
    receipt=load(trainset/"receipt.json")
    p=trainset/f"{arm}.pt"
    assert sha(p)==receipt["arms"][arm]["checkpoint_sha"]
    m.load_state_dict(torch.load(p,map_location=device,weights_only=True),strict=True)
    return m.base.eval()
