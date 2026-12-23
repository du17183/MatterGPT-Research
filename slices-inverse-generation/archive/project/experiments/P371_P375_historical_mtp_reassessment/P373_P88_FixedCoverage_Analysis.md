# P88 的真实增量

【已直接核查】8801 的 300 条配对请求，FixedCoverage 的 ALIGNN 合格联合为 179/300（59.67%），K2 172/300（57.33%），TypeMatchedRandom 156/300（52.00%）。配对请求区间为 FixedCoverage−K2 [+2.33pp，95% CI −0.27 至 +4.73]，FixedCoverage−TypeMatchedRandom [+7.67pp，+4.78 至 +10.12]。相对 K2，P0 合格联合 +0.00pp、共同库外 −1.00pp、合理率 −1.00pp。一个训练 Seed 的筛选 GO 与最终跨 Seed 确认可区分。

每跨度的总标签、物理更新顺序、joint 与 50 步 warmup 均按照日志复算。角色水位分配把受熵偏置的 t+2 U/V/PERIOD 保留拉到 68.3/68.3/68.3%，EOS 达 100%，t+3 U/V/PERIOD 34.9/34.9/35.0%。完整边辅助覆盖为：Ada 13.37%，角色匹配随机 31.50%，FixedCoverage 49.99%，StructureAware 98.68%。更高的覆盖没有单调改善相同样本的冻结代理或教师前缀正确率。

校准由训练集 20,000 条，313 个批前向完成，阈值和掩码深度与历史一致。训练 active clock 须与真实 GPU 租用及冷校准分列。P88 的 CPU 角色诊断和新实验室评估不合并。

[原始消融](../P88_adamtp_structure_aware_mechanism/reports/P88_ablation_results.md) · [物理曝光](P373_MTP_Token_Exposure.csv) · [目标选择源码](../P88_adamtp_structure_aware_mechanism/src/masks88.py:96)
