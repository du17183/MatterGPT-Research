"""Rotation/inversion/permutation check of the saved CPU student diagnostics."""
import numpy as np
import torch
from ase.data import atomic_numbers
from common358 import C,read,run_frames,write_csv
from force358 import plain,raw_script,bare_input,ase_atoms
from model_pilots360 import equivariance
from surrogate360 import cforce,early_features,radial_features

def main():
    c=plain();m=raw_script()
    split=read(C/"student_split.json")
    holds={key for key in split["test"]}
    units=sorted([(r,x[0]) for r,x in run_frames() if r["case_id"] in holds],key=lambda p:p[0]["n"])
    names=np.asarray([atomic_numbers[z] for z in m.type_names])
    data=[]
    for nm in ("K18","K19"):
        for seed in split["seeds"]:
            f=np.load(C/f"{nm}_student_seed{seed}.npz")
            beta=torch.tensor(f["coeff"],dtype=torch.float64)
            for j in (0,len(units)//2,-1):
                r,x=units[j]
                a=ase_atoms(x)
                def cb(d):
                    typ,p,cell,e=bare_input(d)
                    feat=radial_features(typ,names[np.asarray(d["atom_types"]).reshape(-1)]) if nm=="K18" else early_features(m,typ)
                    E,F,S=cforce(feat,p,e,beta,cell)
                    return dict(total_energy=E.reshape(1,1),forces=F,stress=S.reshape(1,3,3))
                for mode,z in equivariance(c,a,cb):
                    data.append(dict(id=nm,seed=seed,case_id=r["case_id"],stratum=r["stratum"],transformation=mode,**z))
    write_csv(C/"student_equivariance.csv",data)
if __name__=="__main__":main()
