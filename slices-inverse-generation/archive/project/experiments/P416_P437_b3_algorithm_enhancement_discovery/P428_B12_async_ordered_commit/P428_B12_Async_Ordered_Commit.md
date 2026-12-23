# P428_B12 · Asynchronous evaluation and ordered commit

Immutable perturbation IDs, dynamic completion, all-or-nothing ordered commit.

分区、线程池创建摊销及完成顺序均与单物理目标分开。指标为真实梯度或物理项局部微基准，不折算完整 CIF/min。

冻结接口为 Below solver within a single gradient。风险为 Queue overhead and late worker failures。历史对照 `P381_P386_workload_aware_heterogeneous_scheduling/P382_scheduler_implementation;P401_P406_ordered_fp64_algorithm_refinement/P402_batch_order_numerical_consistency`。文献 `Cilk` 解析见 P416 统一文献表。

四核局部中位耗时为原 B3 2.90 ms、有序提交 4.87 ms、同步分块 5.40 ms。异步调度相对同步分块改善约 9.76%，相对原 B3 则慢约 67.9%。无序回填负对照在四核的 12 个真实状态中均与原梯度不同。
