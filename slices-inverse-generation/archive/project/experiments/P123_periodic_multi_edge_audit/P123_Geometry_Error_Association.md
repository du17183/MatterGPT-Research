# P123 真结构分组误差、可辨识性与边界

## 真实持出相关性

输入 495 例全部有原生端点的坐标及晶胞误差。学习模型仅复用 105 条冻结测试端点，训练/校准缺值保留。Spearman 的 95% 区间采用 E2 图组重抽 2,000 次，节点数调整基于 1–4/5–8/9–12/13–20 分层的秩中心化。相同完整纹理不重复为独立组。

| 变量 | 终点 | 统计 | 结构 | 图组 | ρ | 95% CI |
| --- | --- | --- | --- | --- | --- | --- |
| ratio_multi | I01_rms | unadjusted | 105 | 105 | -0.5868 | [-0.7094, -0.4445] |
| ratio_multi | I01_rms | adjust_nodes | 105 | 105 | -0.3896 | [-0.5645, -0.1862] |
| ratio_multi | I01_spd | unadjusted | 105 | 105 | 0.0969 | [-0.1038, 0.2923] |
| ratio_multi | I01_spd | adjust_nodes | 105 | 105 | 0.0654 | [-0.1449, 0.2700] |
| ratio_multi | I01_minus_noedge_rms | unadjusted | 105 | 105 | 0.1047 | [-0.0920, 0.2987] |
| ratio_multi | I01_minus_noedge_rms | adjust_nodes | 105 | 105 | 0.0653 | [-0.1349, 0.2682] |
| distinct_labels | I01_rms | unadjusted | 105 | 105 | -0.1178 | [-0.3176, 0.0965] |
| distinct_labels | I01_rms | adjust_nodes | 105 | 105 | -0.2918 | [-0.4774, -0.0754] |
| distinct_labels | I01_spd | unadjusted | 105 | 105 | -0.1203 | [-0.3102, 0.0811] |
| distinct_labels | I01_spd | adjust_nodes | 105 | 105 | -0.1010 | [-0.2972, 0.1051] |
| distinct_labels | I01_minus_noedge_rms | unadjusted | 105 | 105 | 0.0424 | [-0.1567, 0.2313] |
| distinct_labels | I01_minus_noedge_rms | adjust_nodes | 105 | 105 | 0.0842 | [-0.1060, 0.2711] |

多边比例与 I01 坐标 RMS 负相关。原生 Stage 1 同方向且约 -0.456，说明这种关系可能反映图规模以外的几何规律、构图或初值难度。多边比例与 SPD、与 I01 相对关闭边特征臂的配对坐标差均没有方向明确的 CI。该相关性无法证明保留多边会使误差降低。按图规模的子层、原生 Stage 2 与自镜像变量另有完整表，小层或常量层只作描述。

| 最大端点重数 | 持出样本 | Stage 1 坐标 RMS | Stage 2 坐标 RMS | I01 坐标 RMS | I01 SPD |
| --- | --- | --- | --- | --- | --- |
| 1 | 22 | 0.0440 | 0.0306 | 0.0448 | 0.1695 |
| 2 | 29 | 0.0387 | 0.0241 | 0.0398 | 0.1992 |
| 3–4 | 45 | 0.0151 | 0.0185 | 0.0201 | 0.2713 |
| 5–8 | 9 | 0.0054 | 0.0061 | 0.0103 | 0.1789 |

## 同图同长度数据的可辨识性

同持出 105 个完整标签，逐个使用和校验离散图见证，对 Stage 1 坐标先校正树规约。下表把带真值坐标和只有原生 Stage 1 坐标分开。**两者都直接输入真实参考边长，属于 Oracle。** 同一组是否能在六个晶胞度量维度上可辨的是机制量。SPD 误差中位数仅来自输出 SPD 合法的子集，分母随方法变化。不把中位数单独当成配对优势。

| 坐标来源 | B2/B3/B4 | 均秩 | 秩=6 | B4 秩严格更高 | 合法 SPD | 合法子集 SPD 中位误差 |
| --- | --- | --- | --- | --- | --- | --- |
| oracle_ref | B2_representative | 5.4667 | 79/105 | 24 | 104/105 | 0.0000 |
| oracle_ref | B3_mean_equation | 4.4190 | 52/105 | 52 | 103/105 | 0.0000 |
| oracle_ref | B3_centroid_only | 3.6000 | 42/105 | 63 | 81/105 | 0.2132 |
| oracle_ref | B4_all | 5.9429 | 102/105 | 0 | 105/105 | 0.0000 |
| stage1 | B2_representative | 5.1143 | 66/105 | 27 | 101/105 | 0.0864 |
| stage1 | B3_mean_equation | 4.0667 | 39/105 | 57 | 99/105 | 0.0720 |
| stage1 | B3_centroid_only | 3.6571 | 35/105 | 62 | 76/105 | 0.4261 |
| stage1 | B4_all | 5.6286 | 87/105 | 0 | 103/105 | 0.0446 |

## 已存 GFN-FF 边长诊断

额外用 P6 留存的 GFN-FF 目标，未以真实边长作特征。48 个上下文上，B4 SPD 误差中位数 0.1558、B3-mean 0.1683、原始 Stage 1 0.1197。B4 仅 13/48 优于原生初值，17/48 优于 B3。持出 8 个，B4 中位数较低但逐案仅 2/8 优于原生，4/8 胜 B3。小样本和有限的简化度量求解不足以确认真实质量增益。未新增力、能量、弛豫和 DFT。

[各图输入和终点](data/geometry_error_pairs.csv) · [全部 Spearman、分层和区间](data/geometry_association.csv) · [规模×最大重数](data/multiplicity_error_strata.csv) · [秩与长度原始输出](data/geometric_information.csv) · [已存物理目标诊断](data/GFN_archived_diagnostic.csv)。
