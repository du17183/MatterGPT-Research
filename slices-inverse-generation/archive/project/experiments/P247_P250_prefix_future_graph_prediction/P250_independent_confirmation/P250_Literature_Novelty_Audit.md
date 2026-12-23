# 原论文与作者代码 · 2026-12-06

- GraphRNN 将图生成分解为已生成图上的节点与边序列预测。代码 model.py 的循环读出直接参数化邻接动作。论文中的全图统计用于生成评价，所读实现没有 SLICES prefix 到周期标签的辅助头。[论文](https://proceedings.mlr.press/v80/you18a.html) · [代码](https://github.com/snap-stanford/GraphRNN/blob/master/model.py)
- GRAN 从部分图逐块生成边，重点是对待生成邻接的相关性建模。作者实现的 GRANMixtureBernoulli 是下一块概率，不是本实验的全图计数辅助监督。[论文](https://arxiv.org/abs/1910.00760) · [代码](https://github.com/lrjconan/GRAN/blob/master/model/gran_mixture_bernoulli.py)
- GraphGen 用 minimum DFS code 连接序列模型与图。选定序列方式和似然本身已有先例。[论文](https://arxiv.org/abs/2001.08184) · [代码](https://github.com/idea-iitd/graphgen)
- EDGE 显式建模未来度约束，按已知目标度与当前度的差处理稀疏去噪。剩余结构量作为建模信号已有直接先例。EDGE 属于已知或先抽目标度的条件去噪，本实验拟从 SLICES 前缀估计未知的最终统计。[论文](https://proceedings.mlr.press/v202/chen23k.html) · [作者实现](https://github.com/tufts-ml/graph-generation-EDGE)
- GraphMAE 的 encoder/decoder 恢复被遮掩节点特征。未来结构与掩码重建不是同一个监督变量，多任务或图辅助学习都已存在。[论文](https://arxiv.org/abs/2205.10803) · [模型源码](https://github.com/THUDM/GraphMAE/blob/main/graphmae/models/edcoder.py)
- CPC 用上下文预测未来表示。MTP 从同一前缀监督多个未来 Token。它们界定了未来预测及联合辅助头的近邻。本次不将改变辅助读出内容或改名主张为通用原创。MTP 作者代码链接未核实。[CPC](https://arxiv.org/abs/1807.03748) · [MTP 原文 §2, §5](https://arxiv.org/html/2404.19737)
- PICARD 在前缀解析时限制合法续写，基础模型不变。MatterGPT 原生 SLICES 和双属性接口已有源码。这里拟议改变的是训练目标，冻结 C2 仍是统一推理后端。[PICARD](https://aclanthology.org/2021.emnlp-main.779/) · [代码](https://github.com/ServiceNow/picard) · [MatterGPT](https://arxiv.org/abs/2408.07608) · [SLICES/原代码](https://github.com/xiaohang007/SLICES)

直接本地最接近的是 I16：同一主干从单一半程前缀预测完整周期图统计。P53/P54 对齐前缀后预测哪些具体关系、周期边尚未出现，属于更细的增量监督。PFGP 本轮区别限于在线可选的多语义点、已确立的非负剩余计数与验证更强的简单前缀对照。图统计辅助、预测未来、动态语法限制均已有先例。未在本轮来源中核实完全相同的多阶段周期计数训练，也没有足够证据声称首次或训练机制独立创新。

[P53](../../P53_periodic_graph_relation_prediction/reports/P53_decision.md) · [P54](../../P54_incremental_periodic_relation/reports/P54_decision.md) · [I16 逐位重演](../P247_i16_reproduction_and_prefix_audit/P247_I16_Reproduction.md)
