# N19 增量验证与 CIF 重建流水线

160 个真实图，1,702 次查询，分量与秩 1,702/1,702 一致，并与 NetworkX 分量和 P10 独立秩实现交叉验证首尾状态。在请求有相同查询需求时，全重算 0.3549 s，增量 0.0803 s，约 4.42 倍。只需终点时，强基线端点重算 0.0472 s。测试 1 线程，删除保持按图重算。

P159-S 的 15 批历史冷重建（共 960 输入）中，953 个记录含 worker 时间，950 个收据带两个符号阶段计时。已测 worker 合计 3107.88 s，符号构造/求解仅 1.9045 s（0.0613%）。冷批端到端计时合计 1451.78 s。在这些可计时检验项中不计额外干销地删除全部 1.90 s，整线墙钟也只对应 0.131% 的上限量级。已经命中的 exact work reuse 为 0。无权把响应延迟差推广到服务利用率与最终吞吐。机器可见 180 个逻辑 CPU，标称 1.9 TiB 内存。历史共享 JuiceFS 只确认挂载类型，I/O 吞吐与队列分布未单测。增量与 P96 全量重建的等核拓扑加速生产试验为 NOT_RUN。

[N19_Incremental_Certificate_Microbenchmark.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P164_N19_N20_algorithmic_systems/N19_Incremental_Certificate_Microbenchmark.csv)、[N19_Frozen_P96_Service_Receipt_Times.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P164_N19_N20_algorithmic_systems/N19_Frozen_P96_Service_Receipt_Times.csv)
