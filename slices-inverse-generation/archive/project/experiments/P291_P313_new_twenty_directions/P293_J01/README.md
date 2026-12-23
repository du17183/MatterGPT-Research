# J01 合法排名稳定性 Early Exit

**STOP**。两个并行分支各一层，CALM/LayerSkip 需要的中间深度缺失。未证明按合法排名可安全跳过分支。

- 新决策。在一条并行分支截断处比较合法支持 top1 margin 与全词表 margin；全深度为真值。
- 主要对照。固定深度、全深度、CALM 与 LayerSkip 资产核查。
- 实测或档案回放。1282 真实位置跳过晶系分支时合法 Top1 一致 71.22%。Discovery 按目标取 margin 排名前半，合法 90.61%、全词表 90.83%。
- 不确定度。按结构描述；无传统早退
- 历史重叠。P106 原组件学习；P268 I06 仅按状态切换采样无层门。
- 源码。[model_pilots.py](../src/model_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
