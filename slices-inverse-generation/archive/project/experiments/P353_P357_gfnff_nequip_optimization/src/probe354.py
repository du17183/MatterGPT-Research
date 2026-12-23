"""Warm CPU measurements for real P96 OAM-S states, independent of P96 instrumentation."""
from collections import Counter
from pathlib import Path
from time import perf_counter_ns, process_time_ns
import cProfile
import inspect
import json
import os
import pstats
from ase import Atoms
import numpy as np

from common353 import A,B,ROOT,bench,captured,csvout,put,hashfile

def atoms_from(state):
    return Atoms(numbers=state["numbers"],positions=state["positions"],cell=state["cell"],pbc=state["pbc"])

def graph_stats(data, atoms):
    ij=np.asarray(data["edge_index"])
    shifts=np.asarray(data["edge_cell_shift"])
    _,count=np.unique(ij[0], return_counts=True)
    m=ij.shape[1]
    shifts_n=bool(m) and np.sum(np.any(shifts!=0,axis=1))
    return dict(nodes=len(atoms),edges=int(m),mean_degree=m/len(atoms),max_degree=int(count.max(initial=0)),
         noncentral_images=int(shifts_n),distinct_shifts=len(np.unique(shifts,axis=0)),periodic_self_edges=int(((ij[0]==ij[1]) & np.any(shifts!=0,axis=1)).sum()))

def result(calc,data):
    return {k:np.asarray(v.detach().cpu()) for k,v in calc.call_model({k:v.clone() for k,v in data.items()}).items()
            if k in ("forces","total_energy","stress")}

def replay(calc,state,d_time):
    import nequip.integrations.ase as mod
    from nequip.data import AtomicDataDict
    atoms=atoms_from(state)
    timings=[]
    def run():
        t=perf_counter_ns()
        data=mod.from_ase(atoms)
        input_ns=perf_counter_ns()-t
        transform=[]
        for x in calc.transforms:
            t=perf_counter_ns()
            data=x(data)
            transform.append((type(x).__name__,perf_counter_ns()-t))
        t=perf_counter_ns()
        data=AtomicDataDict.to_(data,calc.device)
        cpu_to_ns=perf_counter_ns()-t
        timings.append((input_ns,transform,cpu_to_ns))
        return data
    data,whole=bench(run)
    from statistics import median
    graph_ns=median(sum(n for k,n in trans if "NeighborList" in k) for i,trans,c in timings)
    misc_ns=median(sum(n for k,n in trans if "NeighborList" not in k) for i,trans,c in timings)
    record=dict(atoms_to_data_ns=whole, input_ns=int(median(x[0] for x in timings)),neighbor_graph_ns=int(graph_ns),
        other_transforms_ns=int(misc_ns),cpu_tensor_to_ns=int(median(x[2] for x in timings)))
    if d_time:
        def call_cloned():
            i={k:v.clone() for k,v in data.items()}
            c=process_time_ns();t=perf_counter_ns();raw=calc.call_model(i)
            return raw,perf_counter_ns()-t,process_time_ns()-c
        a=[call_cloned() for _ in range(3)]
        outs=[a[0],a[1]]
        compare={}
        for k in ("forces","total_energy","stress"):
            x=np.asarray(outs[0][0][k].detach()); y=np.asarray(outs[1][0][k].detach())
            compare[k+"_max_abs_AA"]=float(np.max(abs(x-y),initial=0.))
            compare[k+"_bitwise_AA"]=x.tobytes()==y.tobytes()
            compare[k+"_dtype"]=str(x.dtype)
            if k=="forces":
                compare["max_force_eV_A"]=float(np.linalg.norm(x,axis=1).max(initial=0.))
        def ase_calc():
            calc.calculate(atoms,properties=["forces","stress"])
            return calc.results
        ref,total=bench(ase_calc)
        record.update(joint_model_ns=int(median(x[1] for x in a)),joint_model_cpu_ns=int(median(x[2] for x in a)),ase_calculate_ns=total,
                      ase_other_approx_ns=total-whole-int(median(x[1] for x in a)),ase_result_fields="|".join(ref))
    else: compare={}
    return data,atoms,record,compare

def main():
    import torch
    from slices.relax_backends import get_calculator
    import nequip.integrations.ase as mod
    torch.set_num_threads(1)
    start=perf_counter_ns();calc,path=get_calculator("S","cpu");init=perf_counter_ns()-start
    put(B/"checkpoint_identity.json",json.dumps(dict(calculator_source=inspect.getfile(mod),
         source_sha=hashfile(Path(inspect.getfile(mod))),compiled_name=path,device=str(calc.device),
         cutoff=[getattr(t,"r_max",None) for t in calc.transforms if "Neighbor" in type(t).__name__],
         transforms=[type(t).__name__ for t in calc.transforms],cold_deserialize_selftest_ns=init,
         torch_version=torch.__version__,torch_threads=torch.get_num_threads()),default=str,indent=2))
    base=[]; perf=[]; cons=[]; clean=[]
    profiled=False
    for case,tape in captured("states"):
        for ix,state in enumerate(tape["states"]):
            profile=ix in (0,len(tape["states"])-1)
            data,atoms,times,match=replay(calc,state,profile)
            ident=dict(case_id=case["case_id"],stratum=case["stratum"],state_index=ix,requested="|".join(state["requested"]))
            gs=graph_stats(data,atoms)
            base.append(ident|gs|times)
            if not profile:continue
            perf.append(ident|times)
            cons.append(ident|match)
            if ix==0:clean.append(dict(case=case,first=tape["states"][0],last=tape["states"][-1]))
            if not profiled:
                profiled=True
                try:
                    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU],profile_memory=True,record_shapes=True) as pr:
                        calc.call_model({k:v.clone() for k,v in data.items()})
                    cpu_trace=pr.key_averages()
                    put(B/"torch_cpu_checkpoint_profile.txt",cpu_trace.table(sort_by="self_cpu_time_total",row_limit=40))
                    csvout(B/"torch_ops.csv",[dict(op=k.key,calls=k.count,self_us=k.self_cpu_time_total, cpu_memory=k.cpu_memory_usage,self_cpu_memory=k.self_cpu_memory_usage) for k in cpu_trace])
                except Exception as ex:
                    put(B/"torch_profile_failed.txt",repr(ex))
    if not clean:raise RuntimeError("No captured P96 states")
    for name,values in (("P354_Neighbor_List_Profile.csv",base),("P354_Model_Inference_Profile.csv",perf),("P354_Force_Energy_Consistency.csv",cons)):
        csvout(B/name,values)
    put(B/"paired_states.json",json.dumps(clean))
    print("Profiled",len(base),"real states",len(perf),"joint model timings")
if __name__=="__main__":main()
