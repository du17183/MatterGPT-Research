"""Disentangle archive loading vs torch.jit.freeze on both reverse paths across real frames."""
from random import Random
from statistics import median
import torch
from common358 import C,timeit,run_frames,write_csv
from force358 import plain,raw_script,native,ase_atoms,error,edge_vjp_replay
from k11_frozen_check import fused_pullback

def main():
    c=plain();archive=raw_script();runtime=c.model
    out=[]
    for r,frames in run_frames():
        for k in sorted({0,len(frames)-1}):
            d=c.atoms_to_data(ase_atoms(frames[k]))
            ref,rtime=timeit(native,runtime,d)
            archived,at=timeit(native,archive,d)
            alternate,tt=timeit(edge_vjp_replay,archive,d)
            exact,ft=timeit(fused_pullback,runtime,d,True)
            case=dict(id="K11",stratum=r["stratum"],case_id=r["case_id"],state=k,operated=True,baseline_ns=rtime)
            for q,cs,t in (("archive_normal",archived,at),("archive_edge_pullback",alternate,tt),("frozen_edge_pullback",exact,ft)):
                out.append(case|dict(variant=q,candidate_ns=t,**error(cs,ref)))
    write_csv(C/"k11_mode_comparison.csv",out)
    print("model modes",len(out),flush=True)
if __name__=="__main__":main()
