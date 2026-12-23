# P432_B16 · Ordered objective DAG reuse

Precompute constant sequential metric factors, vectorize exact three-field conversion; evaluate demand-only Gram rows as alternative.

B16 向量化精确常量与度量转换。B17 使用严格 x86-64 编译、保持两次乘法，并复用物理目标。B18 只允许原值可恢复的表示成功进入压缩臂，朴素低精度单列。冷、热及编译开销各自保留。

冻结接口为 Remove repeated Python dispatch and optionally avoid unused Gram rows。风险为 BLAS path changes can break exactness; NumPy scalar arithmetic placement matters。历史对照 `P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py;P348_P352_structure_aware_differentiation/src/derivatives.py;P353_P357_gfnff_nequip_optimization/P353_gfnff_target_build_profiling`。文献 `Halide,GCC` 解析见 P416 统一文献表。
