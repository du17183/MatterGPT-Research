import torch
from common358 import A,run_frames,read_csv,write_csv
from force358 import KEYS,ase_atoms,edge_vjp_replay,native,plain,raw_script,split

def main():
    wanted={(r["case_id"],int(r["state"]),r["mode"]) for r in read_csv(A/"exact_ieee_value_replay.csv")
            if r["mode"]!="frozen_edge_pullback" and r["bitwise_bytes"]=="False"}
    calc=plain(); m=raw_script(); g=torch.jit.freeze(m.model.func.eval())
    res=[]
    for co,states in run_frames():
        for c,i,mode in wanted:
            if c!=co["case_id"]:continue
            d=calc.atoms_to_data(ase_atoms(states[i]))
            for trial in range(5):
                o=native(calc.model,d)
                a=split(m,d,energy_graph=g)[0] if mode=="explicit_split" else edge_vjp_replay(m,d)
                for k in KEYS:
                    t=a[k];r=o[k]
                    diff=t.contiguous().view(torch.int64)!=r.contiguous().view(torch.int64)
                    zeros=(r==0)&(t==0)&(r.signbit()!=t.signbit())
                    res.append(dict(case_id=c,state=i,trial=trial,mode=mode,field=k,abs_max=float((t-r).abs().max()),bitwise_mismatch=int(diff.sum()),mismatched_signed_zero=int(zeros.sum()),
                       exact_fp_equal=bool(torch.equal(r,t)),nonzero_bit_differences=int(diff.sum()-zeros.sum()),reference_call="frozen_loader_ase"))
    write_csv(A/"bitwise_differences.csv",res)
if __name__=="__main__":main()
