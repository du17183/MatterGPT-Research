# J13 确定性 Replay

**ENGINEERING_ONLY**。无真实新增故障，保留为追溯工具；故障注入不等同生产复现。

- 新决策。逐步 Token、计数器及 mask 哈希，摘要链发现首个边界。
- 主要对照。完整 mask 日志、裸 token、普通 replay。
- 实测或档案回放。36 条真实日志上注入单差均定位首差。摘要链中位 1326 B，完整状态 15332 B，裸 Token 120 B。
- 不确定度。每请求描述
- 历史重叠。P289 I18 搜索错误，本项只复放和定位。
- 源码。[runtime_pilots.py](../src/runtime_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
