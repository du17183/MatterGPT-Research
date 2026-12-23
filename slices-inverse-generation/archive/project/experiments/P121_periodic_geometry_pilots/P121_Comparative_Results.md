# P121 十方向对照结果

| 臂 | 问题 | Pilot 裁决或适用范围 | 成功计时 CPU 秒 | 逐项报告 |
| --- | --- | --- | --- | --- |
| A | 周期图条件生成 | STOP | 30.655 | [详情](P121_A_Conditional_Generation.md) |
| B | 带风险控制的选择性重建 | STOP | 2.6078 | [详情](P121_B_Conformal_Risk_Control.md) |
| C | 固定原生分支的隐式梯度 | STOP | 1.4016 | [详情](P121_C_Implicit_Differentiation.md) |
| D | 仅前缀的几何风险估计 | STOP | 9.3264 | [详情](P121_D_Geometry_Verifier.md) |
| E | 周期图表示与视图一致性 | STOP | 8.6053 | [详情](P121_E_Graph_Representation.md) |
| F | 周期商空间中的几何对齐 | STOP | 19.484 | [详情](P121_F_Symmetry_Quotient.md) |
| G | 独立硬边重提取与周期图回环 | STOP_AS_SOLE_LOSS | 83.627 | [详情](P121_G_Cycle_Consistency.md) |
| H | 学习型预条件与解析 L-BFGS-B | STOP | 3.449 | [详情](P121_H_Learned_Optimizer.md) |
| I | 跨组成周期图检索和几何迁移 | STOP | 59.307 | [详情](P121_I_Retrieval_Geometry.md) |
| J | 复用实测的多保真工作量分配 | STOP | 2.6501 | [详情](P121_J_Multifidelity_Search.md) |

各最终例程计时总和 221.11 秒（含拟合、评测和逐案，排除进程冷启动、工程失败与通用审计），GPU 0。账本回放的重建秒与本轮运算秒分开。P120 数据枚举 74.09 秒，另外执行 60 个历史几何配对的容差敏感性。由于使用不同真实资产，比较只在每臂的配对/组成划分内进行；表格行不能按原始效果量直接横比。

## 失败和适用范围

第一轮风险回放错误地期待划分名 validation，原始实际为 val；隐式导数脚本的局部 Hessian 变量遮盖输出路径。修正仅涉及读档与日志绑定。保留 [首次日志](logs/pilot_run_001.log) 和 [首次失败工件](attempt_001)。各阶段的证据不含 MLIP 或 DFT 的新增独立评价，不能支持物理质量改进。P10 图搜索未决、缺源、历史生成失败及同架构训练不足均留在各自的分母或单独报告。

[原始工件](data) · [运行源码](src) · [预注册](manifests/pilot_contract.md)

J 的首轮同样受旧划分名影响，已重跑并保留首轮异常。C/H 的 P6 序列化源只有 48 条；第二版接纳固定变量后仍只有 3/8 个测试实例。随后按预写的扩展合同恢复 P7/P8 同目标历史上下文，最终测试 C 5、H 33。两次短面板都保留，不作为独立复验。F 的原点对照为同批 192 对的补充描述。软件为 Python 3.10.12、numpy 2.2.6、torch 2.9.0+cu128（显式 CPU 张量）、scipy 1.15.3、pymatgen 2025.6.14、NetworkX 3.4.2、scikit-learn 1.7.2。
