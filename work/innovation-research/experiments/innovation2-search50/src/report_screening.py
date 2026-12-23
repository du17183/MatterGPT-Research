"""Render the screening deck summary and include actual live endpoint receipts."""
import csv
import json
from pathlib import Path
import sys


def load(path):
    return json.loads(path.read_bytes())


def live_proof(raw):
    answers={}
    used={}
    for label in ("dense-barrier","compact-bounded"):
        corrected=raw/f"live-{label}-corrected"
        root=corrected if (corrected/"runtime.json").is_file() else raw/f"live-{label}"
        if not (root/"runtime.json").is_file():
            continue
        used[label]=root.name
        r=load(root/"runtime.json")
        pools=[]
        for d in sorted(root.glob("pool*")):
            candidate=load(d/"generation_runtime.json")
            evals=load(d/"evaluation_runtime.json")
            final=d/"pipeline_result.json"
            if final.exists():
                row=load(final)["pools"][0]
                pools.append(dict(pool=d.name,deliver_s=row["delivered"]-r["start"],generate_s=candidate["end"]-candidate["start"],
                    candidate=row["candidates"],reasonable=row["reasonable_cifs"],unique=row["unique_reasonable"],
                    selected=row["selected_ids"],selected_unique=row["selected_unique"],evaluation=evals["status"]))
            else:
                pools.append(dict(pool=d.name,evaluation=evals["status"]))
        seen=[x for x in pools if "unique" in x]
        elapsed=r["end"]-r["start"]
        answers[label]=dict(total_s=elapsed,pools=pools,unique=sum(x["unique"] for x in seen),workers=r["workers"],
                            full_reconstructed_unique_per_min=sum(x["unique"] for x in seen)*60/elapsed)
    if len(answers)==2:
        fronts=[]
        for label in answers:
            front={}
            for p in sorted((raw/f"{used[label]}-gen").glob("pool_*.json")):
                for r in load(p)["requests"]:
                    front[r["request_id"]]=(r["output_sha256"],r["rng_sha256"],r["status"])
            fronts.append(front)
        answers['true_paired_requests']=sum(k in fronts[1] and v==fronts[1][k] for k,v in fronts[0].items())
    if used:
        answers['source_runs']=used
    return answers


def summary(root):
    evidence=load(root/"reports/aggregate_evidence.json")
    with (root/"config/candidates.tsv").open() as f:
        registry={r["id"]:r for r in csv.DictReader(f,delimiter="\t")}
    with (root/"config/assessment.tsv").open() as f:
        assessed=list(csv.DictReader(f,delimiter="\t"))
    budget=[r for r in evidence["gpu_budget"] if r["baseline"] in ("branch","elastic_branch")
            and r["arm"]==("compact_prefix" if r["baseline"]=="branch" else "elastic_compact_prefix")]
    details=evidence["details"]
    p96=evidence["p96"]
    nbytes=sum(x["cif_sha_match"] for x in p96)
    a=live_proof(root/"raw")
    (root/"reports/live_evidence.json").write_text(json.dumps(a,indent=2,ensure_ascii=False)+"\n")
    txt=["# MatterGPT/SLICES 第二创新点筛选", "",
        "I07 是目前获得保留组验证的首选候选，方向为多条件晶体续写的双流 Transformer 分支缓存共享。现有论文第二创新点继续采用 B3。50 项候选逐一登记。原型、复评、数据受限和仍待实现的部分均在同一总表记录。",
        "", "## I07 的实测结果", "",
        "时间用每个组成内配对比值的中位数，再取组成间中位数。区间由组成级 bootstrap 给出。固定预留与弹性预留均使用同一原始 C2 逻辑和相同随机带。初期误开梯度记录的计时从下面的报告口径移除，原始记录存档。完整生成含缓存分配、合法约束、采样和原生解析，P96 与 D4 另行核验。",
        "", "| 工作负载 | 物理 KV 上限 | 对照 | 配对一致 | 墙钟倍率及 95% 区间 | KV 占用中位减少 |",
        "|---|---:|---|---:|---:|---:|"]
    labels={"007-reserve-memory-inference":"后段续写，固定预留",
            "007-reserve-elastic-inference":"后段续写，48-token 弹性预留",
            "007-reserve-natural-inference":"组成起步，固定预留"}
    for x in budget:
        if x['run']=='007-reserve-elastic-inference' and x['baseline']=='branch':
            continue
        l,h=x["bootstrap_95"]
        ref="共享预填、独占 KV" if x["baseline"]=="branch" else "相同弹性预留、独占 KV"
        txt.append(f"| {labels[x['run']]} | {x['budget_mib']} MiB | {ref} | {x['pair_match']}/{x['pairs']} | "
                   f"{x['median_wall_speedup']:.3f}× [{l:.3f}, {h:.3f}] | {x['median_saved_KV']:.1%} |")
    txt += ["", "固定 320 MiB 对照因需要拆批，实际峰值字节已受上限约束。向量组共享的字节收益以同批容量的 512 MiB 试验和相同 48-token 弹性预留的试验为准。160 MiB 属于压力扩展，计时区间跨越 1。所有结果来自一张 RTX 4090 和一个冻结教师权重，11 个组成为本轮开发组之外的本地保留组。",
        "", f"真实 P96 配对后，{len(p96)}/{len(p96)} 终止类别一致，{nbytes} 对 CIF SHA 一致，{len(p96)-nbytes} 对返回同类参数化结构族。此处采用抽样复核，指标分母为实际进入该审计的请求。",
        "", "## 在线交付", ""]
    delivered=("dense-barrier","compact-bounded")
    if all(kind in a and all(p["evaluation"]=="DELIVERED" for p in a[kind]['pools']) for kind in delivered):
        for kind,caption in (("dense-barrier","独占缓存、生成完成后重建"),("compact-bounded","共享缓存、限一池后压")):
            d=a[kind]
            picks=sum(x.get('selected_unique',0) for x in d['pools'])
            txt.append(f"- {caption}完成 {len(d['pools'])} 个实际池，合理唯一 CIF 合计 {d['unique']}，D4 选中唯一结构 {picks}，完整墙钟 {d['total_s']:.2f} s。")
        ratio=a["compact-bounded"]["full_reconstructed_unique_per_min"]/a["dense-barrier"]["full_reconstructed_unique_per_min"]
        txt += ["",f"两臂共有 {a['true_paired_requests']} 条生成结果配对一致。合理唯一 CIF/min 比值为 {ratio:.3f}。该对照同时变化了缓存和流水调度，范围为两个组成各一次。固定资源下正式 10% 合理唯一 CIF/min 门槛尚未独立确认。"]
    else:
        txt.append("此报告生成时，完整在线交付对照尚未返回两侧的最终 D4 收据。")
    txt+=["", "## 其他候选", "",
        "I13 的学生在三个种子上都改善了对教师形成能条件差分的拟合，参数为 10.95M 对 51.37M。合计生成 132 条，条件差分臂 native 117/132，教师 131/132。计算时间随组成、终止长度和模型而变。该结果支持继续研究模型压缩，生成质量没有通过替换门槛。",
        "",
        "I16 的周期秩修补在一个开发组成上覆盖 9 个失败，两种策略均恢复 native。P96 抽查各 4 条，秩导向交付 4 份 CIF，随机修补交付 3 份。已有 P370 也用周期图失败证据组织修补。单组成和异常目标值限制了独立创新结论。",
        "",
        f"I21 用公开的 Materials Project 能量快照复算 {details['actual_hulls']} 个参考相图。19 个相图有完整端元，已发表同组成条目的凸包值最大复算差约 {details['dft_agreement_max']:.2e} eV/atom。本轮生成结构经统一口径检验的能量条目为 0。 [Matbench Discovery 数据](https://www.nature.com/articles/s42256-025-01055-1)",
        "",
        "材料新颖性按 2,383 项可验证的本地 CIF 参考子集衡量。105 条请求中有 91 条可比较的结构末态；每个开发组成的确切同组成参考只有 1 项。91 个有效端点在松弛前后均未匹配本子库。基于完整已知库的新颖性判定尚未建立。",
        "", "## 50 项逐项证据", "",
        "| 编号 | 方向 | 状态 | 本轮证据 |", "|---|---|---|---|"]
    for row in assessed:
        n=row['id']
        r=registry[n]
        txt.append(f"| {n} | {r['name']} | {row['state']} | {row['conclusion']} [证据](../{row['evidence']}) · [文献]({r['reference']}) |")
    txt += ["", "## 复核入口", "",
            "- [实验方案及数学定义](I07_Method.md)",
            "- [50 项原始候选表](../config/candidates.tsv)",
            "- [逐项状态表](../config/assessment.tsv)",
            "- [按组成汇总的 GPU 对照](gpu_budget_summary.csv)",
            "- [P96 配对重建](p96_summary.csv)",
            "- [在线交付原始计数](live_evidence.json)",
            "- [机器校验](verification.json)"]
    (root/"reports/Innovation2_Status.md").write_text("\n".join(txt)+"\n")


if __name__=='__main__':
    summary(Path(sys.argv[1]).resolve())
