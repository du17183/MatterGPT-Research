"""Summarize measured D4 delivery, fixed deadlines, and CPU/GPU intervals."""
from collections import Counter, defaultdict
import argparse
import csv
import json
import math
from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

p=argparse.ArgumentParser()
p.add_argument("experiment",type=Path)
a=p.parse_args()
root=a.experiment
work=root/"stage6_heterogeneous_pipeline"
chart=root/"reports/figures"
chart.mkdir(parents=True,exist_ok=True)

def read(path, default=None):
    return json.loads(path.read_bytes()) if path.exists() else default

def csv_output(name,rows):
    if not rows:
        return
    with (root/name).open("w") as stream:
        w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        w.writeheader()
        w.writerows(rows)

def md(name,text):
    (root/name).write_text(text.strip()+"\n")

def q(data, quantile):
    return statistics.quantiles(data,n=100,method="inclusive")[quantile-1] if len(data)>1 else data[0] if data else None

def stats(data):
    return dict(n=len(data),p50_s=statistics.median(data) if data else None,p95_s=q(data,95),total_s=sum(data))

def gif_status(process):
    return process["outcome"] not in ("UNIQUE_CIF","GENERATION_FILTER")

base_rows=[]
scopes=[]
timeline=[]
breakdown=[]
gpus=[]
cpus=[]
throughput=[]
budgets=[]
stage_plot=[]
generation_pool_source="g01-staged"
variants=("g01-staged","staged","best-barrier","overlap","bounded","staged-2","overlap-2","best-barrier-2","bounded-2")
for arm in variants:
    folder=work/arm
    runtime=read(folder/"runtime.json")
    if runtime is None:
        continue
    origin=runtime["start"]
    elapsed=runtime["end"]-origin
    post=[]
    props=[]
    mids=[]
    pool_rows=[]
    gp=read(folder/"generation_process.json")
    if gp:
        timeline.append(dict(arm=arm,pool="",stage="generation_process",resource="GPU_PROCESS",
                             start_s=gp["start"]-origin,end_s=gp["end"]-origin))
    counters=Counter()
    gen_core=0.
    gen_gpu=0.
    peak=0
    gfile=folder/"generation.time"
    imported=0
    aggregate_cpu=0.
    cpu_measured=0
    total_outcomes=Counter()
    for pool in sorted(folder.glob("pool_*")):
        gen=read(pool/"generation_runtime.json")
        ev=read(pool/"evaluation_runtime.json")
        if not gen or not ev:
            continue
        d4=read(pool/"pipeline_result.json")
        ps=read(pool/"pools.json",[])
        timeline.append(dict(arm=arm,pool=pool.name,stage="generation_pool",resource="GPU_WORKLOAD",
                             start_s=gen["start"]-origin,end_s=gen["end"]-origin))
        timeline.append(dict(arm=arm,pool=pool.name,stage="forward_loop",resource="GPU_HOST_SPAN",
                             start_s=gen["start"]-origin,end_s=gen["forward_loop_end"]-origin))
        peak=max(peak,gen["peak_bytes"])
        gen_core+=gen["cpu_core_s"]
        gen_gpu+=gen["forward_device_s"]
        runs=[read(f) for f in sorted(pool.glob("draw-*.runtime.json"))]
        core_file=[]
        well=[]
        components=defaultdict(list)
        for rr in runs:
            total_outcomes[rr["outcome"]]+=1
            timeline.append(dict(arm=arm,pool=pool.name,stage=rr["request"],resource=f"CPU_{rr['cpu_core']}",
                                 start_s=rr["start"]-origin,end_s=rr["end"]-origin,
                                 outcome=rr["outcome"],enqueue_s=rr["enqueue"]-origin))
            if rr.get("log") and "cpu_user_s" in rr:
                aggregate_cpu+=rr["cpu_user_s"]+rr["cpu_sys_s"]
                cpu_measured+=1
            if rr["outcome"]!="GENERATION_FILTER":
                core_file.append(rr["end"]-rr["start"])
            if rr["outcome"]=="UNIQUE_CIF":
                well.append(rr["end"]-gen["start"])
        for f in sorted(pool.glob("draw-*/receipt.json")):
            raw=read(f)
            if "result" not in raw:
                continue
            initial=raw["full_wall_s"]
            geom=raw["result"]
            diag=geom["diagnostics"]
            c=dict(p96_seconds=geom["wall_s"],p96_init_and_hook_remainder_s=max(0.,initial-geom["wall_s"]),
                   native_matrix_construct_s=diag.get("construct_s",0),native_matrix_solve_s=diag.get("solve_s",0),
                   stage1_gfnff_s=diag.get("phase_seconds",{}).get("get_inner_p_target",0),
                   stage2_b3_s=sum(v.get("stage2_wall_s",0) for v in raw["stages"]),
                   stage2_probes_s=sum(v.get("parity_probe_wall_s",0) for v in raw["stages"]),
                   stage3_nequip_s=sum(diag.get("phase_seconds",{}).get(k,0) for k in ("relax","relax_large_cell1","relax_large_cell2")),
                   cif_parse_s=diag.get("cif_parse_s",0),relax_converged=diag.get("relax_converged"))
            c["parser_native_check_s"]=sum(event["seconds"] for event in raw["events"] if event["stage"] in ("from_SLICES","native_check"))
            for k,v in c.items():
                if k!="relax_converged" and isinstance(v,(float,int)):
                    components[k].append(v)
            if geom["status"]=="UNIQUE_CIF":
                imported+=1
            if geom["status"]=="UNIQUE_CIF" and arm==generation_pool_source:
                scopes.append(dict(pool=pool.name,stage2=c["stage2_b3_s"],nequip=c["stage3_nequip_s"],
                                   gfnff=c["stage1_gfnff_s"],total=c["p96_seconds"],cpu=raw["python_cpu_s"]))
        for key,item in ev.items():
            if not isinstance(item,dict):
                continue
            components[key+"_subprocess_s"].append(item["end"]-item["start"])
            timeline.append(dict(arm=arm,pool=pool.name,stage=key,resource="CPU_EVALUATION",
                                 start_s=item["start"]-origin,end_s=item["end"]-origin,outcome=item["returncode"]))
            if "cpu_user_s" in item:
                aggregate_cpu+=item["cpu_user_s"]+item["cpu_sys_s"]
                cpu_measured+=1
        components["gen_host_wall_s"].append(gen["wall_s"])
        components["gen_cuda_events_s"].append(gen["forward_device_s"])
        components["gen_c2_host_dispatch_s"].append(gen["c2_mask_host_dispatch_s"])
        components["gen_transfer_and_explicit_sync_s"].append(gen["input_copy_and_output_sync_host_s"])
        components["queue_wait_s"]=[r["start"]-r["enqueue"] for r in runs if r["outcome"]!="GENERATION_FILTER"]
        components["p96_subprocess_s"]=core_file
        components["generation_to_cif_s"]=well
        for stage,data in components.items():
            breakdown.append(dict(arm=arm,pool=pool.name,capacity=gen["batch"],stage=stage,**stats(data)))
        if arm==generation_pool_source:
            stage_plot.append((gen["batch"],components))
        out=d4["pools"][0] if d4 else {}
        rows=ps[0]["rows"] if ps else []
        selected=set(out.get("selected_ids",[]))
        selected_rows=[r for r in rows if r["id"] in selected and r["valid"]]
        selected_index=[i for i,r in enumerate(rows) if r["id"] in selected and r["valid"]]
        jumps=[ps[0]["distance"][i][j] for a,i in enumerate(selected_index) for j in selected_index[a+1:]]
        values=dict(arm=arm,pool=pool.name,target=gen["target"],requests=gen["requests"],eos=gen["eos"],
                native=gen["native"],p96_unique_cif=sum(x["outcome"]=="UNIQUE_CIF" for x in runs),
                reasonable=out.get("reasonable_cifs",0),unique=out.get("unique_reasonable",0),
                slots=out.get("selected_unique",0),pool_delivered=bool(d4),
                total_s=ev["end"]-gen["start"],delivery_s=ev["end"]-origin,
                p50_generation_to_cif_s=q(well,50),p95_generation_to_cif_s=q(well,95),
                gpu_forward_s=gen["forward_device_s"],gpu_peak_allocated_bytes=gen["peak_bytes"],
                p0_hit=sum(r["P0_error"]<=.35 for r in selected_rows),
                eform_hit=sum(r["eform_hit"] for r in selected_rows),gap_hit=sum(r["gap_hit"] for r in selected_rows),
                joint_hit=sum(r["joint"] for r in selected_rows),median_d4_pairwise=statistics.median(jumps) if jumps else None,
                terminal=ev["status"],backpressure_s=gen.get("backpressure_wall_s"))
        if arm==generation_pool_source:
            base_rows.append(values)
        pool_rows.append(values)
        post.extend(runs)
    device_samples=[]
    sample_file=folder/"gpu_samples.csv"
    if sample_file.exists():
        for row in list(csv.reader(sample_file.open()))[1:]:
            if len(row)>=3:
                try:
                    device_samples.append((float(row[1].split()[0]),float(row[2].split()[0])))
                except (ValueError,IndexError):
                    continue
    gpus.append(dict(arm=arm,wall_s=elapsed,forward_cuda_events_s=gen_gpu,
                     generation_process_s=gp["end"]-gp["start"] if gp else None,
                     torch_peak_allocated_bytes=peak,nvml_peak_device_mib=max((x[1] for x in device_samples),default=None),
                     nvml_250ms_samples=len(device_samples),nvml_nonzero_samples=sum(x[0]>0 for x in device_samples),
                     actual_gpu_hours_generation_process=(gp["end"]-gp["start"])/3600 if gp else None))
    generation_cpu=None
    if gfile.exists():
        vals=gfile.read_text().splitlines()[-1].split(",")
        if len(vals)==3:
            generation_cpu=float(vals[0])+float(vals[1])
    cpus.append(dict(arm=arm,cores=runtime["workers"],measured_processes=cpu_measured,
                    cpu_core_s_measured=aggregate_cpu,generation_cpu_core_s=generation_cpu,
                    measured_generation_inner_core_s=gen_core,
                    incomplete_cpu_accounting=cpu_measured==0,failed_reconstruct=sum(n for k,n in total_outcomes.items()
                            if k not in ("UNIQUE_CIF","GENERATION_FILTER"))))
    throughput.append(dict(arm=arm,wall_s=elapsed,requested=len(post),native=sum(x["native"] for x in pool_rows),
                           completed_p96=sum(bool(r["log"]) for r in post),reasonable=sum(x["reasonable"] for x in pool_rows),
                           unique=sum(x["unique"] for x in pool_rows),delivered_pools=sum(x["pool_delivered"] for x in pool_rows),
                           three_distinct_pools=sum(x["slots"]==3 for x in pool_rows),
                           unique_cif_per_min=sum(x["unique"] for x in pool_rows)/elapsed*60,
                           generation_filtered=total_outcomes["GENERATION_FILTER"],
                           failures=sum(gif_status(r) for r in post),  p0_hit=sum(x["p0_hit"] for x in pool_rows),
                           eform_hit=sum(x["eform_hit"] for x in pool_rows), gap_hit=sum(x["gap_hit"] for x in pool_rows),
                           joint_hit=sum(x["joint_hit"] for x in pool_rows), status="COMPLETE"))
    if arm!=generation_pool_source:
        for cutoff in (60,120,300):
            ready=[row for row in post if row["end"]-origin<=cutoff]
            delivered=[row for row in pool_rows if row["pool_delivered"] and row["delivery_s"]<=cutoff]
            budgets.append(dict(arm=arm,budget_s=cutoff,requested=len(post),terminal_by_cut=len(ready),
                                unresolved_by_cut=len(post)-len(ready),reconstructed_by_cut=sum(r["outcome"]=="UNIQUE_CIF" for r in ready),
                                dedup_eligible_reasonable_by_cut=sum(r["reasonable"] for r in delivered),
                                delivered_unique_by_cut=sum(r["unique"] for r in delivered),
                                unique_cif_per_min=sum(r["unique"] for r in delivered)*60/cutoff,
                                d4_pools=len(delivered),three_distinct_pools=sum(r["slots"]==3 for r in delivered),
                                failed_by_cut=sum(gif_status(r) for r in ready),
                                native_filtered_by_cut=sum(r["outcome"]=="GENERATION_FILTER" for r in ready),
                                p0_hit=sum(r["p0_hit"] for r in delivered),eform_hit=sum(r["eform_hit"] for r in delivered),
                                gap_hit=sum(r["gap_hit"] for r in delivered),
                                joint_hit=sum(r["joint_hit"] for r in delivered)))
    csv_output(f"reports/{arm}_pools.csv",pool_rows)

csv_output("Stage_Runtime_Breakdown.csv",breakdown)
csv_output("CPU_GPU_Timeline.csv",timeline)
csv_output("GPU_Resource_Ledger.csv",gpus)
csv_output("CPU_Resource_Ledger.csv",cpus)
csv_output("Real_End_to_End_Throughput.csv",throughput)
csv_output("Fixed_Time_Budget_Comparison.csv",budgets)
if base_rows:
    base=next(r for r in throughput if r["arm"]==generation_pool_source)
    scales={name:sum(r[name] for r in scopes)/sum(r["total"] for r in scopes) for name in ("gfnff","stage2","nequip")}
    md("GPU_RECON_Baseline_Profile.md","""# G01 冻结流程实测

RTX 4090 生成使用冻结 seed-9301 MLE 与 C2，8 个独立 CPU P 核执行原生校验、GFN-FF、B3 和 NequIP，随后运行冻结 P0、ALIGNN、结构去重及 D4。单请求池只取一槽。四档使用不同开发组成，结果同时受候选规模、组成、序列长度、冷启动以及共享机器负载影响。

|采样数|EOS|原生解析|合理 CIF|合理唯一|D4 不同结构|该池生成开始至交付 s|CIF 时延 P50 / P95 s|
|---:|---:|---:|---:|---:|---:|---:|---:|
"""+ "\n".join(f"|{x['requests']}|{x['eos']}|{x['native']}|{x['reasonable']}|{x['unique']}|{x['slots']}|"
                   f"{x['total_s']:.2f}|{x['p50_generation_to_cif_s']:.2f} / {x['p95_generation_to_cif_s']:.2f}|"
                   for x in base_rows)+f"""

105 条实际尝试的总墙钟 **{base['wall_s']:.2f} s**。GPU CUDA event 表示顺序记录的生成前向区间，其中可包含 dispatch 等待。生成进程墙钟另计。C2 CPU dispatch 与 GPU 前向可能重叠，二者不能加总。CPU evaluator 子进程墙钟含加载与调度。P96 诊断使用原始总时间和顺序阶段计数，嵌套事件不用于重建子阶段的绝对时间轴。基线启用 Stage 2 输入捕获；探针成本单列。G09 不启用捕获。

按每条合理 CIF 的 CPU P96 内部计时求和，GFN-FF 占 {scales['gfnff']:.1%}，冻结 B3 Stage 2 占 {scales['stage2']:.1%}，NequIP 占 {scales['nequip']:.1%}。只对这部分串行时间，预计把 B3 变为零成本上界为 {1/(1-scales['stage2']):.3f}×，把 NequIP 变为零成本上界为 {1/(1-scales['nequip']):.3f}×。这个上界未用来推算重叠流水线速度。

[逐池计数](reports/g01-staged_pools.csv) · [阶段表](Stage_Runtime_Breakdown.csv) · [异构时间轴](reports/figures/baseline_timeline.png)
""")
    rows=[r for r in timeline if r["arm"]==generation_pool_source]
    order=list(dict.fromkeys(r["resource"] for r in rows))
    colors=dict(GPU_PROCESS="#a3b2cb",GPU_WORKLOAD="#0369a1",GPU_HOST_SPAN="#38bdf8",CPU_EVALUATION="#6d28d9")
    fig,ax=plt.subplots(figsize=(12,5))
    for row in rows:
        key=row["resource"]
        ax.broken_barh([(row["start_s"],row["end_s"]-row["start_s"])],(order.index(key)-.35,.7),
                       facecolors=colors.get(key,"#0f766e"),alpha=.72)
    ax.set_yticks(range(len(order)),order)
    ax.set(xlabel="Elapsed time since submission (s)",title="Frozen MatterGPT / SLICES end-to-end process timeline")
    fig.tight_layout()
    fig.savefig(chart/"baseline_timeline.png",dpi=180)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.5,4.2))
    samples=[size for size,_ in stage_plot]
    for key,title,color in (("stage1_gfnff_s","Stage 1 / GFN-FF","#64748b"),("stage2_b3_s","Stage 2 / B3","#d97706"),
                            ("stage3_nequip_s","Stage 3 / NequIP","#0f766e"),("p96_subprocess_s","Whole CPU process","#1e3a8a")):
        med=[q(d[key],50) if d[key] else 0 for _,d in stage_plot]
        ax.plot(samples,med,marker="o",label=title,color=color)
    ax.set(xlabel="Requests per target pool",ylabel="Median per request (s)",yscale="log")
    ax.set_xticks(samples)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(chart/"baseline_stage_cost.png",dpi=180)
    plt.close(fig)

if budgets:
    fig,ax=plt.subplots(figsize=(8,4.6))
    for arm in dict.fromkeys(x["arm"] for x in budgets):
        data=[x for x in budgets if x["arm"]==arm]
        ax.plot([x["budget_s"] for x in data],[x["delivered_unique_by_cut"] for x in data],"o-",label=arm)
    ax.set(xlabel="Fixed wall-clock budget (s)",ylabel="Reasonable unique CIFs in delivered D4 pools")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(chart/"fixed_budget_delivery.png",dpi=180)
    plt.close(fig)
