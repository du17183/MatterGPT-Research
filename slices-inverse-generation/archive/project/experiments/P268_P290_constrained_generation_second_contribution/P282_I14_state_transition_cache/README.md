# I14 跨请求 C2 转移复用

**INCONCLUSIVE**。未达到 CPU 30% 放行线；全阶段收益未测，既有状态规约工作高度重叠。

- 机制。压缩图像单 cutoff 与已覆盖 second 的同质键，保存 mask 顺序
- 对照。同容量原 cutoff/LRU，配对相同请求
- 结果。同轨迹同容量配对；CPU 约束中位 42.168→29.723 ms，下降 29.51%。
- 不确定度。目标级 CPU 配对另列
- 历史重叠。P173 F03/F04；不是 KV 前缀缓存
- 文献。XGrammar2；RadixAttention。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py)。
- 原始结果。[per_target.csv](per_target.csv) · [pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
