# J04 约束敏感 KV 保留

**STOP**。结构启发没有超过范数保留，且与完整 KV 的真实预测差大。

- 新决策。等保持数量，选择 K 范数加端点权重并重算精确最后查询。
- 主要对照。全 KV、recent、范数；Ada-KV AsymCache 仅源码边界。
- 实测或档案回放。每臂 36 个前缀，保留约半 KV。端点优先 Top1 66.67%，范数 69.44%。
- 不确定度。按目标描述
- 历史重叠。P290 N06 待测预提案；无淘汰方法冻结。
- 源码。[model_pilots.py](../src/model_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
