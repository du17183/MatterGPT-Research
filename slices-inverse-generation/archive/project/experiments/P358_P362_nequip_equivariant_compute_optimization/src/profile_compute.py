"""Profile the actual frozen OAM-S computation on the new 60-request P96 capture."""
from collections import Counter
from statistics import median
from time import perf_counter_ns
import json
from pathlib import Path
import torch
import numpy as np
from common358 import ROSTER,A,ROOT,records,put,write_csv,timeit,file_sha
from force358 import ase_atoms,plain,native,split,clone,error,make_tp_data,KEYS,raw_script

def ntime(m,key):
    return m.get(key,[0,0,0])[1]*1e-9

def main():
    calc=plain();m=calc.model;split_model=raw_script();fast_energy=torch.jit.freeze(split_model.model.func.eval())
    spans=[];g=[];aut=[];tp=[];members=[];ops=[];trace=[];hashmatch=0;success=0
    for r,receipt,t in records():
        case=r["case_id"];st=receipt["stages"];res=receipt["result"]
        full=ntime(st,"p96_total") if st else res.get("wall_s",0.)
        j=ntime(st,"joint_checkpoint");relax=sum(ntime(st,k) for k in ("nequip_relax","nequip_relax_large","nequip_relax_large2"))
        cif=res.get("cif")
        hashmatch+=int(bool(cif) and file_sha(cif)==r["history_cif_sha"])
        success+=int(bool(cif))
        count=st.get("joint_checkpoint",[0])[0]
        entry=dict(case_id=case,stratum=r["stratum"],n=r["n"],rank=r["rank"],canonical_edges=r["m"],status=res["status"],cif=cif,
            cif_sha256=file_sha(cif) if cif else None,same_history_status=res["status"]==r["history_status"],total_wall_s=full,
            total_cpu_s=st.get("p96_total",[0,0,0])[2]*1e-9,joint_ase_s=j,relax_s=relax,gfn_s=ntime(st,"gfnff_target"),stage2_s=ntime(st,"lbfgsb"),
            joint_calls=count,energy_forwards=count,force_backwards=count,peak_rss_kib=receipt.get("rss_peak_process_kib"))
        spans.append(entry)
        x=t.get("states",[])
        if not x:continue
        for ix in sorted({0,len(x)-1}):
            a=ase_atoms(x[ix]);d=calc.atoms_to_data(a)
            ident=dict(case_id=case,stratum=r["stratum"],state=ix,source_n=r["n"],atoms=len(a),rank=r["rank"],edges=int(d["edge_index"].shape[1]),
                       cell_volume_A3=float(a.get_volume()))
            ref,rt=timeit(native,m,d)
            cand,tm=timeit(split,split_model,d,False,None,fast_energy)
            co=error(ref,cand[0])
            profs=[split(split_model,d,energy_graph=fast_energy)[1] for _ in range(3)]
            comps={k:int(median(p[k] for p in profs)) for k in ("prep_ns","forward_ns","backward_ns","post_ns")}
            aut.append(dict(**ident,**comps,native_joint_ns=rt,split_joint_ns=tm,energy_forwards=1,force_stress_backwards=1,
                create_graph=False,retain_graph=False,**co,energy_dtype=str(ref["total_energy"].dtype),forces_dtype=str(ref["forces"].dtype)))
            step,detail=split(split_model,d,layerwise=True)
            assert error(step,ref)["finite"]
            for name,key,shape,dtype,dg,bytes_,tim in detail["op_calls"]:
                g.append(dict(**ident,module=name,field=key,shape="×".join(map(str,shape)),dtype=dtype,requires_grad=dg,
                    tensor_bytes=bytes_,module_wall_first_ns=tim,scope="same frozen graph children, first shape pass"))
            members.append(dict(case_id=case,stratum=r["stratum"],state=ix,node_count=len(a),neighbor_edges=int(d["edge_index"].shape[1]),
                        cell_volume_A3=float(a.get_volume()), force_max=float(ref["forces"].norm(dim=1).max()),geometry_status=res["status"]))
            if ix==0 and len(ops)<8:
                slots=make_tp_data(split_model,d)
                for name,s,w,v,y,i,k in slots:
                    xv=v[k];params=(xv,y,w)
                    # Separate gradient graph serves only the local product, not model Force.
                    def timed():
                        xx,yy,ww=(h.detach().requires_grad_(True) for h in params)
                        p0=perf_counter_ns();out=s.tp(xx,yy,ww);p1=perf_counter_ns()
                        r0=torch.autograd.grad(out.sum(),(xx,yy,ww),retain_graph=False)
                        p2=perf_counter_ns()
                        return (p1-p0,p2-p1,out.detach())
                    q=[timed() for _ in range(3)]
                    dest,stid=timeit(s,v,y,w,i,k)
                    tp.append(dict(**ident,layer=name,stage="tp_scatter",x_shape=str(list(xv.shape)),edge_attr_shape=str(list(y.shape)),weight_shape=str(list(w.shape)),
                          fused_or_reference="embedded_e3nn_then_scatter",param_dtype=str(xv.dtype),product_output_shape=str(list(q[-1][2].shape)),
                          product_output_bytes=q[-1][2].numel()*q[-1][2].element_size(),product_forward_ns=int(median(item[0] for item in q)),
                          product_backward_ns=int(median(item[1] for item in q)),tp_scatter_forward_ns=stid,paths=len(s.instructions),
                          instructions=json.dumps(s.instructions)))
                try:
                    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU],record_shapes=True,profile_memory=True) as op:
                        native(m,d)
                    tag=case
                    op.export_chrome_trace(str(A/f"op_trace_{tag}.json"))
                    for y in op.key_averages(group_by_input_shape=True):
                        trace.append(dict(case_id=tag,operator=y.key,self_us=y.self_cpu_time_total,inclusive_us=y.cpu_time_total,count=y.count,
                            self_memory_bytes=y.self_cpu_memory_usage,memory_bytes=y.cpu_memory_usage,input_shapes=str(y.input_shapes)))
                    ops.append(tag)
                except Exception as ex:
                    put(A/f"profile_exception_{case}.txt",repr(ex));ops.append(case)
    write_csv(A/"P358_Stage_Timing.csv",spans)
    write_csv(A/"P358_Force_Autograd_Profile.csv",aut)
    write_csv(A/"P358_Tensor_Product_Profile.csv",tp)
    write_csv(A/"P358_Shape_Statistics.csv",members)
    write_csv(A/"operator_tensor_nodes.csv",g)
    write_csv(A/"cpu_profiler_ops.csv",trace)
    result=dict(n=len(spans),status=Counter(z["status"] for z in spans),archived_cif_sha_match=hashmatch,archive_cif_n=success,
        phase_s={k:sum(x[k] for x in spans) for k in ("total_wall_s","joint_ase_s","relax_s","gfn_s","stage2_s")},
        actual_joint_calls=sum(x["joint_calls"] for x in spans),autograd_states=len(aut),
        split_bitwise_count=sum(x["bitwise"] for x in aut),joint_device="cpu",graph_frames=len(members))
    put(A/"profile_summary.json",json.dumps(result,indent=2))
    print(result,flush=True)
if __name__=="__main__":main()
