# N20 C2 状态感知前缀 DAG

四份历史队列分别比较复用模型行数与可共享 mask。真实模型的 CPU 分支 logits 逐位校验。H20 吞吐、长期并发、峰值显存和 P95 为 NOT_RUN。

[锁定的预注册](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/manifests/prereg.md)
