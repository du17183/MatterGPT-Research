# T02 周期事件级多步预测 的相关工作

| 方向 | 原论文与资料 | 监督、任务与机制 | 本地机制界限 |
| --- | --- | --- | --- |
| T02 | Gloeckle、Youbi Idrissi、Rozière、Lopez-Paz、Synnaeve，*Better & Faster Large Language Models via Multi-token Prediction*，ICML 2024。[原文](https://proceedings.mlr.press/v235/gloeckle24a.html) | 共享主干，多个未来位置平行头，从 token 序列中组合多步 CE。 | T02 的固定距离 K2 作为对照；新的监督字段是下一条完整周期边。此处部署仍单步 C2。论文准确源码版本未核查。 |
| T02 | You、Ying、Ren、Hamilton、Leskovec，*GraphRNN: Generating Realistic Graphs with Deep Auto-regressive Models*，ICML 2018。[原文](https://proceedings.mlr.press/v80/you18a.html) · [作者实现](https://github.com/JiaxuanYou/graph-generation) | 自回归单独分解节点生成和边生成，学习无向图分布。 | 周期边有整数镜像，作用作为训练辅助监督且不改 SLICES 主生成单元。 |
| T02 | Chen、Wang、He、Du、Hassoun、Xu、Liu，*Graph Generative Pre-trained Transformer*，ICML 2025。[原文](https://proceedings.mlr.press/v267/chen25bl.html) | 用节点集合/边集合序列化、训练接口学习通用图生成。 | 结构级监督和编码已有，T02 保留冻结序列并按 C2 语义对齐下一整边，实效必须胜过同三字段对照。官方代码版本未核查。 |
| T02 | Mahajan、Goyal、Youbi Idrissi、Pezeshki、Mitliagkas、Lopez-Paz、Ahuja，*Beyond Multi-Token Prediction: Pretraining LLMs with Future Summaries*，ICLR 2026。[原文](https://arxiv.org/abs/2510.14751) · [会议](https://proceedings.iclr.cc/paper_files/paper/2026/hash/693d7541bd31cca2dcb780abfd8d204c-Abstract-Conference.html) | 预测前缀之后的词袋摘要或逆向模型学得的摘要，作为辅助监督。 | 未来结构摘要作为辅助监督已有先例。T02 只预测已定义的确定周期边字段，输入不读取任意未来，价值需配对系统效果。官方代码未核查。 |
| T02 | Frydenlund、Wong、Lambert、Rudzicz，*Multi-Token Prediction and Alternative Tokenization Improve Learning Latent Multi-Hop Graph Search at Scale*，2026 预印本。[原文](https://arxiv.org/abs/2610.31439) | 在合成多跳图搜索上同时研究 MTP、tokenization 和训练数据结构。 | 图任务上 MTP 已存在。T02 自变量是对齐周期边语义；不能把其结果直接外推到图搜索或反之。官方代码未核查。 |
