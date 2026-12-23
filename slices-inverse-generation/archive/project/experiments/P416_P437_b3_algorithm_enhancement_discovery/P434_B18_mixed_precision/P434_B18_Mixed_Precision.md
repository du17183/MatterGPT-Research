# P434_B18 · Noncritical mixed precision

Test exact post-roundtrip compression of invariant periodic coefficients and a naive FP32 negative control.

B16 向量化精确常量与度量转换。B17 使用严格 x86-64 编译、保持两次乘法，并复用物理目标。B18 只允许原值可恢复的表示成功进入压缩臂，朴素低精度单列。冷、热及编译开销各自保留。

冻结接口为 Store static data compactly, restore before any FP64 objective。风险为 Mere float64 upcast cannot restore lost bits。历史对照 `P401_P406_ordered_fp64_algorithm_refinement/P404_adaptive_batch_memory;P358_P362_nequip_equivariant_compute_optimization/P358_nequip_source_and_runtime_audit`。文献 `CH,GCC` 解析见 P416 统一文献表。

`static_transform_bytes` 表示候选存储字段本身。Python 原型同时保留 Context 的 FP64 权威数组并在计算前提升精度，因此字段缩小和实际 RSS 下降需要分别验证。朴素 FP32 往返在 12 个状态中均改变物理目标位级结果。
