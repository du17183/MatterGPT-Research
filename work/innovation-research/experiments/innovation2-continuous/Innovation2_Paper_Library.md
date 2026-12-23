# Batch01 论文与开源实现

文献检索覆盖 2023–2026。采用三篇能映射到可运行读出或验证模块的工作。其他机制按本项目设计记录，未声称学界首创。未直接复制论文的模型、权重或基准数值。

|编号|来源及实现|核对的方法与本地差别|
|---|---|---|
|P1|Zihan Qiu、Zekun Wang、Bo Zheng、Zeyu Huang、Kaiyue Wen、Songlin Yang、Rui Men、Le Yu、Fei Huang、Suozhi Huang、Dayiheng Liu、Jingren Zhou、Junyang Lin，NeurIPS 2025，[Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free](https://papers.neurips.cc/paper_files/paper/2025/file/904e89bb4e632e75fb47f093b620b257-Paper-Conference.pdf)，[仓库](https://github.com/qiuzh20/gated_attention)|方法段对比门放置位置、粒度和非线性。I01 借鉴点积注意力后乘门，注意力只在同一 Token 的通道子块间计算，原模型时序注意力保持冻结。|
|P2|Shih-Yang Liu、Chien-Yi Wang、Hongxu Yin、Pavlo Molchanov、Yu-Chiang Frank Wang、Kwang-Ting Cheng、Min-Hung Chen，ICML 2024，[DoRA: Weight-Decomposed Low-Rank Adaptation](https://proceedings.mlr.press/v235/liu24bn.html)，[方法正文](https://arxiv.org/pdf/2402.09353)，[仓库](https://github.com/NVlabs/DoRA)|方法段将预训练权重拆为方向和幅值，低秩方向更新后按向量重新归一。I05 限于读出端，沿输出行分解，四类共享比例增益。低秩本身已有先例。|
|P3|Yury Gorishniy、Akim Kotelnikov、Artem Babenko，ICLR 2025，[TabM: Advancing Tabular Deep Learning With Parameter-Efficient Ensembling](https://proceedings.iclr.cc/paper_files/paper/2025/file/c1ba41c694834aeef91ae161711d4939-Paper-Conference.pdf)，[仓库](https://github.com/yandex-research/tabm)|§3.2 及后续方法讨论以成员独立缩放向量共享大矩阵。I16 取其共享方式，用五路声明输入和风险监督，未重现原表格基准。|

早期的普通差分注意力已有本地历史记录。核对 Tianzhu Ye、Li Dong、Yuqing Xia、Yutao Sun、Yi Zhu、Gao Huang、Furu Wei 的 [Differential Transformer](https://arxiv.org/pdf/2410.05258)（ICLR 2025，[仓库](https://github.com/microsoft/unilm/tree/master/Diff-Transformer)）后，确认双 softmax 相减已在 W39 讨论，未计入新机制。


# Batch02 新文献与机制边界

* P4，Weiyang Liu、Zeju Qiu、Yao Feng、Yuliang Xiu、Yuxuan Xue、Longhui Yu、Haiwen Feng、Zhen Liu、Juyeon Heo、Songyou Peng、Yandong Wen、Michael J. Black、Adrian Weller、Bernhard Schölkopf，ICLR 2024，[Parameter-Efficient Orthogonal Finetuning via Butterfly Factorization](https://arxiv.org/html/2311.06243v2)，[项目与会议](https://boft.wyliu.com/)，[代码](https://github.com/wy1iu/butterfly-oft)。方法段用分解的正交变换共享调整预训练权重。I03 采用三个固定间距的成对旋转，使所有输出行的内积在实数下保持不变，未复刻论文训练规模。
* P5，Xiaohu Chai、Tianyu Zhou、Keyang Hu、Jianfeng Tan、Tiwei Bie、Anqi Shen、Dawei Shen、Qi Xing、Shun Song、Tongkai Yang、Le Gao、Feng Yu、Zhengyu He、Dong Du、Yubin Xia、Kang Chen、Yu Chen，OSDI 2025，[Fork in the Road: Reflections and Optimizations for Cold Start Latency in Production Serverless Systems](https://www.usenix.org/conference/osdi25/presentation/chai-xiaohu)，[方法正文](https://www.usenix.org/system/files/osdi25-chai-xiaohu.pdf)，[AFaaS 公开轨迹](https://github.com/antgroup/AFaaS)。方法第 4 节讨论种子分层、运行时调用和资源准备。公开轨迹与可复现实验的运行时代码分开。I11 借鉴祖先状态共享，按本机导入成本估计 D4 是否应从几何进程派生。冷启动到 D4 计入全部初始化时间。

历史差异见 [前批机制和源码散列](history/batch01.json)。统一加载和进程写时复制已用于原共享快版。I11 的增量限于跨异构阶段的状态继承和代价选择。两种可选执行计划即使节约了时间，也仍需隔离提前启动贡献。


# Batch03 文献与实现

P6，Chuin Wei Tan、Marc L. Descoteaux、Mit Kotak、Gabriel de Miranda Nascimento、Seán R. Kavanagh、Laura Zichi、Menghang Wang、Aadit Saluja、Yizhong R. Hu、Tess Smidt、Anders Johansson、William C. Witt、Boris Kozinsky、Albert Musaelian，[High-performance training and inference for deep equivariant interatomic potentials](https://arxiv.org/abs/2504.16068)，2025 年预印本版本，[方法 §II](https://arxiv.org/html/2504.16068v1)，[NequIP 源码](https://github.com/mir-group/nequip)。方法覆盖计算图转化、训练及推理编译、张量运算优化。采用预印本身份，不推断会议。

I11 的本地假设来自检查冻结 P0 与 TorchScript 实际调用链。E3 使用的 P0 只读取总能量，完整接口还包含位置和应变的反向求导。保留同一模型字节、邻接、化学势校正和单位，把 P0 的单结构调用限定在能量子图，其他输入回到原调用。B3 仍需要力，保持原样。没有把论文的编译器贡献或通用自动微分裁剪主张为原创。

另一因子只复用 [Batch02-I11](../innovation2-batch02/I11/README.md)。与原有 D4 启动优化分开比较。其余方案为自拟任务组合，未主张基础算法本身首次出现。


# Batch04 文献与复现边界

P7，Shaowen Wang、Linxi Yu、Jian Li，[LoRA-GA: Low-Rank Adaptation with Gradient Approximation](https://arxiv.org/abs/2407.05000)，2024，按 arXiv 预印本版本引用。[方法第 3.2 至 3.4 节](https://arxiv.org/html/2407.05000v1)及[作者实现](https://github.com/Outsider565/LoRA-GA)。该文用梯度的奇异向量分别初始化低秩因子，并在基座补偿初值。I03 取首个训练小批次的因果续写读出梯度，用互斥的两个八维子空间初始化，在读出函数内减去初始乘积。没有修改原模型张量、复现作者的大模型训练或声称这一初始化是自主首创。

I11 使用本地 Python 导入时间、实际源码符号引用和冻结代理输出开发。已知技术包括延迟加载、可选依赖隔离和按需执行。上一批 I11 原样保留作强对照。只将跨三进程识别多个引入源、按调用者选择延迟边并实测输出一致性作为本批研究对象，不能据此主张通用延迟加载首创。其余 B 项为本任务具体组合。
