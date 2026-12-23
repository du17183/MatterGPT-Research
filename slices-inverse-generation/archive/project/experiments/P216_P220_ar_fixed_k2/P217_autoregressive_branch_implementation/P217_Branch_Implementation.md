# P217 实现验收

[增量路径与 C2 克隆](../src/branch.py) · [严格候选选择](../src/selection.py) · [CPU 测试](../src/test_contract.py) · [GPU 门](../src/lease.sh)。同条件续写沿用父缓存切片，条件改变后重新预填整前缀。保存 C0 原始对象、Token 与概率、随机带生成种子及已消费抽样值、C2 状态、缓存重建所需前缀。工程 CUDA 初始化保持关闭。

单条工程 C0 已经过冻结 P96，产出可解析 CIF。P0 和双属性 ALIGNN 在同一 CIF SHA 上获得有限预测，见 [工程评估回执](evaluation_gate.json)。P96 仅该工件实测 3.84 秒，worker 冷启动 146.19 秒。该样本用于接口验证，不进入 P218 分母。

保留两条工程失败日志。首次评估冒烟命令多传了 worker 参数，修正新入口的参数解析后重建通过。首次结构统计的手写工程工件缺 `target_system`，在独立的 `engineering_metric_contract` 目录用正式 schema 补回由模型锁确定的 `UNKNOWN`，保留同一 CIF 结构及原评价。正式候选生成入口已填写此字段。
