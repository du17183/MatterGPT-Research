"""Matched archive entry, warm paired timings for native and edge VJP."""
from random import Random
from statistics import median
from time import perf_counter_ns
import torch
from common358 import C,run_frames,write_csv
from force358 import plain,native,ase_atoms,bare_input,edges,error

def fused_pullback(frozen,d,preserve):
    if preserve:
        ctx,p,c,eps=bare_input(d)
        v,_,_=edges(ctx)
        g=frozen(d|{"edge_vectors":v.detach().requires_grad_()})
        q=g["edge_forces"]
        f,s=torch.autograd.grad(v,(p,eps),grad_outputs=q)
        return dict(total_energy=g["total_energy"].detach(),forces=-f.detach(),
                    stress=s.detach().view(1,3,3)/torch.linalg.det(c).abs())
    v,i,j=edges(d)
    g=frozen(d|{"edge_vectors":v.requires_grad_()})
    q=g["edge_forces"]
    f=torch.zeros_like(d["pos"]).index_add_(0,i,q)-torch.zeros_like(d["pos"]).index_add_(0,j,q)
    t=(v[:,:,None]*q[:,None,:]).sum(0)
    return dict(total_energy=g["total_energy"].detach(),forces=f.detach(),
                stress=((t+t.T)*.5/torch.linalg.det(d["cell"].view(3,3)).abs()).detach().view(1,3,3))

def main():
    calc=plain()
    model=calc.model
    rng=Random(358362)
    data=[]
    for r,frames in run_frames():
        for k in sorted({0,len(frames)-1}):
            d=calc.atoms_to_data(ase_atoms(frames[k]))
            ops={"native":lambda:native(model,d),"closed_form":lambda:fused_pullback(model,d,False),
                 "original_pullback":lambda:fused_pullback(model,d,True)}
            out={mode:f() for mode,f in ops.items()}
            times={k:[] for k in ops}
            for _ in range(5):
                modes=list(ops);rng.shuffle(modes)
                for mode in modes:
                    s=perf_counter_ns();ans=ops[mode]();times[mode].append(perf_counter_ns()-s)
            for mode in ("closed_form","original_pullback"):
                data.append(dict(id="K11",case_id=r["case_id"],stratum=r["stratum"],state=k,variant=mode,operated=True,
                     same_frozen_runtime_archive=True,baseline_ns=int(median(times["native"])),candidate_ns=int(median(times[mode])),
                     model_calls=1,geometry_pullbacks=1 if mode=="original_pullback" else 0,**error(out[mode],out["native"])))
    write_csv(C/"k11_frozen_pairs.csv",data)
    print("Frozen compare",len(data),flush=True)
if __name__=="__main__":main()
