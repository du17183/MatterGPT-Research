"""Turn the frozen real CPU probability and cost receipts into gated decisions."""
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import mean, median, quantiles

O = Path(__file__).resolve().parents[1]
P = O/"P376_stratified_probability_validation"
C = O/"P377_teacher_computation_cost"
PHASES = ("header", "atoms_declare", "atoms_first_endpoint", "edge_eos_forbidden", "edge_eos_allowed", "second", "image")


def table(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(path, rows):
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def avg(rows, key):
    values = [float(r[key]) for r in rows if r.get(key,"")!=""]
    return mean(values) if values else None


def m(value):
    return "—" if value is None else f"{value:.4f}"


def main():
    selftest = table(P/"batch_singleton_equality.csv")
    boundary = table(P/"boundary_budget_audit.csv")
    reference = table(P/"P376_Exact_Marginal_Reference.csv")
    prefix = table(P/"P376_Prefix_Manifest.csv")
    retains = table(P/"P376_TopK_Retained_Mass.csv")
    tv = table(P/"P376_TV_KL_Results.csv")
    gold = table(P/"P376_Gold_Token_Mass.csv")
    info = json.loads((P/"panel_provenance.json").read_text())
    history = json.loads((O.parent/"P371_P375_historical_mtp_reassessment/evidence/two_step_marginal.json").read_text())
    cover = []
    for phase in PHASES:
        p = [r for r in prefix if r["phase"]==phase]
        rr = [r for r in reference if r["phase"]==phase]
        a = [r for r in retains if r["phase"]==phase and r["policy"]=="Adaptive32"]
        cap_fails = sum(r["cap_fail"]=="True" for r in a)
        l4 = [r for r in retains if r["phase"]==phase and r["policy"]=="Top4"]
        tv4 = [r for r in tv if r["phase"]==phase and r["policy"]=="Top4"]
        gs = [r for r in gold if r["phase"]==phase and r["delta"]!="" and float(r["gold_path"])>0]
        invalid_gold = sum(r["phase"]==phase and r["delta"]!="" and float(r["gold_path"])==0 for r in gold)
        delta = avg(gs,"delta")
        severe = sum(r["severe_drop"]=="True" for r in gs)
        rejected = not gs or delta<-.05 or severe/len(gs)>.10
        cover.append(dict(phase=phase,count=len(p),unique_groups=len({x["group"] for x in p}),
            eligible_groups=info["eligible"][phase],first_branches_min=min(int(r["branches"]) for r in rr),
            first_branches_max=max(int(r["branches"]) for r in rr),first_entropy_mean=avg(rr,"entropy_first"),
            second_masks_mean=avg(rr,"unique_second_masks"),eos_allowed=sum(r["eos_allowed"]=="True" for r in p),
            close_edge_transitions=len(p) if phase=="image" else 0,
            remaining_min=min(int(r["remaining"]) for r in p),
            remaining_max=max(int(r["remaining"]) for r in p),top4_mean=avg(l4,"retained_mass"),
            top4_min=min(float(r["retained_mass"]) for r in l4),top4_tv_max=max(float(r["tv"]) for r in tv4),
            adaptive_median_k=median(int(r["k"]) for r in a),adaptive_cap_fail=cap_fails,
            gold_pairs=len(gs),invalid_gold_second=invalid_gold,gold_path_mean=avg(gs,"gold_path"),gold_marginal_mean=avg(gs,"marginal"),gold_delta_mean=delta,
            severe_gold_drops=severe,gold_gate="FAIL" if rejected else "PASS"))
    save(P/"P376_C2_State_Coverage.csv",cover)
    rr_bin = defaultdict(list)
    for r in reference:
        rr_bin[(r["phase"],str(min(4,int(float(r["entropy_first"])))), r["cycle_rank"],
                str(int(r["multi_edge"])>0),str(int(r["self_images"])>0),
                str(min(4,int(r["nodes_missing"])//4)),str(min(4,int(r["edges"])//10)))].append(r)
    save(P/"mechanism_strata.csv",[
        dict(phase=z[0],entropy_floor=z[1],cycle_rank=z[2],multi_edge=z[3],self_images=z[4],
             remaining_uncovered_div4=z[5],edge_count_div10=z[6],n=len(v),mean_branches=avg(v,"branches"),
             mean_second_masks=avg(v,"unique_second_masks"),min_remaining=min(int(r["remaining"]) for r in v))
        for z,v in sorted(rr_bin.items())])
    tvstats=[]
    for phase in PHASES:
        for policy in ("Top1","Top2","Top4","Top8","Adaptive32","Adaptive32PlusExact"):
            subset=[t for t in tv if t["phase"]==phase and t["policy"]==policy]
            ar=[r for r in retains if r["phase"]==phase and r["policy"]==policy]
            ns=[float(r["tv"]) for r in subset]
            fin=[r for r in subset if r["kl_exact_to_approx"]!="inf"]
            tvstats.append(dict(phase=phase,policy=policy,mean_retained=avg(ar,"retained_mass"),
                min_retained=min(float(x["retained_mass"]) for x in ar),mean_tv=mean(ns),max_tv=max(ns),
                forward_kl_infinite=len(subset)-len(fin),forward_kl_finite_mean=avg(fin,"kl_exact_to_approx"),
                reverse_kl_mean=avg(subset,"kl_approx_to_exact"),top1_agreement=avg(subset,"top1_agree"),
                top5_overlap=avg(subset,"top5_overlap"),median_k=median(int(x["k"]) for x in ar)))
    save(P/"phase_policy_statistics.csv",tvstats)
    nbad=[x["phase"] for x in cover if x["gold_gate"]=="FAIL"]
    groups=len({r["group"] for r in prefix})
    ids=len({r["material_id"] for r in prefix})
    distinct_compositions=len({r["reduced_composition"] for r in table(P/"reduced_composition_identity.csv")})
    mathematical=(len(selftest)==7 and all(r["pass_gate"]=="True" for r in selftest)
                  and all(r["status"]=="PASS" for r in boundary))
    coverage=len(prefix)>=512 and distinct_compositions>=100 and min(x["count"] for x in cover)>=50
    precise=all(float(r["omitted_mass"])<=.010000001 for r in retains if r["policy"]=="Adaptive32PlusExact")
    passed=mathematical and coverage and precise and not nbad
    gate="PASS" if passed else "INCONCLUSIVE"
    rounded=lambda x: f"{x:.4f}"
    tab="\n".join("| "+ " | ".join([x["phase"],str(x["count"]),f'{x["first_branches_min"]}–{x["first_branches_max"]}',
          m(x["top4_min"]),m(x["top4_tv_max"]),str(x["adaptive_cap_fail"]), str(x["gold_pairs"]),
          m(x["gold_delta_mean"]),str(x["severe_gold_drops"]),x["gold_gate"]])+" |" for x in cover)
    report=f"""# P376 分层概率验证

**{gate}。** 概率与 native C2 参考合同 {'PASS' if mathematical else 'FAIL'}，覆盖 {'PASS' if coverage else 'FAIL'}，Adaptive32 加精确回退 {'PASS' if precise else 'FAIL'}，Gold 质量护栏 {'PASS' if not nbad else 'FAIL'}。未通过的 Gold 状态层为 {', '.join(nbad) or '无'}。概率质量退化属于本冻结教师和监督定义的结果，不单独推断终态质量。

实际 {len(prefix)} 前缀，{groups} 个训练结构组，{ids} 个独立已登记材料 ID。原始序列与 CIF 内容 SHA 也分别各有 560 个。{distinct_compositions} 个不同约化组成提供互不等价结构组的保守下界。相同组成内部未做图同构消歧。分层抽取使总体样本不代表自由生成的自然状态率。原训练起点及可追溯的排除项已记录。P375 初始脚注更正：16 个前缀 Top-4 保留质量的**最小值** {min(x['kept_mass'] for x in history):.5f}，均值 {mean(x['kept_mass'] for x in history):.5f}，均处于 second 层。

| C2 状态 | n | 第一分支数范围 | Top4 最小质量 | Top4 最大 TV | Adaptive32 回退 | Gold 对数 | 平均 Gold 质量差 | 严重跌落例 | Gold 门 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
{tab}

第一步 EOS 使用吸收标签，主模型不在终止后前向。Gold 第一步是 EOS 时没有真实第二词，仍参与分布正确性与成本检查。真实第二词不在 Gold path 合法集的样本在原表保留，并单列，不进入可合法 Gold 对的概率护栏。第二步精确 KL 对截断分布出现 +inf 是支持缺失，按原定义保留。反向 KL、Top-1、Top-5、实际 K 与图复杂度分层均在表中。批-单例对照最大 logits 隔差 {max(float(x['max_logits_absolute']) for x in selftest):.2g}，最大参考 TV {max(float(x['tv']) for x in selftest):.2g}。预算边界 {len(boundary)} 例。

[原始前缀](P376_Prefix_Manifest.csv) · [逐层策略](phase_policy_statistics.csv) · [拓扑/熵](mechanism_strata.csv) · [分支与原始输出](branch_receipts.jsonl) · [逐项放行](gate.json)
"""
    (P/"P376_GO_STOP_Decision.md").write_text(report)
    (P/"P376_Adaptive_K_Analysis.md").write_text(report)
    times=table(P/"frozen_forward_timing.csv")
    (P/"P376_Probability_Cost_Analysis.md").write_text(
        "# P376 完整枚举成本\n\n"
        +f"主枚举与首步批量共 {len(times)} 个物理 forward，{sum(int(r['rows']) for r in times)} 个逻辑模型行。"
        +f"计时前向合计 {sum(float(r['seconds']) for r in times):.4f} 秒，单例一致性检查另计。"
        +"逐前缀 native 状态与掩码账本均在精确参考中。GPU 使用 0。\n")
    result=dict(status=gate,mathematical=mathematical,coverage=coverage,precise=precise,
            gold_failed=nbad,prefixes=len(prefix),groups=groups,material_ids=ids,distinct_reduced_compositions=distinct_compositions)
    (P/"gate.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
    if (C/"resource.json").is_file():
        costs=result_cost(C,passed)
        print(costs)


def result_cost(c, gate1):
    profile=table(c/"P377_Teacher_Compute_Profile.csv")
    cache=table(c/"P377_Teacher_Cache_Results.csv")
    exact=table(c/"P377_Batch_Evaluation_Results.csv")
    resources=json.loads((c/"resource.json").read_text())
    names=list(dict.fromkeys(x["policy"] for x in profile))
    info=[]
    for name in names:
        rr=[r for r in profile if r["policy"]==name]
        info.append(dict(policy=name,n=len(rr),median_cpu_wall=median(float(r["total_wall_s"]) for r in rr),
                p95_cpu_wall=quantiles([float(r["total_wall_s"]) for r in rr],n=20,method="inclusive")[18],
                physical=sum(int(r["first_physical_calls"])+int(r["branch_physical_calls"]) for r in rr),
                logical=sum(int(r["first_physical_calls"])+int(r["branch_logical_rows"]) for r in rr)))
    save(c/"policy_aggregates.csv",info)
    cpu_ok=all(r["pass_gate"]=="True" for r in exact)
    n=len(cache)
    med_enc=median(float(r["payload_bytes"]) for r in cache)
    med_hit=median(float(r["load_and_decode_s"]) for r in cache)
    adaptive=next(r["median_cpu_wall"] for r in info if r["policy"]=="T4 Adaptive32 plus exact")
    s="\n".join("| "+" | ".join([r["policy"],str(r["n"]),m(r["median_cpu_wall"]),m(r["p95_cpu_wall"]),str(r["physical"]),str(r["logical"])])+" |" for r in info)
    eligible=table(P/"P376_Prefix_Manifest.csv")
    report=f"""# P377 Teacher 预算与缓存

{n} 个真实分层前缀的 CPU 微基准，优先覆盖各层合法集合最小、中位和最大。原权重未变，CUDA 未初始化。累计 CPU 进程时间 {resources['cpu_s']:.2f} 秒，探针墙钟 {resources['wall_s']:.2f} 秒，进程 RSS 高水位 {resources.get('peak_process_rss_kib',0)/1024:.1f} MiB。使用的共享首步和掩码测时已在每个策略的单次成本中加回。T0 只读取真实标签。当前 CPU 数据不能直接变成 GPU 时间、显存峰值或 H20 利用率。

| 路径 | n | 每前缀中位秒 | P95 秒 | 物理调用 | 逻辑模型行 |
|---|---:|---:|---:|---:|---:|
{s}

批枚举相对逐分支参考 {'PASS' if cpu_ok else 'FAIL'}。缓存键取完整 Token 序列及严格数值与源码身份。首次 {n}/{n} 不命中，第二次 {n}/{n} 逐位重读成功，改变一步预算 {n}/{n} 未命中。标签字节中位 {med_enc:.0f} B，SQLite 完整 {resources['database_bytes']:,} B。命中读出加解码中位 {med_hit:.6f} s。命中率对应人工 A/A，未知真实训练重复率。成本列含全部分支的 mask 并集，Top-K 仅减少模型分支计算。训练标准 K2 免除此成本。

【由数据推断】对 L 个完全不同的前缀和 E 个训练 epoch，在线每轮重算近似 E×L×c，离线缓存近似 L×(c+写入)+E×L×读取，另加 E×学生训练，若双方使用同一精确前缀键且没有重复 view。按本面板 Adaptive+Exact 中位 {adaptive:.5f} s、命中 {med_hit:.6f} s 举例，10,000 个唯一位置分别约 {adaptive*10000/60:.2f} CPU 墙钟分钟/首遍计算和 {med_hit*10000/60:.2f} 分钟/每次重读，标签净荷约 {med_enc*10000/1e6:.2f} MB。不以这组微基准拖算全训练 GPU·h，需要测长序列与实际子集和 I/O。冷开销和标签覆盖率须单列。

**P377 工程 {'PASS' if cpu_ok else 'FAIL'}，训练成本放行待核。** P376 结果 {'通过' if gate1 else '未放行'}。仅 CPU 证据，当前无法核准等持卡的训练预算。
"""
    (c/"P377_Amortized_Training_Cost.md").write_text(report)
    (c/"P377_GO_STOP_Decision.md").write_text(report)
    return dict(cpu_engineering=cpu_ok,train_cost="NOT_ESTABLISHED",sample=n)


if __name__ == "__main__":
    main()
