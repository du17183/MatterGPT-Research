# N20 C2 状态感知前缀 DAG

| 队列 | 模型行 | 同池普通精确复用 | post-prompt 行 | post-prompt 可复用 | 新增 C2 DAG 模型行 |
|---|---|---|---|---|---|
| P115_C2_MLE | 357256 | 85522 | 304984 | 39784 | 0 |
| P116_C2 | 507527 | 61646 | 451799 | 12884 | 0 |
| P159S_BPE | 193105 | 32181 | 170425 | 12336 | 0 |
| P159S_PEAR | 186185 | 33895 | 163505 | 14050 | 0 |

10 组冻结模型 CPU 检验，每组两分支，独立重算与复制的 logits 逐位一致，最大误差 0。不同条件状态确实分离。另对 10 组真实前缀做 CPU 影子生命周期测试，取消一枝后公共根和另一枝状态不变，约束掩码回放一致，各枝 RNG 状态可独立恢复。复用表按模型计算触发位置的前缀身份计数，N11 的字符串式表按观察完当前 Token 的 prefix 算，二者 EOS 边界不一致。CPU 试验用了张量复制，未运行零拷贝 GPU 服务。真实调度器中的取消回收和并发隔离仍待验证。

[N20_Exact_Prefix_Replay.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P164_N19_N20_algorithmic_systems/N20_Exact_Prefix_Replay.csv)、[N20_Frozen_KV_Branch_Parity.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P164_N19_N20_algorithmic_systems/N20_Frozen_KV_Branch_Parity.csv)、[N20_Shadow_Branch_Lifecycle.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P164_N19_N20_algorithmic_systems/N20_Shadow_Branch_Lifecycle.csv)
