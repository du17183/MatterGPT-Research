"""Account for frozen C2/B3/D4 execution with distinct measured intervals."""
import csv
from itertools import combinations
import json
from pathlib import Path
import statistics
import sys

e=Path(sys.argv[1])
b=e/"baselines"
rows=[]
def add(request,device,stage,wall,kind,cpu="",note="",**work):
    rows.append(dict(request=request,device=device,stage=stage,observed_wall_s=wall,wall_kind=kind,
                     cpu_core_s=cpu,notes=note,work=json.dumps(work,ensure_ascii=False)))
for i in csv.DictReader((b/"dense_gpu_batch.csv").open()):
    tag=f"batch{i['batch']}"
    add(tag,"RTX4090","generation",float(i["wall_s"]),"token_loop",float(i["cpu_core_s"]),eos=i["eos"],native=i["native"])
    add(tag,"RTX4090","forward",float(i["forward_device_s"]),"cuda_event",note="overlaps host masks")
    add(tag,"host","C2 mask plus masked-logit dispatch",float(i["c2_mask_host_dispatch_s"]),"host_interval",note="may overlap device forward")
    add(tag,"host","input copies and output sync",float(i["input_copy_and_output_sync_host_s"]),"host_interval")
p96=[]
solver=[]
lattice=[]
for p in sorted((b/"p96").glob("draw-*/receipt.json")):
    doc=json.loads(p.read_text())
    r=doc["result"]
    diag=r["diagnostics"]
    s=(doc["stages"] or [{}])[0]
    capture=float(s.get("parity_probe_wall_s",0))
    total=float(r["wall_s"])-capture
    phase={k:v for k,v in diag.get("phase_seconds",{}).items()}
    grouped=dict(native_check=("native_check","from_SLICES"),
                 topology_embedding=("simple_cycle_basis","get_lattice_basis","get_cocycle_basis","get_metric_tensor","lattice_arcs"),
                 gfnff_target=("get_inner_p_target",),nequip_refine=("relax","relax_large_cell1","relax_large_cell2"))
    add(doc["case"],"CPU","P96",total,"entrypoint_wall_adjusted",doc["python_cpu_s"],status=r["status"])
    p96.append(total)
    for tag,members in grouped.items():
        t=sum(v["seconds"] for v in doc["events"] if v["stage"] in members)
        add(doc["case"],"CPU",tag,t,"observed_nested")
    add(doc["case"],"CPU","graph solve",diag.get("construct_s",0)+diag.get("solve_s",0),"observed_nested")
    history=s.get("stage2_wall_s",0.)
    solver.append(history)
    add(doc["case"],"CPU","Stage 2 B3",history,"solver_wall",variables=s.get("nvar"),residuals=s.get("residual_count"),
        active_pairs=s.get("active_pairs_initial"),physical_calls=s.get("physical_scalar_evaluations"),
        iterations=s.get("nit"),exit=s.get("task"),f_end=s.get("f_end"),transaction_counts={
            k:v for k,v in s.items() if ("gradient" in k or "line_search" in k) and not k.endswith("_sha")})
    add(doc["case"],"CPU","CIF parse",diag.get("cif_parse_s",0.),"observed_nested",
        note="export and geometric validation together in legacy postprocessing")
    lattice.append(phase.get("relax",0)+phase.get("relax_large_cell1",0)+phase.get("relax_large_cell2",0))
for stage in ("p0","alignn","d4"):
    wall,cpu,syscpu,ret=(b/f"{stage}.time").read_text().splitlines()[-1].split(",")
    add("8-request pool","CPU",stage,float(wall),"process_including_startup",float(cpu)+float(syscpu),exit=ret)
with (e/"RTX4090_Stage_Breakdown.csv").open("w") as f:
    writer=csv.DictWriter(f,list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
pipeline=json.loads((b/"pipeline/pipeline_result.json").read_text())
pool=json.loads((b/"pipeline/pools.json").read_text())[0]
indices=[next(i for i,j in enumerate(pool["rows"]) if j["id"]==z) for z in pipeline["selected_ids"]]
selected=[pool["rows"][i] for i in indices]
distance=[pool["distance"][i][j] for i,j in combinations(indices,2)]
wall=float(next(i["wall_s"] for i in csv.DictReader((b/"dense_gpu_batch.csv").open()) if i["batch"]=="8"))
wall+=sum(p96)+sum(float((b/f"{s}.time").read_text().splitlines()[-1].split(",")[0]) for s in ("p0","alignn","d4"))
coldwall=sum(float(k.read_text().splitlines()[-1].split(",")[0]) for k in (b/"p96").glob("b3-*.time"))
coldwall+=sum(float((b/f"{s}.time").read_text().splitlines()[-1].split(",")[0]) for s in ("p0","alignn","d4"))
coldwall+=float((b/"gpu_system_time.txt").read_text().splitlines()[-1].split(",")[0])
summary=dict(reasonable=pipeline["reasonable_cifs"],unique_reasonable=pipeline["unique_reasonable"],
             requests=pipeline["candidates"],D4_distinct=len({v["e3"] for v in selected}),
             eform_hits=sum(x["eform_hit"] for x in pool["rows"]),gap_hits=sum(x["gap_hit"] for x in pool["rows"]),
             joint_hits=sum(x["joint"] for x in pool["rows"]),selected_joint_hits=sum(x["joint"] for x in selected),
             selected_pairwise_distances=distance,active_stage_sum_s=wall,
             active_unique_rate=pipeline["unique_reasonable"]*60/wall,staged_cold_upper_s=coldwall,
             stage2_share=sum(solver)/sum(p96),nequip_share=sum(lattice)/sum(p96),
             p96_median_s=statistics.median(p96))
(b/"baseline_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
