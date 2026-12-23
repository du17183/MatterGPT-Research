# Batch01 论文与开源实现

文献检索覆盖 2023–2026。采用三篇能映射到可运行读出或验证模块的工作。其他机制按本项目设计记录，未声称学界首创。未直接复制论文的模型、权重或基准数值。

|编号|来源及实现|核对的方法与本地差别|
|---|---|---|
|P1|Zihan Qiu、Zekun Wang、Bo Zheng、Zeyu Huang、Kaiyue Wen、Songlin Yang、Rui Men、Le Yu、Fei Huang、Suozhi Huang、Dayiheng Liu、Jingren Zhou、Junyang Lin，NeurIPS 2025，[Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free](https://papers.neurips.cc/paper_files/paper/2025/file/904e89bb4e632e75fb47f093b620b257-Paper-Conference.pdf)，[仓库](https://github.com/qiuzh20/gated_attention)|方法段对比门放置位置、粒度和非线性。I01 借鉴点积注意力后乘门，注意力只在同一 Token 的通道子块间计算，原模型时序注意力保持冻结。|
|P2|Shih-Yang Liu、Chien-Yi Wang、Hongxu Yin、Pavlo Molchanov、Yu-Chiang Frank Wang、Kwang-Ting Cheng、Min-Hung Chen，ICML 2024，[DoRA: Weight-Decomposed Low-Rank Adaptation](https://proceedings.mlr.press/v235/liu24bn.html)，[方法正文](https://arxiv.org/pdf/2402.09353)，[仓库](https://github.com/NVlabs/DoRA)|方法段将预训练权重拆为方向和幅值，低秩方向更新后按向量重新归一。I05 限于读出端，沿输出行分解，四类共享比例增益。低秩本身已有先例。|
|P3|Yury Gorishniy、Akim Kotelnikov、Artem Babenko，ICLR 2025，[TabM: Advancing Tabular Deep Learning With Parameter-Efficient Ensembling](https://proceedings.iclr.cc/paper_files/paper/2025/file/c1ba41c694834aeef91ae161711d4939-Paper-Conference.pdf)，[仓库](https://github.com/yandex-research/tabm)|§3.2 及后续方法讨论以成员独立缩放向量共享大矩阵。I16 取其共享方式，用五路声明输入和风险监督，未重现原表格基准。|

早期的普通差分注意力已有本地历史记录。核对 Tianzhu Ye、Li Dong、Yuqing Xia、Yutao Sun、Yi Zhu、Gao Huang、Furu Wei 的 [Differential Transformer](https://arxiv.org/pdf/2410.05258)（ICLR 2025，[仓库](https://github.com/microsoft/unilm/tree/master/Diff-Transformer)）后，确认双 softmax 相减已在 W39 讨论，未计入新机制。
