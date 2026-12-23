# 论文与迁移范围

列出第一作者、arXiv 首次提交年份及原文链接。每个原型的差异和限制均单独标注。无需把来源方法本身当作论文新贡献。

### I01　Bachlechner 等（2020）[ReZero Is All You Need: Fast Convergence at Large Depth](https://arxiv.org/pdf/2003.04887)
以零初始化的修正标量控制前六层每一塔的整个块更新步长。保留原残差，新增系数从零学习扰动。区别于逐通道 FFN 重标定。

### I02　Fortunato 等（2017）[Noisy Networks for Exploration](https://arxiv.org/pdf/1706.10295)
中层降维适配器的回投矩阵在训练中加入行列因子噪声，学习各位置噪声尺度，部署用均值。区别于输入嵌入噪声及随机适配器切换，未做强化学习。

### I03　Lan 等（2019）[ALBERT: A Lite BERT for Self-supervised Learning of Language Representations](https://arxiv.org/pdf/1909.11942)
第二至六层复用同一非线性瓶颈，以共享权重重复写回。仅绑定新增分支，区别于各层单独适配或共享随机基。调用次数增加。

### I04　He 与 Hofmann（2023）[Simplifying Transformer Blocks](https://arxiv.org/pdf/2311.01906)
学习第四层每头当前值和因果历史均值的带符号修正，合入注意力输出。保留原注意力路径，检验信息中心化。多算一次前缀聚合。

### I05　Xiong 等（2020）[On Layer Normalization in the Transformer Architecture](https://arxiv.org/pdf/2002.04745)
用第四层块前的均值方差校正块后输出，插值回写。受归一化位置启发，跨整块做统计匹配，不交换双塔的统计量。

### I06　Hu 等（2021）[LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/pdf/2106.09685)
第四层共用降维投影产生两个增量，分别加到 Q 和 K，V 减去二者之和，逐通道限制更新和为零。零和约束为本地假设，原文仅提供低秩适配原理。三种特征未必同基，不主张保持注意力分布。

### I07　Su 等（2022）[A Contrastive Framework for Neural Text Generation](https://arxiv.org/pdf/2202.06417)
第四层比较同一序列内间隔三的倍数且目标词不同的状态，对余弦超阈值的对惩罚。借用对比训练，不执行候选重排，不使用检索原型。异词仍可能语义近似。

### I08　Zoph 等（2022）[ST-MoE: Designing Stable and Transferable Sparse Expert Models](https://arxiv.org/pdf/2202.08906)
计算有效位置 logsumexp 的平方均值，辅助约束中层适配器。借用 z-loss，在冻结读出下只训练中层，无专家路由。

### I09　Houlsby 等（2019）[Parameter-Efficient Transfer Learning for NLP](https://arxiv.org/pdf/1902.00751)
训练时按监督位置一分为二，后段平均交叉熵超过停止梯度的前段才追加后段损失。本地生成过程目标，论文仅作适配器来源。不能保证消除推理偏移。

### I10　Kipf 与 Welling（2016）[Variational Graph Auto-Encoders](https://arxiv.org/pdf/1611.07308)
用第六层同一条件塔两个头的历史键内积重建上一个同编号位置，因果分类损失仅反传更新第四层适配器。借用关系内积解码，目标是唯一先前位置而非无向同源分类。无辅助部署逻辑。

### I11　Ha 等（2016）[HyperNetworks](https://arxiv.org/pdf/1609.09106)
第一层逐词生成八维通路上的八乘八矩阵，在第六层做动态线性变换。连续合成参数，不进行离散专家路由。额外小矩阵乘法可能较慢。

### I12　Choi 等（2018）[PACT: Parameterized Clipping Activation for Quantized Neural Networks](https://arxiv.org/pdf/1805.06085)
第二层给第五层 FFN 残差产生八个随输入变化的对称截断阈值，软写回裁剪增量。只借鉴学习截断阈值，不量化权重。过强截断可能压制稀有事件。

### I13　Huang 等（2016）[Densely Connected Convolutional Networks](https://arxiv.org/pdf/1608.06993)
在四层注意力消息上计算和及三个符号对比，逐项 tanh 再联合压缩投影。跨层访问借用稠密连接，非线性之前做固定变换。指标依赖头坐标的跨层对齐。

### I14　Arevalo 等（2017）[Gated Multimodal Units for Information Fusion](https://arxiv.org/pdf/1702.01992)
以两层塔间逐维绝对差决定四个来源的权重，向当前塔写回与共同值的差。同时使用两塔和两个深度的分歧，区别于同层单门。分歧不等于不可靠。

### I15　He 等（2016）[Identity Mappings in Deep Residual Networks](https://arxiv.org/pdf/1603.05027)
提取五层残差路径上的逐通道增量，用带偏置最大值与原最大值的差作用于第六层。由残差路径观点提出的次序统计更新，梯度只流向获胜深度，存在饥饿风险。

### I16　Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)
在第三条闭合边起计算连续三条平移的有符号混合积类别。仅借鉴结构消息写入，以三向量的秩与手性线索替代两向量转角，不代表完整周期秩。

### I17　Hamilton 等（2017）[Inductive Representation Learning on Large Graphs](https://arxiv.org/pdf/1706.02216)
对闭合边统计两端全新与单端全新的事件，累计后向第四层回写。以邻域是否出现定义扩张过程，不追踪真实连通分量数量，不修改 C2。

### I18　Vaswani 等（2017）[Attention Is All You Need](https://arxiv.org/pdf/1706.03762)
按因果位置比对当前长度一到三的后缀是否曾经出现，将最长匹配级别写入第四层。匹配长度是本地前缀特征，不复制后继词，不重生成后缀。

### I19　Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)
按元素词表计算声明种类数和原子数的比值、种类数与规模，对当前端点提供组成上下文。无固定偏移，排除对称标记。仅条件统计，单一组成内部没有独立变化。

### I20　Zuo 等（2020）[Transformer Hawkes Process](https://arxiv.org/pdf/2002.09291)
每个轴回溯上次非零平移，累积方向反转比例和观测稀疏度，写入第六层。只借用事件历史的思路，按轴跳过零事件，区别于相邻平移夹角。
