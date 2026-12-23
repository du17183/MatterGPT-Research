# I08 独立执行合同

2026-12-02。沿统一合同和编排，不使用最终封存集。每一对共享发现面板与数据签名。按照附录约定分预算报告。

预先定义的神经臂和参数

- LongDirect · {"route": "dense", "depth": 2, "repeat": 1, "separate": false, "width": 40, "loss_mode": "base", "pretext": "", "fraction": 1.0, "update_limit": 7000, "pre_steps": 0}
- RandomMask · {"route": "dense", "depth": 2, "repeat": 1, "separate": false, "width": 40, "loss_mode": "base", "pretext": "random", "fraction": 1.0, "update_limit": 5000, "pre_steps": 2000}
- TopologyMask · {"route": "dense", "depth": 2, "repeat": 1, "separate": false, "width": 40, "loss_mode": "base", "pretext": "topo", "fraction": 1.0, "update_limit": 5000, "pre_steps": 2000}
- MultiMask · {"route": "dense", "depth": 2, "repeat": 1, "separate": false, "width": 40, "loss_mode": "base", "pretext": "multi", "fraction": 1.0, "update_limit": 5000, "pre_steps": 2000}

主要神经比较为 TopologyMask 相对 RandomMask。另保留共享 GNN、Stage 1/2、零残差。

[共同门槛](../Experiment_Protocol.md) · [运行目录](.)。
