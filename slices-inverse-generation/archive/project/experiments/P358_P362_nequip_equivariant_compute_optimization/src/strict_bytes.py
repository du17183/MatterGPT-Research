"""Replay same frames to distinguish exact bit patterns from floating equality."""
import torch
from common358 import A,C,run_frames,write_csv,read_csv
from force358 import KEYS,plain,raw_script,split,ase_atoms,native,edge_vjp_replay
from k11_frozen_check import fused_pullback

def match(a,b):
    return all(x.shape==y.shape and x.dtype==y.dtype and torch.equal(x.contiguous().view(torch.uint8),y.contiguous().view(torch.uint8))
        for x,y in ((a[k],b[k]) for k in KEYS))

def main():
    calculator=plain();scripted=raw_script();model=calculator.model
    energy_graph=torch.jit.freeze(scripted.model.func.eval())
    rows=[]
    for r,frame in run_frames():
        for k in sorted({0,len(frame)-1}):
            d=calculator.atoms_to_data(ase_atoms(frame[k]))
            ref=native(model,d)
            data={"explicit_split":split(scripted,d,energy_graph=energy_graph)[0],
                  "archive_edge_pullback":edge_vjp_replay(scripted,d),
                  "frozen_edge_pullback":fused_pullback(model,d,True)}
            rows.extend(dict(case_id=r["case_id"],stratum=r["stratum"],state=k,mode=mode,bitwise_bytes=match(v,ref)) for mode,v in data.items())
    write_csv(A/"exact_ieee_value_replay.csv",rows)
    print({m:sum(r["bitwise_bytes"] for r in rows if r["mode"]==m) for m in data})
if __name__=="__main__":main()
