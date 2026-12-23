"""Report all 60 native P96 requests, including failed and timed-out entries."""
from collections import Counter
from statistics import median
import math
import numpy as np
from common353 import A,B,ROOT,CASE_DIR,csvout,hashfile,put,read,roster

def count(source,key):
    return source.get(key,[0]*5)[0]

def wt(source,key):
    return source.get(key,[0]*5)[1]*1e-9

def ct(source,key):
    return source.get(key,[0]*5)[2]*1e-9

def main():
    output=[]; adj=[]; stage=[]; mem=[]; samples=[]; model=[]
    for c in roster():
        d=CASE_DIR/c["case_id"]
        manifest=dict(case_id=c["case_id"],request=c["request"],stratum=c["stratum"],seed=c["seed"],index=c["index"],
                      n=c["n"],m=c["m"],rank=c["rank"],history_status=c["history_status"],input_sha=c["input_sha"],graph_sha=c["graph_sha"])
        samples.append(manifest)
        a=read(d/"timing_receipt.json") if (d/"timing_receipt.json").exists() else {}
        r=a.get("result") or read(d/"deadline.json")
        stage_times=a.get("stages",{})
        t=read(d/"inputs.json.gz") if (d/"inputs.json.gz").exists() else {}
        full=wt(stage_times,"p96_total") if a else r["wall_s"]
        G=wt(stage_times,"gfnff_target")
        relax=sum(wt(stage_times,f) for f in ("nequip_relax","nequip_relax_large","nequip_relax_large2"))
        opt=wt(stage_times,"lbfgsb")
        if relax>full+1e-6: raise RuntimeError("Overlapping relaxation wrappers")
        cf=r.get("cif") or (r.get("diagnostics") or {}).get("diagnostic_cif")
        row=manifest|dict(status=r["status"],p96_wall_s=full,p96_cpu_s=ct(stage_times,"p96_total") if a else None,
            lbfgsb_s=opt,gfn_build_s=G,relax_s=relax,other_s=full-opt-G-relax,cif=cf,cif_sha=hashfile(__import__("pathlib").Path(cf)) if cf else None,
            timing_complete=bool(a),error=r.get("reason") or r.get("error"),force_calls=count(stage_times,"joint_checkpoint"))
        stage.append(row)
        nb=t.get("nbf");g=t.get("gfnff",{})
        node_n=int(nb.splitlines()[0]) if nb else None
        data_nbf=np.array(t.get("images",[]))
        b=len(g.get("blist",[]));ang=len(g.get("alist",[]))
        alloc=(8+48)*b+28*ang
        native=wt(stage_times,"native_initialize_and_params")
        ns_copy=wt(stage_times,"native_copy_buffers")
        assemble=G-wt(stage_times,"nbf_build")-wt(stage_times,"gfnff_helper")
        xs=dict(**row,nbf_build_calls=count(stage_times,"nbf_build"),native_init_calls=count(stage_times,"native_initialize_and_params"),
            param_select_calls=count(stage_times,"select_parameters"),topology_export_calls=count(stage_times,"topology_export_lists"),
            gfnff_target_calls=count(stage_times,"gfnff_target"),native_init_parameters_s=native,native_init_cpu_s=ct(stage_times,"native_initialize_and_params"),
            nbf_wall_s=wt(stage_times,"nbf_build"),nbf_text_conversion_s=wt(stage_times,"nbf_text_to_array"),
            helper_wall_s=wt(stage_times,"gfnff_helper"),native_copy_s=ns_copy,export_total_s=wt(stage_times,"topology_export_lists"),
            target_assemble_exclusive_s=assemble,virtual_n=node_n,exported_bonds=b,exported_angles=ang,export_array_lower_B=alloc,
            requested_export_alloc_arrays=4*count(stage_times,"native_copy_buffers"),parameter_fs_open_inside_native="UNMEASURED_PER_CASE")
        output.append(xs)
        degree=[];edges=t.get("edges",[])
        if nb:degree=list(map(int,nb.splitlines()[-1].split()))
        diag=r.get("diagnostics") or {}
        gm=diag.get("geometry") or {}
        adj.append(dict(case_id=c["case_id"],stratum=c["stratum"],status=row["status"],n=c["n"],rank=c["rank"],virtual_n=node_n,
            input_edges=len(edges),replicated_edge_slots=27*len(edges),self_image_edges=sum(u==v for u,v in edges),
            nonzero_shift_edges=int(np.any(data_nbf!=0,axis=1).sum()) if data_nbf.size else None,
            retained_directed_neighbors=sum(degree),max_degree=max(degree,default=0),degree19_count=degree.count(19),
            neighbor_passes_if_built=(2*int(c["n"])*27 if nb else 0),parameter_hash_ref="manifests/frozen_sources.sha256",
            final_volume_per_atom_A3=gm.get("volume_per_atom_A3"),positions_or_lattice_input_to_nbf=False))
        stages=diag.get("L_BFGS_B") or {}
        args=t.get("objective_args")
        model.append(dict(**row,calc_s=wt(stage_times,"nequip_calculator"),joint_s=wt(stage_times,"joint_checkpoint"),
            joint_cpu_s=ct(stage_times,"joint_checkpoint"),ase_optimizer_s=wt(stage_times,"ase_optimizer"),pre_overlap_s=wt(stage_times,"overlap_guard"),
            captured_states=len(t.get("states",[])),native_model_records=len(t.get("model_calls",[])),relax_converged=diag.get("relax_converged"),
            max_force_last=(t.get("model_calls") or [{}])[-1].get("max_force"),final_energy_authorized=False))
        stage.append({})
        stage.pop()
        mem.append(dict(case_id=c["case_id"],stratum=c["stratum"],rss_before_KiB=a.get("rss_before_kib"),
            rss_after_KiB=a.get("rss_after_kib"),worker_hwm_KiB=a.get("rss_peak_process_kib"),
            four_native_export_buffers_lower_bytes=alloc,explicit_array_count=4*count(stage_times,"native_copy_buffers"),
            vendor_allocation_count="UNAVAILABLE_IN_ABI"))
    csvout(A/"P353_Target_Build_Profile.csv",output)
    csvout(A/"P353_Periodic_Neighbor_Analysis.csv",adj)
    csvout(A/"P353_Angle_Bond_Cost.csv",[{k:r[k] for k in ("case_id","stratum","status","n","m","virtual_n","exported_bonds","exported_angles","native_init_parameters_s","export_total_s","target_assemble_exclusive_s")} for r in output])
    csvout(A/"P353_Memory_Profile.csv",mem)
    csvout(A/"P353_Sample_Manifest.csv",samples)
    csvout(A/"full_native_runtime.csv",stage)
    csvout(B/"full_relax_runtime.csv",model)
    total=sum(r["p96_wall_s"] for r in stage)
    stage_sum={k:sum(r[k] for r in stage) for k in ("lbfgsb_s","gfn_build_s","relax_s","other_s")}
    hist={r["case_id"]:r["history_status"] for r in samples}
    orig=[r for r in stage if r["cif"]]
    summary=dict(n=len(stage),total=total,status=Counter(r["status"] for r in stage),phases_s=stage_sum,
        phase_fraction={k:v/total for k,v in stage_sum.items()},gfn_subphases_s={k:sum(r.get(k,0) for r in output) for k in (
             "nbf_wall_s","native_init_parameters_s","export_total_s","target_assemble_exclusive_s","gfn_build_s")},
        nwarm_gfn=sum(r["gfnff_target_calls"]>0 for r in output),same_history_status=sum(r["status"]==hist[r["case_id"]] for r in stage),
        cif_sha_matches_archive=sum(r["cif_sha"]==x["history_cif_sha"] for r,x in zip(stage,roster()) if r["cif_sha"] and x["history_cif_sha"]),
        actual_cif_total=len(orig))
    import json
    put(A/"profile_summary.json",json.dumps(summary,indent=2))
    print(summary)
if __name__=="__main__":main()
