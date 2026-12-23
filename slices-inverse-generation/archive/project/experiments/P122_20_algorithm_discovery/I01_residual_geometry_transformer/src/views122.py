"""Independent test of equivariance claims and chart sensitivity."""
import json

import numpy as np
import torch
from scipy.linalg import eigvalsh

from data122 import ROOT, Graph, emit, jsonlines, save, translation_residual
from model122 import ARMS, Network, cell_unpack, dataset


def transformed(r, rng, stress):
    f=np.asarray(r["F0"]);y=np.asarray(r["Y"]);h=np.asarray(r["H0"]);hy=np.asarray(r["HY"])
    u=np.eye(3,dtype=int)
    if stress:
        u=np.array([[1,1,0],[0,1,1],[0,0,1]])
    inv=np.rint(np.linalg.inv(u)).astype(int)
    if not np.array_equal(u@inv,np.eye(3,dtype=int)):
        raise ValueError("not a valid basis witness")
    a=rng.random(3)
    f_=(f+a)@inv
    y_=(y+a)@inv
    k=np.floor(f_).astype(int) if stress else np.zeros(f.shape,dtype=int)
    per=rng.permutation(len(f))
    ip=np.argsort(per)
    prospective=Graph.from_edges([r["symbols"][j] for j in per],
        ((int(ip[i]),int(ip[j]),(np.asarray(t)@inv+k[j]-k[i]).tolist()) for i,j,t in r["edges"]))
    chol=lambda h:np.linalg.cholesky(h@h.T)
    rr=r|dict(F0=(f_-k)[per].tolist(),H0=chol(u@h).tolist(),Y=(y_-k)[per].tolist(),HY=chol(u@hy).tolist(),
              symbols=prospective.symbols,edges=prospective.edges)
    return rr,ip,k,u,a


@torch.inference_mode()
def main():
    torch.set_num_threads(1)
    root=ROOT/"data/train_001"
    rows=[r for r in jsonlines(ROOT/"data/aligned.jsonl") if r["fold"]=="test"]
    base=dataset(rows)
    rng=np.random.default_rng(12212)
    summary=[]
    out=[]
    for stress in (False,True):
        meta=[transformed(x,rng,stress) for x in rows]
        d=dataset([t[0] for t in meta])
        for arm in ARMS:
            chk=torch.load(root/(arm+".pt"),map_location="cpu",weights_only=True)
            m=Network(arm,chk["cell_center"]);m.load_state_dict(chk);m.eval()
            pf,ph=m(base);qf,qh=m(d)
            pf=(pf+base["origin"]).double().numpy();qf=(qf+d["origin"]).double().numpy()
            hx=cell_unpack(ph).double().numpy();hy=cell_unpack(qh).double().numpy()
            local=[]
            for j,r in enumerate(rows):
                rr,ip,k,u,a=meta[j];n=len(ip)
                xf=(qf[j,ip]+k)@u-a
                ih=np.linalg.inv(u)@hy[j]
                df=float(np.sqrt(np.mean(translation_residual(xf-pf[j,:n])**2)))
                dg=float(np.sqrt(np.mean(np.log(eigvalsh(ih@ih.T,hx[j]@hx[j].T))**2)))
                row=dict(id=r["id"],arm=arm,stress=stress,frac_view_RMS=df,SPD_view_error=dg)
                local.append(row);out.append(row)
            summary.append(dict(arm=arm,nonorthogonal_stress=stress,n=len(local),
                means={k:float(np.mean([r[k] for r in local])) for k in ("frac_view_RMS","SPD_view_error")},
                max={k:max(r[k] for r in local) for k in ("frac_view_RMS","SPD_view_error")}))
    emit(root/"view_held_out.csv",out)
    save(root/"view_held_out.json",summary)

if __name__=="__main__":
    main()
