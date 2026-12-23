# 20 个方向的完整筛选

【已直接核查】历史 I01–I04 保留。本轮 16 个方向逐项完成最低筛选或按前置合同停止。方向裁决 {'STOP': 19, 'CONDITIONAL GO': 1}。不同方向独立面板或共用 Discovery，样本数不能相加为独立训练实验。

## 固定数据和基线

数据 B 共 1939 训练、375 校准、277 Discovery。A 认证真几何 3059/3072。Final 未打开，身份候选 288。此前完整原生 SLI2Cry 保留为历史参照，未在整个 Discovery 上重新做 Stage 3。所有神经发现臂有同请求的 Stage 1/2、零残差、公共 GNN/Transformer；I15 使用等输入本地子集，I18–I20 用独立绑定的原生参数。新的 P6 同条件回放见 I18/I19。

## 完整比较

| 方向 | 主要对照 | 规模 | 相对 RMS 改善（95% CI） | Gate 1/2 | 裁决 |
| --- | --- | ---: | --- | --- | --- |
| [I01](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/GO_STOP_Decision.md) | T_residual / GNN_residual | 105 | −0.235%，RMS 绝对差 CI [−0.0003425, +0.0001722] | FAIL/FAIL | STOP |
| [I02](../P125_i02_multiedge_neural_learning/P125_GO_STOP_Decision.md) | 完整多边 / 七维摘要 | 182 | +0.041% [0.022%, 0.064%] | FAIL/FAIL | STOP |
| [I03](../P126_i03_cycle_space_token_transformer/GO_STOP_Decision.md) | Cycle / 局部边 | 120 | +0.394% [0.185%, 0.638%] | FAIL/FAIL | STOP |
| [I04](../P127_i04_topology_sparse_attention/GO_STOP_Decision.md) | 两跳稀疏 / 全图 | 117 | −0.369% [−0.662%, −0.117%] | FAIL/FAIL | STOP |
| [I05](I05/GO_STOP_Decision.md) | Hierarchy / Transformer | 277 | +0.567% [+0.015%, +1.150%] | FAIL/FAIL | STOP |
| [I06](I06/GO_STOP_Decision.md) | Dual / EquivGNN | 277 | -1.707% [-3.573%, +0.253%] | FAIL/FAIL | STOP |
| [I07](I07/GO_STOP_Decision.md) | Shared2 / Transformer | 277 | +1.263% [+0.663%, +1.923%] | FAIL/FAIL | STOP |
| [I08](I08/GO_STOP_Decision.md) | TopologyMask / RandomMask | 277 | -0.669% [-3.215%, +1.725%] | FAIL/FAIL | STOP |
| [I09](I09/GO_STOP_Decision.md) | Joint / Transformer | 277 | +0.214% [-0.462%, +0.840%] | FAIL/FAIL | STOP |
| [I10](I10/GO_STOP_Decision.md) | LocalVQ / Transformer | 277 | +3.254% [+1.865%, +4.811%] | FAIL/FAIL | STOP |
| [I11](I11/GO_STOP_Decision.md) | Gaussian / Transformer | 277 | +3.505% [+2.633%, +4.582%] | FAIL/FAIL | STOP |
| [I12](I12/GO_STOP_Decision.md) | Voltage / Transformer | 277 | -8.483% [-12.096%, -5.629%] | FAIL/FAIL | STOP |
| [I13](I13/GO_STOP_Decision.md) | — / — | — | 不适用 | FAIL/FAIL | STOP |
| [I14](I14/GO_STOP_Decision.md) | CycleAux / EdgeAux | 277 | +0.836% [-0.061%, +1.729%] | FAIL/FAIL | STOP |
| [I15](I15/GO_STOP_Decision.md) | ForceEnergy / Geom | 96 | +5.901% [+0.285%, +10.983%] | PASS/FAIL | CONDITIONAL GO |
| [I16](I16/GO_STOP_Decision.md) | — / — | — | 不适用 | FAIL/FAIL | STOP |
| [I17](I17/GO_STOP_Decision.md) | — / — | — | 不适用 | FAIL/FAIL | STOP |
| [I18](I18/GO_STOP_Decision.md) | Monotone / P6Analytic | 64 | +13.102% [+1.065%, +25.682%] | FAIL/FAIL | STOP |
| [I19](I19/GO_STOP_Decision.md) | Unroll / InitFixed | 64 | -22.741% [-50.120%, -3.790%] | FAIL/FAIL | STOP |
| [I20](I20/GO_STOP_Decision.md) | — / — | 64 | 不适用 | FAIL/FAIL | STOP |

## 补证与非独立信号

【已直接核查】I07 单步独立补证为 STOP，178 个认证对。相对同预算第一步，RMS +0.689% [-0.461%, +1.998%]，严格匹配 -1.12 pp，几何合法 +0.56 pp，晶胞误差改善 -2.65%。相对 Stage 1，RMS -0.710% [-1.087%, -0.437%]，严格匹配 +10.11 pp，几何合法 +0.00 pp，晶胞误差改善 +26.40%。 初次补证入口遇到列名检查的运行错误，停在数据认证之前，保留原错误日志，修复路径仅接受预定五份面板。主比较仍沿用原来裁决。

【由数据推断】当前阶段的跨方向比较属于筛选。固定测试基线与未经重训的 Stage 1/2 能防止从较弱神经基线误归因。Gate 1/2 未经过的数值不能当作论文创新点确认。

[数据](data/B_summary.json) · [冻结最终面板](manifests/panels.sha256) · [明细 CSV](P134_Algorithm_Comparison.csv)。
