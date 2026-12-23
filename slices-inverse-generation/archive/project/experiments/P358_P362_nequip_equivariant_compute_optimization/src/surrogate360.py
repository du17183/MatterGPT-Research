"""Conservative CPU student baselines and measured trajectory trust-region checks."""
from collections import defaultdict
from hashlib import sha256
import json
from time import perf_counter_ns
import numpy as np
import torch
from common358 import C,ROOT,run_frames,timeit,write_csv,put
from force358 import plain,raw_script,bare_input,ase_atoms,native,edges

SEEDS=(35818,35819,35820)
RIDGE=.01

def radial_features(typ,numbers):
    v,i,j=edges(typ)
    r=torch.linalg.vector_norm(v,dim=1)
    n=torch.tensor(numbers,dtype=torch.long)
    ns=torch.bincount(n,minlength=119).to(v.dtype)
    c=torch.linspace(1.,4.5,6,dtype=r.dtype)
    psi=torch.exp(-((r[:,None]-c[None,:])/0.65).square())*(1-r[:,None]/4.5).clamp_min(0).square()
    # Use additive radial and Z-weighted radial blocks. Element coefficients are constant on a graph.
    return torch.cat((ns,psi.sum(0)*.5,(psi*(n[i]+n[j])[:,None]/100).sum(0)*.5))

def early_features(model,typ):
    for name,m in model.model.func.named_children():
        typ=m(typ)
        if name=="layer0_convnet":break
    # The first hidden irrep is scalar; no vector is sent to this scalar student.
    return typ["node_features"][:,:128].sum(0).double()

def cforce(features,pos,strain,coeff,cell):
    e=features@coeff
    f,s=torch.autograd.grad(e,(pos,strain),allow_unused=True)
    if f is None:f=torch.zeros_like(pos)
    if s is None:s=torch.zeros_like(strain)
    return e.detach(),-f.detach(),s.detach()/torch.linalg.det(cell).abs()

def fit(X,y):
    reg=np.sqrt(RIDGE)*np.eye(X.shape[1])
    return np.linalg.lstsq(np.r_[X,reg],np.r_[y,np.zeros(X.shape[1])],rcond=None)[0]

def selected_indices(data):
    groups=defaultdict(list)
    for row,_ in data:
        # No content or energy used in this ordering.
        key=(row["stratum"])
        groups[key].append(row["case_id"])
    train=[];test=[]
    for group,ids in sorted(groups.items()):
        x=sorted(ids,key=lambda v:sha256(("p360/train-split/"+v).encode()).hexdigest())
        n=max(1,len(x)//3)
        test+=x[:n]
        train+=x[n:]
    return train,test

def trajectory(p,calc,reference):
    row,x=p
    out=[]
    for ix in range(2,min(7,len(x))):
        prev,mid,nex=x[ix-2:ix+1]
        d0,d1,d2=[calc.atoms_to_data(ase_atoms(t)) for t in (prev,mid,nex)]
        if any(not torch.equal(d0[key],d1[key]) or not torch.equal(d1[key],d2[key]) for key in ("edge_index","edge_cell_shift","atom_types")):
            out.append(dict(id="K20",case_id=row["case_id"],state=ix,guard="GEOMETRY_OR_ORDER_CHANGED",exact_validations=1,executed=True))
            continue
        truth=[native(reference,d) for d in (d0,d1,d2)]
        e0,e1,e2=[a["total_energy"].item() for a in truth]
        f0,f1,f2=[a["forces"] for a in truth]
        prev_step=d1["pos"]-d0["pos"]
        step=d2["pos"]-d1["pos"]
        prev_norm=prev_step.square().sum()
        if prev_norm<=1e-20:continue
        coef=float((prev_step*step).sum()/prev_norm)
        fhat=f1+coef*(f1-f0)
        scope=float(step.norm())
        cell_delta=float((d2["cell"]-d1["cell"]).abs().max())
        err=float((fhat-f2).abs().max())
        fmax=float(f2.norm(dim=1).max())
        fhatmax=float(fhat.norm(dim=1).max())
        out.append(dict(id="K20",case_id=row["case_id"],state=ix,step_norm=scope,cell_delta_abs=cell_delta,projection_coef=coef,
            candidate_force_max_error=err,constant_force_max_error=float((f1-f2).abs().max()),actual_max_force=fmax,estimated_max_force=fhatmax,
            true_target_change=e2-e1,exact_validations=1,skipped_native_calls_certified=0,executed=True,
            guard="LOCAL_RADIUS" if scope<=.04 and cell_delta<.015 else "OUTSIDE_TRUST_REGION",estimated_raw_fmax_match=(fmax<.2)==(fhatmax<.2)))
    return out

def main():
    calc=plain();ref=calc.model;m=raw_script()
    panel=list(run_frames())
    train,test=selected_indices(panel)
    sha=sha256(("\n".join(sorted(train))+"\n--\n"+"\n".join(sorted(test))).encode()).hexdigest()
    assert not set(train)&set(test)
    by={r["case_id"]:r for r,_ in panel}
    assert not {str(by[k]["e2"]) for k in train}&{str(by[k]["e2"]) for k in test}
    put(C/"student_split.json",json.dumps(dict(train=train,test=test,seeds=SEEDS,split_sha256=sha,objective="ridge energy per atom",ridge=RIDGE,
        group="request/E2 partition, development capture; stage P362 locked set excluded"),indent=2))
    S=[];T={}
    for q in panel:
        r,states=q
        d=calc.atoms_to_data(ase_atoms(states[0]))
        cid=r["case_id"]
        a,basens=timeit(native,ref,d)
        with torch.no_grad():
            X=radial_features(d,states[0]["numbers"]).numpy()
            Y=early_features(m,d).numpy()
        T[cid]=(r,d,X,Y,a,basens)
        S.extend(trajectory(q,calc,ref))
    out=[]
    for seed in SEEDS:
        gen=np.random.default_rng(seed)
        batch=gen.choice(train,len(train),replace=True)
        for k,method in (("K18",lambda d:radial_features(d,numbers)),("K19",lambda d:early_features(m,d))):
            index=2 if k=="K18" else 3
            length=lambda key:len(T[key][1]["pos"])
            X=np.array([T[c][index]/length(c) for c in batch])
            y=np.array([T[c][4]["total_energy"].item()/length(c) for c in batch])
            a=perf_counter_ns();coef=fit(X,y);train_ns=perf_counter_ns()-a
            par=torch.tensor(coef,dtype=torch.float64)
            state_path=C/f"{k}_student_seed{seed}.npz"
            np.savez(state_path,coeff=coef,regularization=RIDGE,seed=seed,training_ids=batch,weights_from_teacher=False)
            for c in test:
                r,d,x,yy,truth,basens=T[c]
                numbers=next(t[0]["numbers"] for rr,t in panel if rr["case_id"]==c)
                def evaluate():
                    typ,p,cell,e=bare_input(d)
                    feats=method(typ)
                    energy,F,stress=cforce(feats,p,e,par,cell)
                    return energy,F,stress
                try:
                    (E,F,Sigma),tm=timeit(evaluate)
                    out.append(dict(id=k,seed=seed,case_id=c,stratum=r["stratum"],phase="development_heldout",train_n=len(train),
                      test_n=len(test),fit_ns=train_ns,baseline_ns=basens,candidate_ns=tm,
                      energy_error_per_atom_eV=abs(E.item()-truth["total_energy"].item())/len(F),
                      force_mae=float((F-truth["forces"]).abs().mean()),force_max=float((F-truth["forces"]).abs().max()),
                      stress_max=float((Sigma-truth["stress"]).abs().max()),checkpoint=state_path.name,used_exact_labels=True,
                      executed=True))
                except Exception as ex:
                    out.append(dict(id=k,seed=seed,case_id=c,stratum=r["stratum"],executed=False,error=repr(ex)))
    write_csv(C/"student_teacher.csv",out)
    write_csv(C/"trust_region_trace.csv",S)
    print("Student",len(out),"trajectory trials",len(S),flush=True)
if __name__=="__main__":main()
