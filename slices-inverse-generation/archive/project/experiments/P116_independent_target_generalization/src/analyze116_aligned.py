"""P116 target-blocked paired replay using P115's frozen statistics and P111 selection."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import sys
import time

import numpy as np
from scipy.stats import norm
from analyze115 import CELLS, FIELDS, VECTORS, annotate_holm, block_estimate, entry_array, mean_rows, select
from io111 import emit, read, save, sha
from select111 import QUALITY

H=Path(__file__).resolve().parents[1]
M,D,R=H/"manifests",H/"data",H/"reports"

def md(name,body):
    (R/f"P116_{name}.md").write_text(body.strip()+"\n")

def reports_history():
    lak=read(M/"experiment_lock.json")
    ts=read(M/"admission_totals.json")
    hist=read(M/"history_totals.json")
    scopes={s:lk["classes"] for s,lk in lak["panels"].items()}
    md("Historical_Target_Audit",f"""# P116 历史条件与外部目标

P111–P115 的历史目标与生成记录逐项索引。归档 {hist['source_files']} 个冻结或可定位结构化输入，P111–P115 提取 {hist['historical_target_ledger_rows']:,} 行条件证据。保守排除的组成来自全部 MP-20 三划分、原 v4 三划分、D20000 以及可定位生成与目标汇总。模型实际 D20000 监督元素集 {len(hist['supervised_vocab_elements'])} 种。未解析历史自由生成请求中的潜在组成时，证据范围以所列来源为界。P115 的 104 条原条件均为历史用过的固定目标。本轮所用目标及正式顺序预先封存。

外部 Alexandria 3D PBE；已用 {ts['pages']} 份官方响应，{ts['unique_records']} 个去重 ID。P26 用过的 64 条 ID 一律排除。历史组成上比较 FP32 形成能 ±1e-4 eV/atom、引用 CIF 身份和双方 StructureMatcher。训练及词表元素未覆盖列 C 并排除。A/B 的保守资格为 {ts['available']}；Pilot {scopes['pilot']}、正式 {scopes['test']}。判为 B 的目标以已核查历史数据为准。参考标签来自外部源，不是本轮生成结构的 DFT。API 数据版本保留 immutable_id、last_modified、响应 SHA；未进行固定分片成员认证。

[逐来源覆盖](../manifests/historical_coverage.csv) · [历史条件行](../manifests/historical_target_conditions.csv) · [目标接纳与排除](../manifests/target_admission_ledger.csv) · [冻结目标](P116_Test_Set_Manifest.csv) · [Alexandria 数据](https://alexandria.icams.rub.de/datasets.html)。
""")

def paired(stage):
    root=D/stage
    rec=read(root/"generation_receipt.json")
    assert sha(root/"generated.json")==rec["generated_sha256"]
    source=read(M/f"{stage}_requests.json")
    byreq={r["request_id"]:r for r in source}
    allr=read(root/"generated.json")
    index={r["record_id"]:r for r in allr}
    assert len(index)==len(allr)==2*len(source)
    expected={j+":"+r["request_id"] for r in source for j in ("C0","C2")}
    assert expected==index.keys()
    for r in allr:
        ref=byreq[r["request_id"]]
        for key in ("training_seed","sampling_seed","prompt","condition","rng","tape_sha256","target_id","composition"):
            assert r[key]==ref[key],key
    pools={}
    for pool in read(root/"pools.json"):
        x0=index[pool["rows"][0]["id"]]
        key=x0["training_seed"],pool["target_id"]
        expected_sampling=x0["sampling_seed"]
        assert expected_sampling==pool["seed"]
        assert len(pool["rows"])==8
        for draw,r in enumerate(pool["rows"]):
            src=index[r["id"]]
            assert (src["draw_index"],src["sampling_seed"],src["training_seed"],src["target_id"])==(draw,expected_sampling,key[0],key[1])
            assert r["policy"]==pool["policy"]
        assert pool["policy"] in ("C0","C2")
        z=pools.setdefault(key,{})
        assert pool["policy"] not in z
        z[pool["policy"]]=pool
    assert all(set(v)=={"C0","C2"} for v in pools.values())
    assert len(pools)*8==len(source)
    return pools,index

def estimates(raw,selected,tgt,seeds):
    rng=np.random.default_rng(1152026)
    n=len(tgt)
    boots=rng.multinomial(n,np.repeat(1/n,n),size=20000).astype(float)
    signs=(2*rng.integers(0,2,size=(20000,n))-1).astype(float)
    groups=[defaultdict(dict),defaultdict(dict)]
    for r in raw:
        groups[0][r["seed"],r["target"]][r["decode"]]=r
    for r in selected:
        groups[1][r["seed"],r["target"]][r["cell"]]=r
    results=[]
    for j,(layer,vectors,fields) in enumerate((
        ("pool",{"C2−C0":{"C2":1,"C0":-1}},(*FIELDS,"eligible_n")),
        ("selected",VECTORS,FIELDS),
    )):
        for contrast,weights in vectors.items():
            for metric in fields:
                values=entry_array(groups[j],metric,weights,tgt,seeds)
                r=block_estimate(*values,boots,signs)
                results.append(dict(layer=layer,contrast=contrast,metric=metric,seed_ids=seeds,**r))
    annotate_holm([x for x in results if x["contrast"] in ("B−A","D−C") and x["metric"]=="geometry"])
    annotate_holm([x for x in results if x["contrast"]=="Interaction" and x["metric"] in ("valid","unique_ratio","geometry")])
    return results

def summarize(raw,selected):
    return mean_rows(raw,"pool")+mean_rows(selected,"cell")

def decision(effects):
    rows={(x["contrast"],x["metric"]):x for x in effects}
    c=rows["C2−C0","valid"]
    c2=c["n"] and c["ci95"][0]>0
    checks={}
    for contrast in ("B−A","D−C"):
        row=rows[contrast,"geometry"]
        unique=rows[contrast,"unique_ratio"]
        g=row["n"] and row["relative"] is not None and row["relative"]>=.10 and row["ci95"][0]>0 and row["holm_p"]<.05
        diffs={k:rows[contrast,k]["simultaneous_lcb_8"] for k in QUALITY}
        q=min(diffs.values())>=-.02
        quality_no_go=any(rows[contrast,k]["ci95"][1]<-.02 for k in QUALITY)
        checks[contrast]=dict(geometry=bool(g),unique=unique["ci95"][0]>=0,quality=q,quality_lcb=diffs,no_go=quality_no_go)
    q=checks["D−C"]
    state="GO" if c2 and q["geometry"] and q["unique"] and q["quality"] else (
        "STOP" if c["ci95"][1]<=0 or q["no_go"] or rows["D−C","geometry"]["ci95"][1]<=0 else "CONDITIONAL GO")
    return dict(status=state,C2_valid=bool(c2),D4=checks,
                no_claimed_positive_interactions=[k for k in ("valid","unique_ratio","geometry")
                  if rows["Interaction",k]["holm_p"]>=.05 or rows["Interaction",k]["delta"]<=0])

def compute(stage,raw,selected):
    root=D/stage
    rec=read(root/"generation_receipt.json")
    lease=read(M/f"{stage}_lease.json")
    records=read(root/"generated.json")
    c={}
    for decode in ("C0","C2"):
        batches=[x for x in rec["timings"] if x["decode"]==decode]
        elapsed=sum(x["sampling_seconds"] for x in batches)
        times=[r["completion_s"] for r in records if r["policy"]==decode]
        c[decode]=dict(sampling_s=elapsed,amortized_gpu_h=lease["gpu_h"]*elapsed/sum(x["sampling_seconds"] for x in rec["timings"]),
                     requests=len(times),p50_s=float(np.median(times)),p95_s=float(np.quantile(times,.95)))
    cost=[]
    stage_cpu=(read(root/"evaluation/work/geometry_receipt.json")["seconds"]+
          max(read(root/"evaluation/work"/k/"receipt.json")["wall_s"] for k in ("p0","alignn"))+
          read(root/"metric_receipt.json")["seconds"])
    for cell,(decoder,selector) in CELLS.items():
        g=c[decoder]
        ss=[x for x in selected if x["cell"]==cell]
        valid=round(sum(x["valid"]*3 for x in ss)); distinct=round(sum(x["unique_ratio"]*3 for x in ss))
        cost.append(dict(cell=cell,decoder=decoder,selector=selector,**g,cif=valid,pooled_within_seed_unique=distinct,
           gpu_s_per_cif=g["amortized_gpu_h"]*3600/valid if valid else None,
           gpu_s_per_within_seed_unique=g["amortized_gpu_h"]*3600/distinct if distinct else None,
           cif_per_sampling_min=valid/g["sampling_s"]*60,
           cif_per_amortized_end_to_end_min=valid/(g["sampling_s"]+stage_cpu/2)*60,
           selector_s=sum(x["seconds"] for x in ss)))
    emit(root/"compute.csv",cost)
    return dict(lease_gpu_h=lease["gpu_h"],shared_cpu_wall_seconds=stage_cpu,arms=cost)

def fmt(x):
    return "—" if x is None else f"{x:.5f}"

def format_cells(groups):
    table=["| 池/臂 | 槽位分母 | CIF 解析 | 原生图合法 | 合理 CIF | 形成能代理命中 | 带隙参考代理命中 | 联合代理命中 | 唯一有效结构 | 平均同组成距离 | 中位距离 | 最近邻距离 | 簇覆盖 | 最大簇 |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for g in groups:
        n=g["slots"]
        ratios=" | ".join(f"{g['counts'][k]} ({g['counts'][k]/n:.2%})" for k in ("parsed","native","valid","eform_hit","gap_hit","joint"))
        table.append(f"| {g['label']} | {n} | {ratios} | {g['unique_ratio']:.2%} | {fmt(g['geometry'])} | {fmt(g['median_pairwise'])} | {fmt(g['nearest'])} | {g['cluster_coverage']:.2%} | {g['max_cluster_share']:.2%} |")
    return "\n".join(table)

def stats_rows(eff):
    wanted={("C2−C0","valid"),("D−C","geometry"),("B−A","geometry"),("D−C","unique_ratio"),
            ("B−A","unique_ratio"),("D−A","valid"),("D−A","joint"),("D−A","unique_ratio"),("D−A","geometry"),
            *(("Interaction",x) for x in ("valid","unique_ratio","geometry"))}
    lines=["| 比较 | 指标 | 差 | 相对变化 | 目标配对 95% CI | 逐训练 seed 差 | 训练 seed SD | Holm p |",
           "| --- | --- | ---: | ---: | --- | --- | ---: | ---: |"]
    for r in eff:
        if (r["contrast"],r["metric"]) not in wanted or not r["n"]:continue
        l,u=r["ci95"]
        delta=", ".join(fmt(x) for x in r["by_seed"])
        rel="—" if r["relative"] is None else f"{r['relative']:+.2%}"
        holm=fmt(r.get("holm_p"))
        lines.append(f"| {r['contrast']} | {r['metric']} | {r['delta']:+.5f} | {rel} | [{l:+.5f}, {u:+.5f}] | {delta} | {fmt(r['seed_sd'])} | {holm} |")
    return "\n".join(lines)

def analyze(stage):
    root=D/stage
    pools,ids=paired(stage)
    raw,selected,ledger,_=select(pools)
    emit(root/"pools_by_target_seed.csv",raw)
    emit(root/"selected_by_target_seed.csv",selected)
    emit(root/"selection_ledger.csv",ledger)
    save(root/"selection_rows.json",selected)
    targets=read(M/f"{stage}_targets.json")
    categories={q["target_id"]:q["category"] for q in targets}
    seeds=sorted({s for s,_ in pools})
    effs={};tables={};per_seed=[]
    for label in ("all","A","B"):
        t=sorted(k for k,v in categories.items() if label=="all" or label==v)
        ars=[r for r in raw if r["target"] in t]
        sel=[r for r in selected if r["target"] in t]
        effs[label]=estimates(ars,sel,t,seeds)
        tables[label]=summarize(ars,sel)
        for s in seeds:
            for x in summarize([r for r in ars if r["seed"]==s],[r for r in sel if r["seed"]==s]):
                per_seed.append(dict(stratum=label,training_seed=s,**x))
    save(root/"summary.json",tables)
    save(root/"effects.json",effs)
    emit(root/"effects.csv",[dict(stratum=k,**r) for k,v in effs.items() for r in v])
    emit(root/"per_seed.csv",per_seed)
    meter=compute(stage,raw,selected)
    state=decision(effs["all"])
    sections="\n\n".join(f"## {label}\n\n{format_cells(table)}" for label,table in tables.items())
    if stage=="pilot":
        reasonable=sum(round(x["valid"]*8) for x in raw)
        coverage=sum(x["finite_evaluator_triple"] for x in raw)/reasonable if reasonable else 0.
        t=read(M/"pilot_lease.json")["seconds"]
        cfg=read(M/"experiment_lock.json")
        prior=read(H/"attempt_001/manifests/pilot_lease.json")["seconds"]
        projected=prior+t*(1+1.35*cfg["panels"]["test"]["requests"]/cfg["panels"]["pilot"]["requests"])
        passed=coverage>=.90 and projected<=cfg["new_gpu_caps"]["total_seconds"]
        save(M/"pilot_gate.json",dict(status="PASS" if passed else "STOP",n=len(targets),seeds=seeds,requests=len(ids),
          coverage=coverage,projected_total_gpu_s=projected,actual_pilot_gpu_s=t,failed_first_attempt_gpu_s=prior,efficacy_used_for_gate=False))
        md("Pilot_Results",f"""# P116 Pilot 工程门

32 个新目标，三个冻结 checkpoint，{len(ids)} 个完整 C0/C2 请求。代理覆盖 {coverage:.2%}，持卡 {t:.2f} 秒，首次失败另计 {prior:.2f} 秒。乘 35% 余量的累计外推 {projected:.2f} 秒。工程门 **{'PASS' if passed else 'STOP'}**。无通过效应作停止/启跑依据。科学方向仅留痕。

{sections}

[工程门身份](../manifests/pilot_gate.json) · [实际成本](../data/pilot/compute.csv)。
""")
        print("P116 PILOT",passed,round(t,3),round(projected,3),coverage,flush=True)
        return passed
    md("Generalization_Results",f"""# P116 正式外部泛化

{len(targets)} 个彼此不同的约化组成条件，三个冻结训练 seed。两解码臂各 {len(ids)//2:,} 个请求，最终四组同池配对，每组 {len(targets)*len(seeds)*3:,} 输出槽。A 与 B 各自证据范围见目标审计。D4 不额外生成候选。只有代理和结构合法性/几何多样性纳入结论。

{sections}

## 成本

当次 GPU 持卡 {meter['lease_gpu_h']:.6f} GPU·h；重构及共享 CPU 后端关键路径 {meter['shared_cpu_wall_seconds']:.1f} 秒。各部署单元计共享池的完整份额，按该单元采样秒分摊 GPU 持卡开销，CPU 共享结尾仅提供分摊估计。以目标×训练 seed 池内去重数估算单位唯一结构 GPU 成本。P50/P95 为 GPU 请求进队到终态。目标、CPU 时间安排和历史不同，不宣称端到端加速。

[逐单元完整开销](../data/test/compute.csv) · [逐 seed 输出](../data/test/per_seed.csv) · [逐池数据](../data/test/pools_by_target_seed.csv) · [选择账本](../data/test/selection_ledger.csv)。
""")
    power=read(M/"admission_totals.json")
    stats="\n\n".join(f"## {k}\n\n{stats_rows(v)}" for k,v in effs.items())
    md("Statistics",f"""# P116 配对统计

使用冻结 P115 目标差 SD，预设真实改善衰减一半的 80% 规划需要 {power['n_power']} 个目标，向上至 {len(targets)}。分层结果探索，单独 A/B 样本量更小。目标按区组重抽并保留三个训练 seed；置信区间反映目标变化，逐 seed 方向/SD 反映所用历史权重。重复 20,000 次。质量过门用 Bonferroni .05/8 单侧同时下界，几何主检验与交互家族各自 Holm。效应表的比例用 0–1 表示。历史 P115 效应不等于本轮先验真值。

{stats}

质量同时下界（差值，−0.02 界）{state['D4']}。

[预先功效表](../manifests/power_from_P115.csv) · [全量统计和种子区间](../data/test/effects.csv)。
""")
    md("GO_STOP_Decision",f"""# P116 GO / STOP

**{state['status']}**。C2 候选池合理率门为 {state['C2_valid']}。D4 两候选池的多样性、唯一性与质量门见 [统计](P116_Statistics.md)。目标泛化范围为冻结外部 Alexandria 窗口和审计覆盖内未见组成，未见元素不适用。P117 物理结论另立，不改变 P115 代理结果。
""")
    save(M/"decision.json",state)
    print("P116 TEST",state,flush=True)
    return True

if __name__=="__main__":
    if sys.argv[1]=="history":reports_history()
    else:raise SystemExit(not analyze(sys.argv[1]))
