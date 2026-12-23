# P433_B17 · Ordered AOT numerical kernel

Compile only FP64 metric assembly with strict FMA/reassociation control; reuse B3 term kernel and strongest NumPy assembly.

B16 向量化精确常量与度量转换。B17 使用严格 x86-64 编译、保持两次乘法，并复用物理目标。B18 只允许原值可恢复的表示成功进入压缩臂，朴素低精度单列。冷、热及编译开销各自保留。

冻结接口为 AOT metric materialization, same BLAS evaluation。风险为 Compiler scalar and sqrt behavior must preserve bits。历史对照 `P348_P352_structure_aware_differentiation/src/batch_reduce.c;P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py`。文献 `GCC,Halide` 解析见 P416 统一文献表。
