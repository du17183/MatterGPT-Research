"""Index the historical cost boundaries and distinguish measurements from proxies."""
from collections import Counter
from pathlib import Path
from statistics import median
import json

from common_s01 import EX,OUT,PR,MAN,read,sha,csvrows,csvwrite,dump

names={
"337":("P314_P337_p96_reconstruction_optimization","P337_final_report/P337_Bottleneck_Analysis.md","P337_final_report/P337_Stage_Timing.csv"),
"342":("P338_P342_p96_dependency_solver_optimization","P342_independent_confirmation/P342_Independent_Results.csv","P342_independent_confirmation/P342_Paired_Effects.csv"),
"347":("P343_P347_gfnff_gradient_solver_discovery","P347_final_confirmation/P347_Objective_Function_Profile.csv","P347_final_confirmation/P347_Paired_Effects.csv"),
"352":("P348_P352_structure_aware_differentiation","P352_independent_confirmation/P352_Paired_Effects.csv","P352_independent_confirmation/P352_Optimization_Variable_Manifest.csv"),
"357":("P353_P357_gfnff_nequip_optimization","P357_independent_confirmation/P357_GFNFF_Profile.csv","P357_independent_confirmation/P357_NequIP_Profile.csv"),
"362":("P358_P362_nequip_equivariant_compute_optimization","P362_independent_confirmation/P362_NequIP_Model_Audit.md","P362_independent_confirmation/P362_GPU_Performance.csv"),
"370":("P363_P370_historical_reassessment","P370_Ordered_FD_Results.csv","P367_FD_Strict_Equivalence.csv"),
"375":("P371_P375_historical_mtp_reassessment","evidence/top5_dispatch.csv","src/bounds_pilots.py"),
"312":("P291_P313_new_twenty_directions","P312_J20/decision.md","P312_J20/pilot.csv"),
"173":("P167_P173_computer_science_repositioning","P173_CPU_Prototype_Results.csv","P173_Historical_Overlap_Audit.csv"),
}
found=[]
for stage, (directory,*paths) in names.items():
    for p in paths:
        full=EX/directory/p
        if not full.is_file() and stage=="312" and p.endswith("decision.md"):
            options=list((EX/directory/"P312_J20").glob("*.md"))
            if options:full=options[0]
        if full.is_file():
            with full.open() as f:
                before=f.read(8192)
            found.append(dict(stage=stage,path=str(full),sha256=sha(full),status="checked",
                fields_or_first_line=before.splitlines()[0] if before else ""))
        else:found.append(dict(stage=stage,path=str(full),sha256="",status="missing",fields_or_first_line=""))
csvwrite(PR/"historical_sources.csv",found)
t=csvrows(PR/"P381_Task_Manifest.csv")
mid_n=median(float(r["n"]) for r in t);mid_wall=median(float(r["wall"]) for r in t)
median_m=median(float(r["m"]) for r in t)
tags=[]
for r in t:
    g=(("A" if float(r["wall"])<=mid_wall else "B") if float(r["n"])<=mid_n
        else ("C" if float(r["wall"])<=mid_wall else "D"))
    extra=[]
    if float(r["m"])>median_m:extra.append("F_high_periodic_edges")
    if r["opt_iter"] and int(r["opt_iter"])>0:extra.append("G_optimizer_history_nonzero")
    if r["hist_status"]!="UNIQUE_CIF":extra.append("H_history_failure")
    if float(r["angle_proxy"])>=median(float(a["angle_proxy"]) for a in t):extra.append("E_high_angle_proxy_only")
    tags.append(dict(case=r["case_id"],range_group=g,other="|".join(extra),status=r["hist_status"],n=r["n"],actual_wall=r["wall"]))
csvwrite(PR/"P381_histogram_groups.csv",tags)
err=csvrows(PR/"P381_Prediction_Error.csv")
ref=csvrows(PR/"P381_Workload_Feature_Analysis.csv")
indices=(("n","wall"),("m","target"),("angle_proxy","target"),("n","refine"),("opt_iter","solve"),("history_wall","wall"))
results=[]
for a,b in indices:
    line=next(r for r in ref if r["feature"]==a and r["stage"]==b)
    value=float(line["spearman"]) if line["spearman"] else float("nan")
    results.append(f"| {a} | {b} | {line['pairs']} | {value:.3f} | {line['timing']} |")
matches=[r for r in err if r["stage"]=="wall" and r["split"] in ("test","benchmark") and r["structure_size"]=="all"]
report=f"""# P381 历史工作量口径

已复核 P337、P342、P347、P352、P357、P362、P370、P375、P312、P173 的实际路径。跨版本计时仅作历史境况说明。模型只使用 P370 固定 B6 事实表，共 {len(t)} 个历史请求，按约化组成组分隔，训练 41、验证 9、测试 8、开发运行面板 12。B3 历史排序的同请求耗时在本轮调度前已存在，专门用于强基线。源表共 {sum(r['status']=='checked' for r in found)}/{len(found)} 文件定位与 SHA。P370 开发面板只有六行 B6 可用，其他未配对任务无效应时间，不填补。

| 变量 | 阶段 | 成对 n | Spearman ρ | 可观测性 |
|---|---|---:|---:|---|
{chr(10).join(results)}

A–D 四象限实际请求数 {dict(Counter(g["range_group"] for g in tags))}，分界为原子数中位 {mid_n:.1f} 和原始墙钟中位 {mid_wall:.3f}s。E 的 angle_proxy 来自图度数的潜在二邻域配对，不是 GFN-FF 实际构建的角键数。真实构建角数没有一致逐请求记录。F 周期边数为已有记录。G 的迭代来自求解器完成返值，只能作为历史诊断或下一阶段已完成信息。H 保存原失败状态并计入任务总耗时。

| 评估层 | 模型 | n | MAE s | RMSE s | P95 绝对误差 s | 低估比例 |
|---|---|---:|---:|---:|---:|---:|
{chr(10).join(f"| {r['split']} | {r['model']} | {r['n']} | {float(r['mae']):.3f} | {float(r['rmse']):.3f} | {float(r['p95']):.3f} | {float(r['under']):.2%} |" for r in matches)}

B6 的测试和基准预测只在已经有 GFN 观测的请求上计算，其他模型含快速失败。不能直接把较低 MAE 归因于普适可预测性。NequIP 实际 force 调用时间、调用数和 CIF 解析按已观测保留，历史资产未同尺度记录图邻居边规模或逐阶段 RSS，留空。优化变量维度下界 (3(n-1)+1) 为源码推算，实际维度随晶格类型改变，不能与原 profile 的已实测维度混读。分阶段 B5 以单独阶段回执训练，剩余 wall 显式归未归因费用而非某一个已测阶段。P80 低估余量仅用于统计信用，实际硬内存用 Worker 上限加 RSS 观察。

P312 J20 仅归档回放，容量 8 的时间变化为 0。P375 的 S01 有 12 个真实 CPU 服务时长，但生产者与信用安排为模拟，不能证明加速。本轮 P383 的新数字只来自实时子进程。

[原始路径字段](historical_sources.csv) · [实际逐结构](P381_Stage_Cost_Profile.csv) · [误差分层](P381_Prediction_Error.csv) · [全字段相关](P381_Workload_Feature_Analysis.csv)
"""
(PR/"P381_P96_Cost_Analysis.md").write_text(report)
(PR/"P381_GO_STOP_Decision.md").write_text("# P381 裁决\n\n允许作为调度首测输入。小样本误差和分阶段缺失应继续传播，阶段预测优于简单排序尚未得到真实流水线证据。\n")
print("history paths",len(found),"available",sum(r["status"]=="checked" for r in found))
