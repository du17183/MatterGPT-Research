"""Build the P123 release tables from the run receipts."""
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from edges123 import ROOT, emit, records

def read(path):
    return json.loads((ROOT/path).read_text())

def write(n,s):
    (ROOT/n).write_text(s.strip()+"\n")

def table(head, body):
    return "\n".join(["| "+" | ".join(head)+" |","| "+" | ".join(["---"]*len(head))+" |",
         *["| "+" | ".join(str(x) for x in r)+" |" for r in body]])

def pct(x):return f"{x:.2%}" if x is not None else "—"
def n(x):return f"{x:.4f}" if x is not None else "—"
def c(a):return f"[{n(a[0])}, {n(a[1])}]" if a else "—"

def count_representations(scopes):
    out = []
    for r in scopes:
        f={k:r[k] for k in ("scope","basis","split","graphs","nodes")}
        e=r["canonical_edges"]
        d=r["B3_populated_valid_pairs"]
        variants=[
          ("raw/parse_no_fix",r["raw_edges"],r["raw_edges"],r["raw_nonzero"],0,0,r["zero_self_raw"]),
          ("native_fix/Net",r["native_fixed_edges"],r["native_fixed_edges"],r["nonzero"]+r["native_signed_self_excess"],
             r["raw_edges"]-r["native_fixed_edges"],0,r["zero_self_canonical"]),
          ("exact_normalized_valid",e,e,r["nonzero"],r["raw_edges"]-e,0,0),
          ("B1_endpoint_only",e,0,0,0,0,0),
          ("B2_coalesced_endpoint",r["pairs"],0,0,0,e-r["pairs"],0),
          ("B3_populated_pair_slots",r["B3_populated_pairs"],0,0,0,2*(e+r["zero_self_canonical"])-r["B3_populated_pairs"],r["zero_self_canonical"]),
          ("I01_T_attention_all_real_slots",r["T_attention_slots"],0,0,0,0,0),
          ("I01_GNN_active_neighbor_slots",r["GNN_mask_pairs"],0,0,0,0,0),
          ("I01_no_edge_nonzero_populated_slots",0,0,0,0,0,0),
          ("B4_directed_batch",r["B4_directed_rows"],r["B4_directed_rows"],2*r["nonzero"],0,0,0)]
        for rep,rows,explicit,nonzero,dropped,merged,zloop in variants:
            out.append(f|dict(stage=rep,rows=rows,integer_label_rows=explicit,nonzero_image_rows=nonzero,
               removed_rows_vs_prev_relevant_raw_stage=dropped,merged_vs_relevant_direction_layer=merged,zero_loop_rows=zloop,
               undirected_periodic_pairs=r["pairs"],true_multi_pairs=r["multi_pairs"]))
    emit(ROOT/"P123_Representation_Counts.csv",out)

def stratified():
    data=records(ROOT/"data/geometry_error_pairs.csv")
    bins=(("1",1,1),("2",2,2),("3–4",3,4),("5–8",5,8))
    bands=("all","1–4","5–8","9–12","13–20")
    rows=[]
    for fold in ("train","validation","test"):
        for band in bands:
            for label,lo,hi in bins:
                pool=[r for r in data if r["fold"]==fold and (band=="all" or band==r["stratum"]) and lo<=int(r["max_mult"])<=hi]
                if not pool:continue
                d=dict(fold=fold,node_band=band,max_mult_band=label,n=len(pool),E2=len({r["e2"] for r in pool}))
                for y in ("stage1_rms","stage2_rms","I01_rms","stage1_spd","I01_spd"):
                    yv=[float(r[y]) for r in pool if r.get(y)]
                    d[y+"_mean"]=float(np.mean(yv)) if yv else None
                    d[y+"_median"]=float(np.median(yv)) if yv else None
                    d[y+"_n"]=len(yv)
                rows.append(d)
    emit(ROOT/"data/multiplicity_error_strata.csv",rows)
    return rows

def main():
    census=read("data/census.json")
    eng=read("data/engineering.json")
    gg=read("data/geometry_summary.json")
    pyg=read("data/pyg_batch.json")
    gfn=read("data/GFN_archived_diagnostic.json")
    actual=read("P123_Toy_Graph_Results.json")[-1]
    scope=census["scopes"]
    count_representations(scope)
    strata=stratified()
    u={(r["scope"],r["basis"],r["split"]):r for r in scope}
    cohort=u["P120","E2_representatives","all"]
    old=u["I01_certified","E2_representatives","all"]
    test=u["I01_certified","E2_representatives","test"]
    body=[]
    for key in (("P120","raw_rows"),("P120","E2_representatives"),("I01_requests","raw_rows"),("I01_certified","E2_representatives")):
        for f in ("all","train","validation","test"):
            r=u[key+(f,)]
            body.append([key[0],key[1],f,r["graphs"],r["raw_edges"],r["pairs"],r["multi_pairs"],
                pct(r["multi_edge_ratio"]),r["graphs_with_multi"],r["self_images"],r["max_mult"],n(r["mean_multiplicity_all"]),
                n(r["mean_multiplicity_multi"]),pct(r["nonzero_translation_ratio"])])
    write("P123_Multi_Edge_Analysis.md",f"""
# P123 周期多重边实际分布

源 25,225 行均重新从未压缩的 SLICES token 三元组读取并作 SHA 绑定。封存 E2 类主统计为 **{cohort['graphs_with_multi']:,}/{cohort['graphs']:,}（{pct(cohort['graphs_with_multi']/cohort['graphs'])}）** 的图含多重边，按端点对的比例为 **{pct(cohort['multi_edge_ratio'])}**。只计非自身节点对时 {cohort['graphs_with_nonself_multi']:,} 个图仍含多重边。本次数据含很多多重边；原源不代表整个生成空间。

{table(['队列','聚合口径','划分','图数','原边数','有效端点对','其中多边对','多边对占比','含多边图','周期自镜像边','最大重数','平均重数','多边对内均值','非零边占比'],body)}

P120 与 I01 的主表按各自 E2 划分报告，禁止把两队列叠加成总样本。P120 的 8 个冻结图同构比较留作未决；I01 500 个原图没有同桶超限。已认证 I01 持出 {test['graphs_with_multi']}/{test['graphs']} 含多边。原始语料的完全重复超额、双向重复超额和零自环均为 0，体现这两套源已经用无向边形式写出。显式反向同存比例为 0% 是存储口径，所有在 B4 生成的反向行均对合格。玩具夹具另覆盖源数据未出现的 B/C/D 类。

晶系、原子数 1–20、解码的空间群和逐约化组成均在 CSV 独立分层，少数组不作估计。逐方向 ±x 等分布依赖输入基和端点方向。已附原始及规范两种统计。

[全部分层](P123_Multi_Edge_Statistics.csv) · [逐分量平移](P123_Translation_Distribution.csv) · [逐图账本](data/per_graph.csv) · [完整压缩账本](data/all_raw_and_canonical_edges.jsonl.gz) · [可读样例](P123_Examples.jsonl)。
""")
    write("P123_Data_Pipeline_Audit.md",f"""
# P123 Batch 与表示工程审计

原生 strategy 4 对 **{eng['native_n']}** 条回放核对了有序原始边、全五列去重、Net 多边保真。语料统计的其余输入使用等价的纯 CPU 解析并与历史 P10 的规范输出核对。I01 495 条全部按原源 SHA/身份重连，314/76/105 划分保持冻结。验证了 I01 实际 CPU 特征 Batch 的形状为 {eng['feature_batch_shape']}；495 个图均在预处理后仅有端点槽和 padding。C2、I01 训练和模型权重未写。

在 495 个认证图上，有效原始无向边 **{old['canonical_edges']:,}**，B1 只去标签仍同数量，B2 仅余 **{old['pairs']:,}** 无向端点对，B3 汇总为 **{old['B3_populated_pairs']:,}** 个有向非空槽，B4 明确生成 **{eng['batch_edges']:,}** 条独立有向记录。其余稠密注意力槽为模型节点对的输入结构，各臂并不会分配一条真实图边给每个槽。GNN 实际邻居有效槽（含计算自环）为 {old['GNN_mask_pairs']:,}。DGL 本环境未发现；I01 从未使用 PyG 或 DGL。实际 PyG {pyg['version']} 批回读逐位相等。额外调用 coalesce 后变为 {pyg['coalesce_rows']:,} 条，极小例的 +x 和 −x 被求和为零。

B4 使用 CPU int64 的 edge_index（2,E）、edge_attr（E,3）、reverse_index（E）与 graph ptr。复验 reverse[reverse[e]]=e，反向端点交换，标签取负，还原和节点边界逐图一致。图归约后的 sum/mean/max 只扩展网络感受野，最终表示可逆性需要特定编码保证。本轮没有训练或调用新模型权重验证 end-to-end 批特征。
 
[按 scope 和划分的各步数目](P123_Representation_Counts.csv) · [真实批](data/B4_edges_cpu.npz) · [PyG 测试](data/pyg_batch.json) · [原生重放](data/native_parser_replay.csv)。
""")
    w=gg["rank"]["test"]
    q=gg["rank"]["all"]
    write("P123_Information_Loss_Report.md",f"""
# P123 信息丢失与几何后果

**I01 的 B3 映射是非单射。** 在固定相同节点、端点、精确每端点的边数、F0/H0 时，两个非同构周期图的 I01 读取张量逐位相同，边向量方向不同。给相同的各向异性晶胞后长度相差 {actual['max_length_gap_A']:.5f} Å。任何只看这些张量的下游网络都会收到相同输入。完整 B4 可直接区分；普通 B1 和 B2 都无法区分。

**树坐标规约是另一处可确认的问题。** P6 弧的真实回执 {eng['p6_chart_check']['n']} 对中，原标签和树坐标直接混用全部偏离真实弧。施加确定性树 switching 后最大绝对差 {eng['p6_chart_check']['max_with_switch']:.3g}。在 {q['n']} 条已注册的 Stage 1 数据上，{q['cases_shifted_lengths']} 条的至少一个 I01 式初始边长受到该标签/规约混合影响。归入持出的为 {w['cases_shifted_lengths']}/{w['n']}。本轮只确认输入计算不同，不重新裁决 I01 分数或推断具体因果贡献。

**真实边确有可度量的区别。** 在全 I01 495 条的 {q['bundles']:,} 个周期多边端点对中，{q['length_affected_gt005']:,} 个组内真实长度极差 >0.05 Å；持出为 {w['length_affected_gt005']}/{w['bundles']}。这仅度量标量长度，长度相等的平行镜像仍可能方向不同。对真实坐标和同一组给定长度的晶胞方程，持出上全边 B4 相对按端点均值方程 B3 在 {w['oracle_ref']['B3_mean_equation']['B4_strictly_more_rank']}/{w['n']} 图中增加可辨识维度；换成仅 Stage 1 坐标为 {w['stage1']['B3_mean_equation']['B4_strictly_more_rank']}/{w['n']}。均值方程已获各边二阶统计，作为强降维几何对照，不等同 I01 的 B3 输入。

设 a=f_j+t-f_i，定义 \(x(a)=(a_x^2,a_y^2,a_z^2,2a_xa_y,2a_xa_z,2a_ya_z)\)，则 \(l_e^2=x_e\,g\)，其中 g 为 G 的六个独立元。B2 每组只取首边，B3-mean 将同组的 \(x_e,y_e\) 均值组成一行，B4 保留全部方程。如果实际目标仅为二次残差，可以按端点保留完整二阶充分统计 \(\sum x_e^Tx_e,\sum x_e^Ty_e,\sum y_e^2\)，无需假定只有逐边神经 token 才能保留信息。该线性代数结论不外推至原生 SLI2Cry 的全部目标或跨步交互。

[控制反例](P123_Toy_Graph_Results.json) · [P6 弧验证](data/P6_tree_gauge.csv) · [逐图秩、长度、正定性](data/geometric_information.csv)。
""")
    rank=[]
    for typ in ("oracle_ref","stage1"):
        for ar,v in w[typ].items():
            rank.append([typ,ar,n(v["mean_rank"]),f"{v['full_rank']}/{w['n']}",v["B4_strictly_more_rank"],
                         f"{v['spd_valid']}/{w['n']}",n(v["median_spd_error"])])
    assoc=[[r["covariate"],r["outcome"],r["level"],r["n"],r["n_E2"],n(r["rho"]),c(r["CI"])] for r in gg["primary"]]
    nn=[[r["max_mult_band"],r["n"],n(r["stage1_rms_mean"]),n(r["stage2_rms_mean"]),
         n(r["I01_rms_mean"]),n(r["I01_spd_mean"])]
        for r in strata if r["fold"]=="test" and r["node_band"]=="all"]
    other=records(ROOT/"data/geometry_association.csv")
    rr=next(x for x in other if (x["fold"],x["covariate"],x["outcome"],x["level"])==("test","ratio_multi","stage1_rms","adjust_nodes"))
    v0=gfn["split"]["all"];v1=gfn["split"]["test"]
    write("P123_Geometry_Error_Association.md",f"""
# P123 真结构分组误差、可辨识性与边界

## 真实持出相关性

输入 495 例全部有原生端点的坐标及晶胞误差。学习模型仅复用 105 条冻结测试端点，训练/校准缺值保留。Spearman 的 95% 区间采用 E2 图组重抽 2,000 次，节点数调整基于 1–4/5–8/9–12/13–20 分层的秩中心化。相同完整纹理不重复为独立组。

{table(['变量','终点','统计','结构','图组','ρ','95% CI'],assoc)}

多边比例与 I01 坐标 RMS 负相关；原生 Stage 1 同方向且约 {float(rr['rho']):.3f}，说明这种关系可能反映图规模以外的几何规律、构图或初值难度。多边比例与 SPD、与 I01 相对关闭边特征臂的配对坐标差均没有方向明确的 CI。该相关性无法证明保留多边会使误差降低。按图规模的子层、原生 Stage 2 与自镜像变量另有完整表，小层或常量层只作描述。

{table(['最大端点重数','持出样本','Stage 1 坐标 RMS','Stage 2 坐标 RMS','I01 坐标 RMS','I01 SPD'],nn)}

## 同图同长度数据的可辨识性

同持出 105 个完整标签，逐个使用和校验离散图见证，对 Stage 1 坐标先校正树规约。下表把带真值坐标和只有原生 Stage 1 坐标分开。**两者都直接输入真实参考边长，属于 Oracle。** 同一组是否能在六个晶胞度量维度上可辨的是机制量。SPD 误差中位数仅来自输出 SPD 合法的子集，分母随方法变化；不把中位数单独当成配对优势。

{table(['坐标来源','B2/B3/B4','均秩','秩=6','B4 秩严格更高','合法 SPD','合法子集 SPD 中位误差'],rank)}

## 已存 GFN-FF 边长诊断

额外用 P6 留存的 GFN-FF 目标，未以真实边长作特征。48 个上下文上，B4 SPD 误差中位数 {n(v0['median']['B4_all'])}、B3-mean {n(v0['median']['B3_mean_equation'])}、原始 Stage 1 {n(v0['median']['orig'])}。B4 仅 {v0['B4_beats_native_init']}/48 优于原生初值，{v0['B4_beats_B3']}/48 优于 B3。持出 8 个，B4 中位数较低但逐案仅 {v1['B4_beats_native_init']}/8 优于原生，{v1['B4_beats_B3']}/8 胜 B3。小样本和有限的简化度量求解不足以确认真实质量增益。未新增力、能量、弛豫和 DFT。

[各图输入和终点](data/geometry_error_pairs.csv) · [全部 Spearman、分层和区间](data/geometry_association.csv) · [规模×最大重数](data/multiplicity_error_strata.csv) · [秩与长度原始输出](data/geometric_information.csv) · [已存物理目标诊断](data/GFN_archived_diagnostic.csv)。
""")

if __name__=="__main__":
    main()
