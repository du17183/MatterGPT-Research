"""Render complete paired endpoints and the distinct DFT gate."""
from collections import Counter,defaultdict
import csv
from pathlib import Path

from scipy.stats import spearmanr
from pymatgen.core import Structure
import numpy as np

from io111 import emit,read,save,sha
from relax117 import fits,P13,WEIGHT,WEIGHT_SHA

H=Path(__file__).resolve().parents[1]
def report(name,txt):
    (H/f"P117_{name}.md").write_text(txt.strip()+"\n")

def boot(x):
    if len(x)<2:return None
    x=np.asarray(x,dtype=float)
    rng=np.random.default_rng(1172026)
    return np.quantile(x[rng.integers(0,len(x),size=(20000,len(x)))].mean(1),[.025,.975]).tolist()

def main():
    rows=read(H/"data/result.json")
    t=read(H/"manifests/timing.json")
    panel=read(H/"manifests/panel.json")
    good=[r for r in rows if r["status"]=="CONVERGED"]
    errors=Counter(r["status"] for r in rows)
    parsed=list(csv.DictReader((H/"data/structure_checks.csv").open()))
    p_ok=[r for r in parsed if r["parse"]=="True"]
    group={r["id"]:r["structure_group"] for r in p_ok}
    pbc_short=sum(float(r["min_A"])<.65 for r in p_ok)
    report("Structure_Validation",f"""# P117 已冻结 CIF 的独立结构检查

{len(p_ok)}/{len(rows)} 个可解析，周期晶胞与占位同一合同。{pbc_short} 个最短周期距离小于 0.65 Å，双向 StructureMatcher 代表簇 {len(set(group.values()))}。各 CIF 的晶胞长度、体积每原子、元素、最短周期像、空间群、错误和代表簇详见 [逐结构检查](data/structure_checks.csv)。此处是分层抽样，不报告为总体有效率或新颖性。

[分层与短缺](manifests/panel.json) · [抽样合同](P117_Relaxation_Protocol.md)。
""")
    report("Potential_Audit",f"""# P117 独立 MLIP

原始 MatterSim 5M 权重 {WEIGHT_SHA}。本地文件 {WEIGHT}。运行包 1.2.3、原权重 v1.0.0、FP32 CPU、无 TF32。固定 Git 提交 e59b088ee621cafe0df1b399a27299f3e9092ede 的官方模型与 MIT 许可。MatterSim 作者报告训练与验证覆盖广泛温压下的第一性原理构型（报道范围 0–5000 K、压力最高 1000 GPa），当前代码接收原子序数到 Z=94，对罕见组合、相变、磁序和动力学稳定性没有本队列认证。原 D4 用 NequIP-OAM-L 门/评分（权重 d5471e528161b67b74391917e190aefcac87b4dc8650eb7b2af4ec56aa6bd04e）及 ALIGNN 报告属性；MatterSim 权重和拟合模型独立，公开来源的数据可能重叠，统计或物理完全独立性无法认证。结果只覆盖抽样中的结构和本次弛豫设置。

加载沿用 P13 已核验唯一缺失的确定性系数缓冲 `sbf.coef`，全部可训练参数经过校验。 [加载日志](logs/) · [历史加载证据]({P13}/audit/model_audit.md) · [作者一手方法与训练范围](https://arxiv.org/abs/2405.04967) · [固定模型卡](https://github.com/microsoft/mattersim/blob/e59b088ee621cafe0df1b399a27299f3e9092ede/MODEL_CARD.md)。
""")
    grouped=defaultdict(dict)
    for r in rows:
        if r["pair"]:
            grouped[r["pair"]][r["role"]]=r
    pairs=[]
    for id,arms in grouped.items():
        a,b=arms["D2"],arms["D4"]
        both=a["converged"] and b["converged"]
        post_same=None
        if both:
            post_same=fits(Structure.from_file(H/a["relaxed_cif"]),Structure.from_file(H/b["relaxed_cif"]))
        pairs.append(dict(pair=id,source=a["source"],target=a["target"],training_seed=a["seed"],composition=a["composition"],
                          D2=a["id"],D4=b["id"],D2_status=a["status"],D4_status=b["status"],paired_converged=both,
                          matched_before=group.get(a["id"])==group.get(b["id"]),matched_after=post_same,
                          D4_minus_D2_Ebefore=b["before_E_eV_atom"]-a["before_E_eV_atom"] if both else None,
                          D4_minus_D2_Eafter=b["after_E_eV_atom"]-a["after_E_eV_atom"] if both else None,
                          D4_minus_D2_P0=b["P0"]-a["P0"] if a["P0"] is not None and b["P0"] is not None else None,
                          D4_minus_D2_ALIGNN_eform=b["formation_energy_proxy"]-a["formation_energy_proxy"] if a["formation_energy_proxy"] is not None and b["formation_energy_proxy"] is not None else None,
                          D4_minus_D2_Fafter=b["after_Fmax_eV_A"]-a["after_Fmax_eV_A"] if both else None,
                          D4_minus_D2_Xrms=b["nonaffine_rms_displacement_A"]-a["nonaffine_rms_displacement_A"] if both else None,
                          D4_minus_D2_failure=int(not b["converged"])-int(not a["converged"]),
                          D4_minus_D2_anomaly=int(b["hard_anomaly"])-int(a["hard_anomaly"])))
    emit(H/"data/paired_quality.csv",pairs)
    dft=read(H/"manifests/dft_decision.json")
    n=dft["accepted_pairs"]
    dft_scientific=dft["status"]=="PASS"
    dft_rows=dft["paired_scf"]
    dft_blame=f"DFT {dft['status']}：{dft['reason']}。{dft['piloted_scf_runs']} 个单点任务，最高设置完成 {n} 对，{dft['actual_CPU_h']:.3f} 实测 CPU·h，未完整计时 {dft['unmetered_runs']} 个任务。"
    if dft_scientific:
        qualified={p["pair"]:p for p in pairs}
        agreement=[]
        for f in ("Eafter","P0","ALIGNN_eform"):
            mapped=[(r["D4_minus_D2_eV_atom"],qualified[r["pair"]][f"D4_minus_D2_{f}"]) for r in dft_rows]
            meaningful=[(i,j) for i,j in mapped if j is not None and abs(i)>1e-8 and abs(j)>1e-8]
            agreement.append(f"{f} 与 DFT 排序同向 {sum(i*j>0 for i,j in meaningful)}/{len(meaningful)}")
        dft_blame+=" ".join(agreement)
    else:
        dft_blame+="正式 DFT—代理排序未完成，技术单点只作范围受限记录。"

    stats=[]
    stop=False
    for source in ("all",*panel["sources"]):
        sub=[q for q in pairs if source=="all" or source==q["source"]]
        converged=[q for q in sub if q["paired_converged"]]
        for field in ("D4_minus_D2_Ebefore","D4_minus_D2_Eafter","D4_minus_D2_Fafter","D4_minus_D2_Xrms","D4_minus_D2_failure","D4_minus_D2_anomaly"):
            scope=[q[field] for q in sub if q[field] is not None]
            if not scope:continue
            mu=float(np.mean(scope))
            interval=boot(scope)
            stats.append(dict(source=source,metric=field,n=len(scope),mean=mu,ci=interval))
            if source=="all" and interval and interval[0]>0:
                stop |= (field=="D4_minus_D2_Eafter" and mu>.1) or (field=="D4_minus_D2_anomaly" and mu>.2)
    emit(H/"data/paired_effects.csv",stats)
    table=["| 来源 | D4−D2 | 配对数 | 均值 | 95% CI |","| --- | --- | ---: | ---: | --- |"]
    for s in stats:
        table.append(f"| {s['source']} | {s['metric']} | {s['n']} | {s['mean']:+.4f} | {s['ci']} |")
    rcounts={x:dict(Counter(r["status"] for r in rows if r["role"]==x)) for x in ("D2","D4","diagnostic")}
    after=[p for p in pairs if p["paired_converged"]]
    preserved=sum(not p["matched_after"] for p in after)
    positive=sum(p["D4_minus_D2_Eafter"]>0 for p in after)
    egroup=next((s for s in stats if s["source"]=="all" and s["metric"]=="D4_minus_D2_Eafter"),None)
    e_note=(f"D4 的终态能量在 {positive}/{len(after)} 个双收敛对子中更高，均值 {egroup['mean']:+.4f} eV/atom，95% 区间 {egroup['ci']}。"
            if egroup else "双收敛对子不足，未估计终态能量差。")
    converged_summary=f"D2 / D4 两侧各自收敛 {rcounts['D2'].get('CONVERGED',0)}/{len(pairs)} 与 {rcounts['D4'].get('CONVERGED',0)}/{len(pairs)}。"

    if len(good)>2:
        ranks=spearmanr([x["before_E_eV_atom"]-x["after_E_eV_atom"] for x in good],[x["P0_error"] for x in good])
        rank_note=f"能量下降与 P0 代理误差跨队列探索相关 rho={float(ranks.statistic):.3f}，不使用此值比较不同组成绝对能量。"
    else:
        rank_note="足够的完整个案相关性未估计。"
    paired_rank=[]
    for f in ("P0","ALIGNN_eform"):
        field=f"D4_minus_D2_{f}"
        total=[(q["D4_minus_D2_Eafter"],q[field]) for q in after if q[field] is not None]
        informative=[(i,j) for i,j in total if abs(i)>1e-8 and abs(j)>1e-8]
        agrees=sum(i*j>0 for i,j in informative)
        paired_rank.append(f"{f} 与终态 MatterSim 对同组成队列的组内排序同向 {agrees}/{len(informative)}，近零或缺失 {len(after)-len(informative)}")
    report_ranks="；".join(paired_rank)
    table_text="\n".join(table)
    report("Physical_Quality_Analysis",f"""# P117 独立物理评价

封存 {len(rows)} 结构，结果 {dict(errors)}；按 D2、D4 和压力诊断分别为 {rcounts}。{len(pairs)} 对中 {len(after)} 对双收敛，双收敛对子里保留 D2/D4 各自结构身份差异 {preserved}/{len(after)}（双向 StructureMatcher 容差）。此项只描述抽样后和可收敛结构，和全分母失败率一起解释。{converged_summary} {e_note}新势能量只作相同组成内差值。{rank_note} {report_ranks}。{dft_blame}

{table_text}

CPU 墙钟 {t['wall_s']:.1f} 秒，结构 worker time 总和 {t['structure_worker_seconds']:.1f} 秒，GPU 0 h。限步和未收敛均记录，不以成功过滤分母。 [逐结构](P117_Relaxation_Results.csv) · [同组成配对](data/paired_quality.csv)。
""")
    decision="STOP" if stop else "CONDITIONAL GO"
    report("GO_STOP_Decision",f"""# P117 GO / STOP

**{decision}**。有效独立 MLIP 配对 {len(after)}/{len(pairs)}，弛豫后保持几何区分 {preserved}/{len(after)}；预设能量/硬异常 STOP 护栏触发={stop}。{converged_summary} {e_note} 当前小样本无法支持物理非劣，结构更多样时可能付出额外松弛成本。{dft_blame}结论限于固定 MatterSim 与分层抽样；不能推广到 DFT/凸包稳定性、合成性或动力学稳定性。P115 的原先代理和几何结果仍按自己的合同解释。
""")
    save(H/"manifests/decision.json",dict(status=decision,n=len(rows),counts=dict(errors),n_pairs=len(pairs),both_converged=len(after),
         distinct_after=preserved,cpu_evidence=egroup,positive_energy_pairs=positive,arm_convergence=rcounts,dft_pairs=n,dft_runs=dft["piloted_scf_runs"],dft_status=dft["status"],dft_cpu_h=dft["actual_CPU_h"],gpu_h=0))
    print(decision,len(rows),dict(errors),len(after),preserved,n,flush=True)

if __name__=="__main__":
    main()
