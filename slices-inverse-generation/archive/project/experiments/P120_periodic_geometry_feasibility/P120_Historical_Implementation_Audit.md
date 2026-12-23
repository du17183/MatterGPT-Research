# P120 历史实现审计

| 方向 | 可定位实现及身份 | 已核查的结果与限度 |
| --- | --- | --- |
| SLICES / SLI2Cry | [SLICES v4.0.2 core.py](../../repositories/SLICES-v4.0.2/src/slices/core.py#L1770)，Git HEAD 94ef8e079b69c37138159805e3c701b8df87a5d7。解析 L202，编码 L707，GFN-FF helper L934，晶格缩放 L1317，几何代价 L1549，Stage 2 L-BFGS-B L1879，外部 API L1912。 | Stage 1 使用整数边和循环空间构造晶格、站点初值。Stage 2 使用 GFN-FF 构造的几何目标与有界非线性优化。Stage 3 弛豫依赖具体实验所锁后端。 |
| AMFR | [旧报告](../../../experiments/20261120_compute-1_pgcd_amfr_p0/reports/AMFR_P0_Report.md)，[回退入口](../../../experiments/20261120_compute-1_pgcd_amfr_p0/amfr/src/stage3.py#L88)。 | 500 请求，498 交接；验证 400。B0 390 合格、376 匹配；固定短预算 234 合格、368 匹配；主动回退 390 合格、376 匹配，单位合格结果约 4.165 秒对 B0 4.142 秒。 |
| P6/P7/P8 | [P6 解析目标](../../../experiments/20261121_compute-1_sli2cry_p6/src/geometry.py)，[P7](../../../experiments/20261121_compute-1_sli2cry_p7/reports/P7_GO_STOP_Decision.md)，[P8](../../../experiments/20261121_compute-1_sli2cry_p8/reports/P8_GO_STOP_Decision.md)。 | P6 的 GFN-FF 目标构造约占 Stage 1+2 50.28%，原优化 43.10%；解析路径的局部提速不能外推至全流程。P7 回退成本抵消收益；P8 未建成优于随机的逃逸收益。 |
| 周期整数证书与等价 | [P10 周期电压图](../../../experiments/20261121_compute-1_mattergpt_p10/src/voltage_graph.py)，[P23](../../../slices_baseline_diagnostic_20261120/p23_20261120)，[P24](../../../slices_baseline_diagnostic_20261120/p24_20261120)。 | P10 检验节点映射和整数 switching。P23/P24 的局部提前拦截或修边作用域为固定域，保持原实验的适用边界。 |
| 学习型前缀与表示 | [P28 FUDGE](../P28_fudge_mbr)，[P20 配对视图](../P20_multiview_contrastive_cpu/src/views.py)，[P60 联合离散](../P60_structure_aware_discrete_diffusion)，[P102](../P102_periodic_graph_identifiability_transformer)。 | 工件用于序列生成、排序或等价诊断，未确认有周期商图到连续几何回归权重。 |
| 多分量与几何不可辨识性 | [P96](../P96_component_aware_backend_repair)，[P2.0](../../../slices_baseline_diagnostic_20261120/p20_20261120)，[P2.1](../../../slices_baseline_diagnostic_20261120/p21_20261120)。 | 分量的自由度、尺度和形状构造反例与自然同条件重复区分。 |
| 冻结系统 | [P119](../P119_thesis_evidence_consolidation/P119_Final_Decision.md)。 | 第一创新点 A1/C2 保持冻结，D4 历史单独保留。 |

在主项目实验、报告、脚本、旧基线诊断目录以及工作区 experiment 索引搜索 E1/E3、geometry regression、deterministic geometry regression、晶胞回归、坐标回归和权重文件名。**未核查到可认证的 E1/E3 连续回归训练和权重。** [P10](../../../experiments/20261121_compute-1_mattergpt_p10/equivalence/Three_Level_Contract.md) 中同名 E1/E3 指字符串和晶体等价层。网络、目标、配方、划分、种子、checkpoint 和历史性能均未核查。P121 采用明示的原生基线及新拟合 CPU 对照，禁止归因给未定位的模型。

结构匹配、周期图再提取、最短 PBC 距离、几何/力合同、耗时与调用量分别计数。AMFR 的代理力与已归档合格标记仅支持原环境结论。

## 后端与邻接的实际边界

当前 v4.0.2 [relax_backends.py](../../repositories/SLICES-v4.0.2/src/slices/relax_backends.py#L47) 的官方入口支持 NequIP S/M+L 和 L，以及明确禁用；默认自动解析为 S+L，M3GNet 名字会报错。旧 M3GNet 和 MatterSim 结果仍有历史用处，不能设成同版本的默认替代。MatterSim 独立势用途须依据 [P117](../P117_independent_physical_quality/P117_GO_STOP_Decision.md) 的收敛子集和零完整高档 DFT 对的边界。诊断中的精确 EconNN 重提图与原生结构力评价保持独立。

[旧 G1 视图探针](../P20_multiview_contrastive_cpu/reports/P20_decision.md) 联合探针相对增广对照 R@1 +44.07 pp，但元素计数对照在相应化学身份上 100%，没有证明细粒度几何身份或生成增量。[旧 F1 非自回归离散模型](../P60_structure_aware_discrete_diffusion/reports/P60_decision.md) 已跑真实单种子 4,000 条，两类强对照或合理率/多样性门未通过。其作用于序列的结论不能用作新 A 连续回归的证据。[旧 C4](../../../slices_baseline_diagnostic_20261120/p23_20261120/reports/P23_final_research_decision.md) 保留 20/20 独立正确图，累计工作量方向约低 5.2%，不确定度跨零。其他 C1/C3 名称跨研究重名，当前未将它们与 C4 或冻结解码器 C2 合并。
