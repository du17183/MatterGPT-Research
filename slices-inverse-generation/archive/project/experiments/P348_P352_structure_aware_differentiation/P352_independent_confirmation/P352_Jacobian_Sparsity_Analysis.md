# 结构稀疏性与冲突图

18 个真实已达 Stage2 的目标。残差行按 Gram、covered 排斥和 uncovered 距离分开。Uncovered 对所有动态 metric 有结构零，因为 L0 固定。U 的 cocycle 块使原子局部性不能直接变成参数局部性。多重边与周期像在有序图构造时输入，支撑证书不按小导数删边。冲突图存在共享行就连边，算法保留对局部恒等零的保守上界。逐图 18/18 完全。其 χ 已证明等于变量数，其它图并列共同残差形成的 clique 下界和贪婪上界。 [逐图](../P349_jacobian_sparsity_analysis/P349_Jacobian_Pattern.csv)

着色可用的形式理由。每行配色组中最多一个可能变化的列，两轮只扰动该组时，单行差分归到唯一合法列。需要逐残差访问，不能从一个聚合标量 F 恢复同组多个偏导。Multi-axis、单轴和浅近边界试验验证实际误差。浮点零不参与结构证明。最大 Jacobian 差 0。 [验证](../P349_jacobian_sparsity_analysis/P349_Sparsity_Correctness.csv)
