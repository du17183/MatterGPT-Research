# P425_B09 · Runtime numerical guard

Check finite/bounds and deterministic sensitive anchor rows; reserve whole scalar fallback before publishing the gradient.

A1 全量标量复核，A3 同样数量的固定随机哨兵。故障体使用 P96 真实目标向量和单 ULP/NaN 注入。局部工时仅计检查而非整程。

冻结接口为 Sentinel probes and all-or-nothing scalar fallback。风险为 Sparse guards have adversarial blind spots and consume calls。历史对照 `P401_P406_ordered_fp64_algorithm_refinement/P403_physical_evaluation_budget;P401_P406_ordered_fp64_algorithm_refinement/P402_batch_order_numerical_consistency`。文献 `ABFT,ReproBLAS` 解析见 P416 统一文献表。

同样探测 4 个索引的固定随机参照命中 28/39，定向抽查命中 25/39，二者在 21 个无偏差观测中均为 0 次误报。全量复核命中 39/39，干净梯度每次额外工作中位 33 次；两种稀疏复核均额外 4 次。三种方法均付出预算，不能把整个守卫描述为还原所有错误的环境合同。
