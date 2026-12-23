"""Check genuine hidden-state weight modulation and archived external E labels."""
from collections import Counter
from time import perf_counter
import csv
import json

import numpy as np
import torch
from torch import nn

from campaign import AUDIT, CP, E, LABELS, ar, dump, key, read_rows, sha

def diagnostic():
    began=perf_counter()
    torch.manual_seed(22506)
    torch.set_num_threads(2)
    model=ar.load(CP,"cpu")
    labels=np.load(LABELS)
    rows=list(read_rows())
    chosen=sorted(labels["Validation"].tolist(),key=lambda i:key("P225 I06 held",rows[i]["id"]))[:16]
    prop=torch.tensor((labels["y"][chosen]-labels["loc"])/labels["scale"],dtype=torch.float32)
    x=torch.tensor([[ar.BOS]+[ar.rng_vocab[a] for a in rows[i]["atoms"][:1]] for i in chosen])
    activations=[]
    def capture(_,__,out):
        activations.append(out)
    hook=model.ln_f.register_forward_hook(capture)
    with torch.no_grad():
        baseline=model(x,prop=prop,sym=torch.zeros(len(x),7))[0][:,-1].clone()
    hook.remove()
    h=activations[0][:,-1]
    u=nn.Linear(h.shape[1],4,bias=False)
    v=nn.Linear(4,baseline.shape[1],bias=False)
    hyper=nn.Sequential(nn.Linear(2,8),nn.Tanh(),nn.Linear(8,4))
    nn.init.zeros_(v.weight)
    delta=lambda state,c:v(u(state)*(1.+hyper(c)))
    out=baseline+delta(h,prop)
    assert torch.equal(out,baseline)
    out.square().mean().backward()
    assert torch.isfinite(v.weight.grad).all() and v.weight.grad.abs().any()
    with torch.no_grad():
        v.weight.add_(-.1*v.weight.grad)
    out=baseline+delta(h,prop)
    out.square().mean().backward()
    gain_norm=float(hyper[-1].weight.grad.norm())
    assert gain_norm>0
    sensitivity=float((delta(h,prop)-delta(h,prop+.2)).abs().max().detach())
    assert sensitivity>0
    wbm=E/"P76R_bsp_evaluation_and_training"
    label_file=wbm/"manifests/P76R_formation_energy_labels.csv"
    pred_file=wbm/"evaluators/D1D3_ALIGNN.jsonl"
    with label_file.open() as f:
        li=list(csv.DictReader(f))
    with pred_file.open() as f:
        predictions={r["structure_sha"]:r for r in map(json.loads,f)}
    by=Counter()
    e=[]
    for r in li:
        identity=r.get("final_structure_sha256")
        p=predictions.get(identity)
        if not p or r["material"]!=p["material"] or p["prediction_eV_per_atom"] is None:
            continue
        value=r.get("recomputed_eform_eV_atom")
        if not value:
            continue
        by.update([r["cohort"]])
        e.append(float(p["prediction_eV_per_atom"])-float(value))
    dump(AUDIT/"additional_contracts.json",dict(i06=dict(structures=len(chosen), zero_anchor_bitwise=True,
        perturbation_max_abs=sensitivity,gain_gradient_norm=gain_norm,control="fixed hidden state and changed property y",
        real_delta_matrix="W(y)=W+V diag(1+hyper(y)) U",
        auxiliary_params=sum(p.numel() for z in (u,v,hyper) for p in z.parameters())),
        wbm_reference=dict(source_shas={str(p):sha(p) for p in (label_file,pred_file)},
            pairs=len(e), maep=float(np.mean(np.abs(e))) if e else None, cohorts=dict(by),bandgap=False),
        seconds=perf_counter()-began))
if __name__=="__main__":
    diagnostic()
