# J11 Copy-on-Write Branch KV

**STOP**。普通 Trie 比 COW 小，固定页浪费吞噬共享余额。未执行 live beam GPU。

- 新决策。同条件且 token 前缀逐字一致才复用页，分叉复制最后不完整页。
- 主要对照。独立缓存、全 Token Trie、普通共享页。
- 实测或档案回放。真实 36 个目标，独立 KV 41390 行，Trie 41092，16-row COW 页 43360。
- 不确定度。静态容量精确计数
- 历史重叠。P216 AR-Fixed-K2 搜索，P107 KV，历史 N20 状态。
- 源码。[runtime_pilots.py](../src/runtime_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
