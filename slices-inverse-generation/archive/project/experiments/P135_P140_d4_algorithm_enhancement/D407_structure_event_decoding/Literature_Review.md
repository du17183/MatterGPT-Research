# D407 相关工作

核查日期 2026-12-02。

| 方向 | 文献 | 算法 | 对照 | 源码 |
| --- | --- | --- | --- | --- |
| D407 | Vijayakumar 等，*Diverse Beam Search: Decoding Diverse Solutions from Neural Sequence Models*，2016 预印本及 2018 AAAI 版本。[原文](https://arxiv.org/abs/1610.02424) | 分组 Beam 目标加入组间差异项，可按 token Hamming 距离惩罚。 | 结构事件臂保持单步合法支持，用周期边 motif 的边际重叠作代价。DBS 对照采用固定宽度 8、八组、每组 1 搜索的专门配置。 | 论文源码版本未核查 |
| D407 | Scholak、Schucher、Bahdanau，*PICARD: Parsing Incrementally for Constrained Auto-Regressive Decoding from Language Models*，EMNLP 2021。[原文 DOI](https://aclanthology.org/2021.emnlp-main.779/) | SQL 自回归增量语法检查，拒绝不可接受 token。 | C2 的语法合法集合已冻结。D407 干预在该集合内发生，只装载在完成整条周期边的动作位置。 | [PICARD](https://github.com/ServiceNow/picard) |
| D405、D407、D408 | Xiao 等，*An invertible crystal representation for high-throughput generative modeling of materials*，Nature Communications 2023。[原文 DOI](https://www.nature.com/articles/s41467-023-42870-7) | 周期结构串、反演及结构生成。 | SLICES 图表示、周期边和重构属于已有技术。本轮的机制结论限定于遗留 MatterGPT 权重与冻结语法。 | [SLICES 版本历史](https://github.com/xiaohang007/SLICES/releases) |

[全量原创性核查](../P140_Literature_Novelty_Audit.md)
