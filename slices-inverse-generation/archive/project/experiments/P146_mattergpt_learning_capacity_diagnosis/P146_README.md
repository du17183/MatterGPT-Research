# MatterGPT P146 学习充分性与属性控制诊断

**INCONCLUSIVE。暂不把 T01 纳入第二创新点，保持当前系统，P147 三 Seed 确认不启动。**

- 【已直接核查】 15 臂历史审计，小样本过拟合，广池 5,000 步，窄池同预算 T01、C0/C2 条件反事实、扩大发现与代理核验分别保存。
- 【已直接核查】 160 个 Final 封存，未评估。冻结 C2 / D4、历史结果、原 checkpoint 和评价口径保持原状。
- 【已直接核查】 实际 GPU·h 0.359478，训练 Seed 单一。compute-1 GPU1，无共享。
- 【由数据推断】 主要瓶颈可追溯到同组成形成能监督、窄池有效预算、属性代理边界和统计功效。


【已直接核查】 发现集 64 个不同归一化组成、每臂 512 请求，保留 K8 与三个最终槽。仅 42 原生初始化及 14142 continuation，所有方法共用解码规则、目标、随机 tape 和评估。P116 当前系统是 seed 9301，gap 仅为评价参考，作为部署比较单独标注。Target 取自已归档 P116，排除 P141 的 12 验证和 P145 实际 12 Pilot，未打开 Final。难度分布 {'eform_difficult': 2, 'gap_difficult': 2, 'joint_difficult': 21, 'usual': 39}，单属性困难子层很小。

| 模型 | 最终合理% | 形成能命中% | 带隙命中% | 联合作用命中% | 唯一% | 几何距离 | 终槽 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CURRENT | 99.48 | 95.31 | 95.31 | 92.19 | 98.44 | 0.12616 | 192 |
| C_LONG | 100.00 | 95.83 | 94.27 | 90.62 | 99.48 | 0.13771 | 192 |
| C_MLE | 100.00 | 96.88 | 95.83 | 93.75 | 100.00 | 0.14805 | 192 |
| T01_Continuous | 99.48 | 94.27 | 93.23 | 88.54 | 99.48 | 0.13863 | 192 |
| T01_Fixed | 99.48 | 94.27 | 93.23 | 88.54 | 99.48 | 0.14039 | 192 |
| T01_MLE | 98.44 | 94.27 | 93.75 | 90.10 | 98.44 | 0.13677 | 192 |
| T01_NCE | 98.96 | 94.27 | 95.31 | 91.15 | 98.44 | 0.14701 | 192 |
| T0 | 90.62 | 86.98 | 86.46 | 83.85 | 90.10 | 0.13652 | 192 |

| T01 减对照 | 主指标 Δ pp | 95% CI pp | Bonferroni pp | 组赢/平/输 |
| --- | --- | --- | --- | --- |
| C_MLE | -5.21 | [-9.38, -1.56] | [-10.42, -0.52] | 2/52/10 |
| T01_NCE | -2.60 | [-5.73, 0.00] | [-6.25, 1.04] | 2/55/7 |
| T01_Fixed | 0.00 | [-1.56, 1.56] | [-1.56, 2.08] | 1/62/1 |
| T01_MLE | -1.56 | [-4.69, 1.04] | [-5.73, 1.56] | 2/58/4 |
| T0 | 4.69 | [-2.60, 12.50] | [-4.17, 14.58] | 9/46/9 |
| CURRENT | -3.65 | [-7.81, 0.00] | [-8.85, 0.52] | 2/55/7 |
| C_LONG | -2.08 | [-5.73, 1.04] | [-6.77, 2.08] | 3/55/6 |

【已直接核查】 通过结构护栏的 C_MLE 相对同初始化 T0，最终联合命中 9.90pp，95% CI [3.65, 16.67]。C_LONG 相对 T0 的相同量为 6.77pp，95% CI [-0.52, 14.58]，属于预先注明的长训练诊断。P145 的 RAW T01−NCE 为 +4.17pp，本轮同一比较为 -2.54pp，95% CI [-5.86, 0.78]。两轮的训练预算与目标集均不同，适合检验方向稳健性，不能作单独的预算因果比较。

【已直接核查】 预注册主门 False，绝对质量护栏 False，几何护栏 False。所有失败保留在相应请求/最终槽。属性 MAE 只在已获得有限读数的有效候选统计，另有成功率和有限值分母。

| 内容 | 文件 |
| --- | --- |
| 历史训练充分性 | [P146_Training_Sufficiency_Report.md](P146_Training_Sufficiency_Report.md) |
| 15 臂真实参数更新 | [P146_15_Arms_Parameter_Update_Report.md](P146_15_Arms_Parameter_Update_Report.md) |
| 小样本训练与自由完成 | [P146_Small_Sample_Learning_Report.md](P146_Small_Sample_Learning_Report.md) |
| 普通 MLE 训练预算和验证曲线 | [P146_MLE_Learning_Curve_Report.md](P146_MLE_Learning_Curve_Report.md) |
| T01 多预算与公平对照 | [P146_T01_Budget_Scaling_Report.md](P146_T01_Budget_Scaling_Report.md) |
| 条件响应与自由生成 | [P146_Condition_Response_Report.md](P146_Condition_Response_Report.md) |
| C0/C2 条件信号定位 | [P146_C0_C2_Mechanism_Analysis.md](P146_C0_C2_Mechanism_Analysis.md) |
| 属性数据支持与可辨识性 | [P146_Property_Data_Support_Report.md](P146_Property_Data_Support_Report.md) |
| 64 组扩大发现自由生成 | [P146_Expanded_Discovery_Results.md](P146_Expanded_Discovery_Results.md) |
| 属性代理可靠性 | [P146_Property_Evaluator_Reliability.md](P146_Property_Evaluator_Reliability.md) |
| 配对效应的统计功效 | [P146_Statistical_Power_Report.md](P146_Statistical_Power_Report.md) |
| 真实持卡成本与工程开销 | [P146_Compute_Cost_Summary.md](P146_Compute_Cost_Summary.md) |
| 根因证据矩阵 | [P146_Root_Cause_Evidence_Matrix.md](P146_Root_Cause_Evidence_Matrix.md) |
| 阶段判定与 17 项答复 | [P146_GO_STOP_Decision.md](P146_GO_STOP_Decision.md) |
| P147 备忘 | [P146_Optional_P147_Confirmation_Protocol.md](P146_Optional_P147_Confirmation_Protocol.md) |


[冻结前置判据](manifests/prereg.md) · [执行细则](manifests/analysis_lock.md) · [主要系统表](P146_Final_System_Comparison.csv) · [源代码](src/) · [原始产物](data/) · [哈希清单](SHA256SUMS)
