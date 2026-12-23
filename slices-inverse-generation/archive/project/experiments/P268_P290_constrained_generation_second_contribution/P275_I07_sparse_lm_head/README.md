# I07 稀疏合法输出头

**BUDGET_LIMITED**。H20 稀疏基准、普通 GPU gather、端到端计时不可用。183 词小输出下预期贡献有限。

- 机制。W_A h，在相同 C2 支持上保留合法相对概率
- 对照。Dense 原生 LM head Mask、行 Gather
- 结果。1212 个 CPU 样本轮；dense 12.09 μs，合法行 gather 7.65 μs，logit 最大差 4.77e-06。
- 不确定度。CPU 微基准描述；H20 未测
- 历史重叠。P195 原始 LM head；非模型修改
- 文献。 Neural Vocabulary Selection。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py) · [c2_kernels.cu](../src/c2_kernels.cu)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
