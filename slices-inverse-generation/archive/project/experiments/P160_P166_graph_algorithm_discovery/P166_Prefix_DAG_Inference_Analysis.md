# N20 C2 状态感知前缀 DAG

## 适用问题与历史边界

复用条件相同的候选的模型缓存和 C2 状态，检验相对 B2 及普通精确前缀树的额外收益。

B2 已有连续批处理、活跃行压缩、SlotKV 与取消。各类公开 serving 系统已支持共享前缀。N20 试图找出来自 C2 状态的独立合并机会。 [locked_entrypoint.py](../P108_b2_grouped_prefix_drift/inference/locked_entrypoint.py)、[P109_GO_STOP_Decision.md](../P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)

## 数学模型

模型状态身份由 checkpoint、tokenizer、条件、位置编码、精度和完整历史决定。在固定 C2 规则和窗口下，约束状态是完整 Token 前缀的确定函数。共享只读前缀，每枝独立后缀和随机流。

## 算法与正确性

真实轨迹计普通前缀树与附带 C2 状态的 DAG 合并数。冻结 FP32 模型用 CPU 做同前缀不同分支长度的复制及独立计算比对。

在同条件、同模型身份、同 exact prefix 下，C2 状态键不会产生新的模型共享类。图同构前缀可共享部分图计算，但不能共用冻结模型的隐藏状态。原型复制张量防止分支写回。

## 协议

四份历史队列分别比较复用模型行数与可共享 mask。真实模型的 CPU 分支 logits 逐位校验。H20 吞吐、长期并发、峰值显存和 P95 为 NOT_RUN。

## CPU 与历史结果

| 队列 | 模型行 | 同池普通精确复用 | post-prompt 行 | post-prompt 可复用 | 新增 C2 DAG 模型行 |
|---|---|---|---|---|---|
| P115_C2_MLE | 357256 | 85522 | 304984 | 39784 | 0 |
| P116_C2 | 507527 | 61646 | 451799 | 12884 | 0 |
| P159S_BPE | 193105 | 32181 | 170425 | 12336 | 0 |
| P159S_PEAR | 186185 | 33895 | 163505 | 14050 | 0 |

10 组冻结模型 CPU 检验，每组两分支，独立重算与复制的 logits 逐位一致，最大误差 0。不同条件状态确实分离。另对 10 组真实前缀做 CPU 影子生命周期测试，取消一枝后公共根和另一枝状态不变，约束掩码回放一致，各枝 RNG 状态可独立恢复。复用表按模型计算触发位置的前缀身份计数，N11 的字符串式表按观察完当前 Token 的 prefix 算，二者 EOS 边界不一致。CPU 试验用了张量复制，未运行零拷贝 GPU 服务。真实调度器中的取消回收和并发隔离仍待验证。

[N20_Exact_Prefix_Replay.csv](P164_N19_N20_algorithmic_systems/N20_Exact_Prefix_Replay.csv)、[N20_Frozen_KV_Branch_Parity.csv](P164_N19_N20_algorithmic_systems/N20_Frozen_KV_Branch_Parity.csv)、[N20_Shadow_Branch_Lifecycle.csv](P164_N19_N20_algorithmic_systems/N20_Shadow_Branch_Lifecycle.csv)

## 裁决

STOP。已锁现有模型与 C2 后，结构化 key 相对普通前缀树实际额外共享 0 行。可作为未来普通缓存工程优化参考，缺少第二创新点的独立增量。
