# P429_B13 · Structure × perturbation batching

Interleave bounded blocks of independent contexts by (structure ID, axis ID).

分区、线程池创建摊销及完成顺序均与单物理目标分开。指标为真实梯度或物理项局部微基准，不折算完整 CIF/min。

冻结接口为 Cross-structure objective queue with isolated state。风险为 PLP/numerical state cross-talk and uneven variable counts。历史对照 `P381_P386_workload_aware_heterogeneous_scheduling/P382_scheduler_implementation;P401_P406_ordered_fp64_algorithm_refinement/P404_adaptive_batch_memory`。文献 `Cilk,Halide` 解析见 P416 统一文献表。
