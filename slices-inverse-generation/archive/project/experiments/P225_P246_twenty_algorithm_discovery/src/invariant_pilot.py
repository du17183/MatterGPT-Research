"""Matched-training pilot for periodic graph invariant supervision."""
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import campaign as run
from campaign import (AUDIT, CP, LABELS, Predictor, SEED, ar, check_locks, dump,
    features, key, load, read_rows, sha, tensors, write_csv)
from screen import graph_invariants

D=run.DATA/"i16"
ARMS=("I16_null","I16")

def supervision(row):
    edges=tuple((u,v,tuple(t)) for u,v,t in row["raw_edges"])
    n_atoms=len(row["atoms"])
    edge_count,components,lattice_groups,degree,multiplicities=graph_invariants(n_atoms,edges)
    value=[np.log1p(edge_count),components,max(q[0] for q in lattice_groups),
           np.log1p(max(multiplicities,default=0)),np.mean(degree),np.mean(np.asarray(degree)>=6)]
    return n_atoms+3*(edge_count//2),value

def train():
    check_locks()
    torch.set_num_threads(4)
    started=perf_counter()
    schedule=load(AUDIT/"training_schedule.json")
    used=sorted({i for batch in schedule["updates"] for i in batch})
    validation=schedule["val"]
    labels=np.load(LABELS)
    prop=torch.tensor((labels["y"]-labels["loc"])/labels["scale"],dtype=torch.float32)
    tokens,lengths=ar.token_data()
    rows=list(read_rows())
    sup={i:supervision(rows[i]) for i in set(used)|set(validation)}
    xp=np.array([sup[i][1] for i in used])
    mu,sigma=xp.mean(0),xp.std(0)
    standard=lambda i: (np.asarray(sup[i][1])-mu)/np.maximum(.05,sigma)
    bins=defaultdict(list)
    for i in used:
        bins[int(lengths[i])//24].append(i)
    shuffled={}
    for j,g in bins.items():
        perm=sorted(g,key=lambda i:key("I16 null condition",i))
        shuffled.update(zip(perm,perm[1:]+perm[:1],strict=True))
    changed=sum(a!=b for a,b in shuffled.items())
    D.mkdir()
    dest=D/"training"
    dest.mkdir()
    receipts={}
    for arm in ARMS:
        begin=perf_counter()
        torch.manual_seed(SEED)
        model=Predictor(arm,ar.load(CP,"cpu")).train()
        aux=nn.Linear(ar.CONFIG["n_embd"],6)
        activations=[]
        def tap(_,__ ,out):
            activations.append(out)
        hook=model.base.ln_f.register_forward_hook(tap)
        opt=torch.optim.AdamW([*model.parameters(),*aux.parameters()],lr=2e-4)
        measures=[]
        for step,batch in enumerate(schedule["updates"],1):
            x,y,q=tensors(batch,tokens,lengths,prop)
            logits=model(x,q)
            hidden,=activations
            activations.clear()
            positions=torch.tensor([sup[i][0] for i in batch])
            target_ids=[shuffled[i] for i in batch] if arm=="I16_null" else batch
            y_aux=torch.from_numpy(np.array([standard(i) for i in target_ids],dtype=np.float32))
            loss_main=F.cross_entropy(logits.transpose(1,2),y)
            loss_aux=F.mse_loss(aux(hidden[torch.arange(len(batch)),positions]),y_aux)
            los=loss_main+.1*loss_aux
            opt.zero_grad(set_to_none=True)
            los.backward()
            norm=torch.nn.utils.clip_grad_norm_([*model.parameters(),*aux.parameters()],1.)
            assert torch.isfinite(norm)
            opt.step()
            measures.append(dict(step=step,AR_NLL=float(loss_main.detach()),aux_MSE=float(loss_aux.detach())))
        model.eval()
        with torch.inference_mode():
            ar_loss=[]
            aux_loss=[]
            for batch in np.array_split(np.array(validation),12):
                x,y,q=tensors(batch.tolist(),tokens,lengths,prop)
                logits=model(x,q)
                hidden,=activations
                activations.clear()
                pred=aux(hidden[torch.arange(len(batch)),[sup[i][0] for i in batch]])
                aux_loss.append(float(F.mse_loss(pred,torch.tensor(np.array([standard(i) for i in batch]),dtype=torch.float32))))
                ar_loss.append(float(F.cross_entropy(logits.transpose(1,2),y)))
        hook.remove()
        torch.save(aux.state_dict(),dest/f"{arm}_aux.pt")
        torch.save(model.state_dict(),dest/f"{arm}.pt")
        write_csv(dest/f"{arm}_learning.csv",measures)
        receipts[arm]=dict(checkpoint_sha=sha(dest/f"{arm}.pt"),aux_sha=sha(dest/f"{arm}_aux.pt"),
            steps=len(schedule["updates"]),training_tokens=schedule["tokens"],seconds=perf_counter()-begin,
            params=sum(p.numel() for p in model.parameters())+sum(p.numel() for p in aux.parameters()),
            validation_nll_batch_mean=float(np.mean(ar_loss)),
            validation_invariant_mse=float(np.mean(aux_loss)))
    dump(dest/"receipt.json",dict(arms=receipts,device="CPU",random_control_changed=changed,
         distinct_train_rows=len(used),training_seconds=perf_counter()-started,threads=torch.get_num_threads()))

def generate():
    check_locks()
    torch.set_num_threads(4)
    run.DATA=D
    run.ARMS=ARMS
    for a in ARMS:
        run.generate(a,load(AUDIT/"Discovery_panel.json"))
    run.combine()

if __name__=="__main__":
    {"train":train,"generate":generate}[sys.argv[1]]()
