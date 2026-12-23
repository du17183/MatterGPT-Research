"""Build the per-direction experiment packages and evidence-linked decisions."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median
from common353 import ROOT,A,B,C,D,E,csvread,csvout,put,read

REFERENCES={
"GFN":"https://doi.org/10.1002/anie.202004239",
"SLICES":"https://www.nature.com/articles/s41467-023-42870-7",
"Vendor":"https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0",
"ASE":"https://docs.ase-lib.org/ase/optimize.html",
"Neighbor":"https://docs.ase-lib.org/ase/neighborlist.html",
"Verlet":"https://docs.lammps.org/stable/Developer_par_neigh.html",
"NequIP":"https://www.nature.com/articles/s41467-022-29939-5",
"API":"https://nequip.readthedocs.io/en/develop/api/ase.html",
"Updates":"https://doi.org/10.1137/1031049",
"Eigen":"https://geodesic.mathdoc.fr/item/NUMA_1978__31_132565/",
"Parallel":"https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf",
"FP":"https://doi.org/10.1137/0914050",
}

STOPS={
"Q01":("STOP","完整 NBF 和中心边可逐位重现。生成可行虚拟边后仍需保序合并，实测慢于历史 D09 稳定 CSR。"),
"Q02":("ENGINEERING_ONLY","同字节参数 memfd 通过 ABI 核对。原路径已可使用 OS 页缓存，四条局部差异不构成新的算法收益。"),
"Q03":("STOP","分量独立执行改变导出键角参数。保留完整 vendor 从有序 NBF 初始化。"),
"Q04":("ENGINEERING_ONLY","同 ABI 写入的输出逐位一致。即使全部省去导出成本，完整 P96 的收益上限仍约 0.02%。"),
"Q05":("STOP","原子反序编号并按相同图回映后，vendor 导出的参数多重集变动。不能仅用 E2 图同构跨请求共享该输出。"),
"Q06":("ENGINEERING_ONLY","普通 OpenMP 线程设置。在完整 P96 和固定两核吞吐中分别检验，详见全程配对及同核数结果。"),
"Q07":("STOP","删除一条双向邻接后，未接触该边的键参数也改变。局部 incidence 不能作为 vendor 总初始化的精确依赖证书。"),
"Q08":("ENGINEERING_ONLY","中心角候选与强 hash 连接输出一致，局部汇编见收益。过滤发生在全部原生角导出后。全部目标组装的原有份额约为总耗时 0.42%。"),
"Q09":("STOP","真实邻接集合一致，另 5 个歪斜、远周期移和 cutoff 边界样本核对。新顺序使同权重输出变化，且 Python 枚举的时间更长。"),
"Q10":("STOP","构造的纯周期重包裹可执行且保序。真实连续放松窗口中未观测到纯重包裹，缺少可省计算的机会。"),
"Q11":("STOP","在真实首末图里没有可以拆分的病例。候选代码只在多个无边分量时激活，零次命中。"),
"Q12":("STOP","调换同一中心的边序已产生数值差，无法保持力轨迹的精确输入合同。"),
"Q13":("STOP","冻结模型有两个卷积层。2L 感受野上界已覆盖所有观测节点，较小的局部窗口存在明确实际反例。"),
"Q14":("STOP","调整 CPU 线程后模型力/能量/应力低位发生变化。局部计时只用于反证，未执行 CPU/GPU 调度对照。"),
"Q15":("STOP","真实 Hessian 方向数值通过；负谱修补路线没有阶段加速证据。记录当次 Hessian 负模覆盖。"),
"Q16":("STOP","与正定 Cholesky 强基线同算方向，记录相邻步及回退条件。逆矩阵初建未计入时亦未获得中位收益。"),
"Q17":("STOP","一阶力应力外推在这一小组的方向和误差分别记录。没有全段 Lipschitz 上界，不能根据局部预测提前停止几何精修。"),
"Q18":("STOP","两个后端，即使按同原子对的周期像计数，也不能共用整张邻接表。规范切换不会改变该计数。"),
"Q19":("ENGINEERING_ONLY","排序候选有 60 个真实时长输入的固定道次重放。工程意义局限于模拟；尚无实测调度吞吐优势，接近已有流水线优化。"),
"Q20":("STOP","原 ASE 已检查 XYZ 与晶胞组成的联合投影力。有此证明时基线本已零步，不产生额外工作节省。"),
}

def frac(rows):
    valid=[r for r in rows if r.get("baseline_ns") and r.get("candidate_ns") and float(r["baseline_ns"])>0.]
    if not valid:return None
    return median(1-float(r["candidate_ns"])/float(r["baseline_ns"]) for r in valid)

def basis(key):
    num=int(key[1:])
    if num<=8:return ("GFN","SLICES","Vendor")
    if num<=14:return ("NequIP","Neighbor","Verlet","FP")
    if num in (15,16):return ("ASE","Updates","Eigen")
    return ("ASE","NequIP","Parallel")

def output_scope(key):
    if key=="Q06":return "native + 完整 P96 12 对 + 等两核资源实际执行"
    if key=="Q10":return "实际 NequIP 调用和 928 帧对机会筛查"
    if key=="Q11":return "90 个真实图的入口筛查，候选计算触发数 0"
    if key=="Q13":return "真实正向两次 + 模型层数与邻接包络界"
    if key=="Q19":return "使用真实请求计时重放；调度器实体未运行"
    return "真实历史请求输入状态的局部 CPU Pilot"

def main():
    with (ROOT/"manifests/directions.tsv").open(newline="") as f:
        cards=list(csv.DictReader(f,delimiter="\t"))
    sources=[D/"gfn_probes.csv",D/"nequip_probes.csv",D/"schedule_trace.csv"]
    rs=defaultdict(list)
    for filepath in sources:
        for row in csvread(filepath):
            x=dict(row,table=filepath.name)
            rs[row["id"]].append(x)
    guards=csvread(D/"full_p96_quality.csv")
    opt=csvread(D/"full_p96_effects.csv")
    q06=[x for x in opt if x["id"]=="Q06" and x["outcome"]=="wall_s"][0]
    q6gate=[x for x in guards if x["id"]=="Q06"]
    source_ids={k for k in rs}
    assert source_ids==set(STOPS),source_ids
    summary=[];refs=[];sections=[];answer=[]
    for row in cards:
        k=row["id"];local=rs[k]
        pass_=sum(x.get("passed")=="True" for x in local)
        fail=sum(x.get("passed")=="False" for x in local)
        na=len(local)-pass_-fail
        effect=frac(local)
        state,reason=STOPS[k]
        ref=tuple((x,REFERENCES[x]) for x in basis(k))
        collection=sorted({x["case_id"] for x in local})
        f=D/k
        src="pilot_gfn.py" if int(k[1:])<=8 else "resource_trace.py" if k=="Q19" else "pilot_nequip.py"
        record=dict(**row,disposition=state,reason=reason,scope=output_scope(k),records=len(local),distinct_request_keys=len(collection),
                    pass_mechanism_checks=pass_,failed_mechanism_checks=fail,nonapplicable_or_diagnostic=na,
                    median_local_time_reduction=effect,additional_GPUh=0,production_geometry="FULL_12_PAIRED" if k=="Q06" else "NOT_RUN",
                    artefacts=f"../P356_twenty_direction_pilots/{k}/GO_STOP_Decision.md")
        summary.append(record)
        refs.extend(dict(direction=k,paper=paper,url=url,checked="2026-12-09",relationship=row["historical_boundary"]) for paper,url in ref)
        info=f"{len(local)} 条记录，{pass_} 通过当前局部门，{fail} 失败，{na} 不适用或用于诊断；涉及 {len(collection)} 个记录键。"
        if effect is not None:info+=f"候选相对局部参照的计时降幅中位 {effect:.2%}。"
        if k=="Q06":info+=f" 完整 P96 变化见 [结构配对](../full_p96_effects.csv)，完整降时 {float(q06['reduction']):.2%}。"
        if k=="Q17":info+=" 外推时间不代表能够跳过一次模型。"
        if k=="Q19":info+=" 计时变化为仿真输出，非部署实测。"
        links=" · ".join(f"[{paper}]({url})" for paper,url in ref)
        defn=f"""
# {k} {row['direction']}

{row['hypothesis']}。旧方案边界见 {row['historical_boundary']}。本项使用冻结 P96 来源和 {row['reference']}。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。{output_scope(k)}。

{links}
"""
        put(f/"Algorithm.md",defn)
        put(f/"Implementation.md",f"""
# 实现

测试脚本 [源文件](../../src/{src})。输入、顺序、参数及输出按运行锁或捕获文件，计时用同一结构热状态。原生参考与候选均留在 CSV。未改变冻结输入。若真实目标条件不满足，结果明确为不适用。用途与边界为 {output_scope(k)}。
""")
        csvout(f/"Baseline_Results.csv",[{x:r[x] for x in ("id","case_id","stratum","baseline_ns","table")} for r in local])
        csvout(f/"Correctness_Results.csv",local)
        csvout(f/"Performance_Results.csv",local)
        revised=[x for x in q6gate] if k=="Q06" else [dict(id=k,scope="NOT_RUN_FULL_GEOMETRY",reason=reason)]
        csvout(f/"Geometry_Quality.csv",revised)
        put(f/"Failure_Analysis.md",f"# 失败和适用边界\n\n{reason}\n\n{info}")
        put(f/"Compute_Cost.md",f"# 资源\n\nCPU。{info} 不同结构的 wall 和每条记录的次数已保存。GPU 0 GPU·h。局部时间不含完整 P96。")
        put(f/"GO_STOP_Decision.md",f"# {k} {state}\n\n{reason}\n\n{info} [观测](Correctness_Results.csv) · [全程护栏](Geometry_Quality.csv)")
        sections.append(defn.replace("\n# ","\n## ",1).strip())
        answer.append(f"| {k} | {row['direction']} | {state} | {info} {reason} |")
    csvout(C/"P355_20_Directions_Registry.csv",summary)
    csvout(C/"P355_Related_Work_Comparison.csv",refs)
    put(C/"P355_Algorithm_Definitions.md","# 实测候选机制\n\n"+"\n\n".join(sections))
    put(C/"P355_Literature_Audit.md",f"""
# 文献和实现边界

核查日期 2026-12-09。GFN topology 的 NBF 补丁是实际锁定接口，原论文介绍力场用途，不能替代对 P96 目标的源码核查。周期邻接枚举和 Verlet 已是成熟技术，NequIP 原生计算的能量与力关联及两层卷积以冻结模型为准。BFGS 的对称低秩谱更新与逆更新有经典结果，本文这里只评估冻结精修中的适用性和开销。CPU 调度和并行设置已有工程先例。此次检索范围为最接近的机制和 upstream 源码，没有声称正式的全球查新。

"""+"\n".join(f"- [{k}]({v})" for k,v in REFERENCES.items()))
    put(C/"P355_Historical_Deduplication.md","""
# 与历史方案核对

读取重点落在 P268–P290、P291–P313、P314–P337、P338–P342、P343–P347、P348–P352 和更早 P75/P96 相关入口；按相关方向检索更早项目索引。逐条对照登记表保留已实现的最接近参照。现有 D09 作为保序 CSR，D10 为无文本调用，D11 为原顺序散列连接，D12 为周期商图原生拓扑，D13 原先移除旁观节点，D14 比较完全相同 NBF，D15 针对原生导出行，D16 同输入力应力已经共享，D17 用有皮层邻接表，D18 正定 Hessian Cholesky，D19 跨结构批处理，D20 平移子空间。普通复用、排序、旧缓存与 Stage 2 求导未作为独立候选再次推进。Q06/Q19 与成熟并行及系统调度重叠，作为工程对照。P0–P352 无关大型实验未逐个重跑。 [P337 原机制](../../P314_P337_p96_reconstruction_optimization/P337_final_report/P337_Algorithm_Definitions.md) · [逐项比较](P355_20_Directions_Registry.csv) · [检索文件](../manifests/historical_review_files.txt)
""")
    put(C/"P355_Feasibility_Analysis.md","""
# 进入条件

20 个方向按真实 P353/P354 瓶颈测试。比较 native ABI、D09/D11、原 matscipy、单线程冻结 TorchScript、ASE eigh / D18 Cholesky 和 B0–B3。功能省量上限以整程真实占比计。周期枚举比较同 shift 有向边集合及边序，角表核对 19 槽截断，目标比较使用实际 FP 规则。给定更少调用时需独立证明原 fmax、边界与失败语义保持。进入完整 pilot 的门槛采用已写定的基本质量、效应与原生参照要求。候选全部用 CPU，独立确认另有正式入口门。
""")
    put(C/"P355_GO_STOP_Decision.md","""
# P355 裁决

20 项真输入首检开展。候选已按真实瓶颈缩窄为可反驳的机制。对旧原生联合能量力、旧 skin、普通缓存和泛化调度无新算法的分支直接使用已冻结证据。
""")
    put(D/"P356_Results.md","# 20 项执行结果\n\n| 编号 | 方法 | 状态 | 证据与边界 |\n|---|---|---|---|\n"+"\n".join(answer))
    return summary
if __name__=="__main__":main()
