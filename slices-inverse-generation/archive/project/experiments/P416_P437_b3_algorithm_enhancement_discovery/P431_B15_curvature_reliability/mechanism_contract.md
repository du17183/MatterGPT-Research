# B15 计算机制

已有 N14 的规则是 sᵀy>∑|s_i|(e_i+e_i′)。若用观测误差估计代替上界，此处只是可靠性提示。修改曲率记忆更新需要独立优化器，冻结 SciPy 没提供回调让此规则替换 secant admission。

证据入口 `P431_B15_curvature_reliability`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
