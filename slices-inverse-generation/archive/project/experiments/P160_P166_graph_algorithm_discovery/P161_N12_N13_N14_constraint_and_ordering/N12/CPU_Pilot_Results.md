# N12 Transformer 引导约束回溯

| 队列 | 请求 | 闭合下界证认不可达 | 原生 rank 新证据 | C2 越约 | 原生图失败 |
|---|---|---|---|---|---|
| P115_C2_MLE | 2496 | 8 | 0 | 0 | 32 |
| P116_C2 | 3072 | 46 | 0 | 0 | 22 |
| P159S_BPE | 1024 | 8 | 0 | 0 | 6 |
| P159S_PEAR | 1024 | 22 | 0 | 0 | 13 |

| 有限图策略 | 成功/37 | 总访问 | 剪枝 | 缓存命中 |
|---|---|---|---|---|
| cache | 37 | 224 | 24 | 0 |
| sound_rank | 37 | 224 | 24 | 0 |
| no_backtracking | 0 | 119 | 0 | 0 |
| probability_order | 37 | 440 | 0 | 0 |
| random_backtrack | 37 | 313 | 0 | 0 |

已证认不可达的前缀位于 EOS 缺失类。主队列 8/2,496（0.32%）已可由闭合预算路径解释，P116 为 46/3,072（1.50%）。不能将改进后的排序、强制输出或补采样假设折算为真实端点恢复。主队列另有 113 个参数化几何族和 19 个数值失败，拓扑回溯没有已认证修复目标。37 个有限问题的访问数减少 49.1%，额外 nogood 命中为零。历史没有保存公平预算回溯所需的分支 logits。


[N12_Exact_Search_Controls.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P161_N12_N13_N14_constraint_and_ordering/N12_Exact_Search_Controls.csv)
