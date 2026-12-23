# P427_B11 · Deterministic parallel reduction

Explicit within-row fixed tree and row-parallel left fold across 1/2/4 cores.

分区、线程池创建摊销及完成顺序均与单物理目标分开。指标为真实梯度或物理项局部微基准，不折算完整 CIF/min。

冻结接口为 Parallel block terms vs row-preserving controls。风险为 Fixed tree can differ from the native left fold。历史对照 `P401_P406_ordered_fp64_algorithm_refinement/P402_batch_order_numerical_consistency/P402_CPU_Thread_Results.csv`。文献 `OneMKL,Cilk` 解析见 P416 统一文献表。
