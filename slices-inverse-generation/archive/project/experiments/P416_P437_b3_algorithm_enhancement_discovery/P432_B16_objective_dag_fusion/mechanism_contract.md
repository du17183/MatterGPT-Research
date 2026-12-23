# B16 计算机制

先计算 c_ij=(M_ij/√M_ii)/√M_jj，再依序计算 G_ij=(c_ij √x_g(i))√x_g(j)。c 对单次求解不变。全部物理矩阵乘、平方与还原归约按原目标路径。A1 可裁剪 Gram 行，A3 为逐批重算 c 的直接 NumPy 批广播。

证据入口 `P432_B16_objective_dag_fusion`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
