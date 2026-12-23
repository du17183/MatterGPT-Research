# 论文与迁移范围

列出第一作者、arXiv 首次提交年份及原文链接。每个原型的差异和限制均单独标注。无需把来源方法本身当作论文新贡献。

### I01　Meng 等（2024）[PiSSA: Principal Singular Values and Singular Vectors Adaptation of Large Language Models](https://arxiv.org/pdf/2404.02948)
第四层双塔查询权重各取前 8 个奇异方向，学习其分解因子并减去初始矩阵，使原始残差冻结。改变内部查询的主奇异方向，区别于词表行搜索。小样本可能扭曲强方向。

### I02　Jiang 等（2024）[MoRA: High-Rank Updating for Parameter-Efficient Fine-Tuning](https://arxiv.org/pdf/2405.12130)
第五层将状态分成 16 个 32 维组，用一个共享方阵分别更新值通路，合成块对角映射。修改内部 V，有效秩不受单个方阵维数限制，块间共享可能过强。

### I03　Kopiczko 等（2023）[VeRA: Vector-based Random Matrix Adaptation](https://arxiv.org/pdf/2310.11454)
三层值分支共享两个冻结随机投影，只学习层内瓶颈和输出对角尺度。不学习低秩矩阵本身。与直接激活重标定不同，要求固定随机基覆盖有效方向。

### I04　Ben-Zaken 等（2021）[BitFit: Simple Parameter-efficient Fine-tuning for Transformer-based Masked Language-models](https://arxiv.org/pdf/2106.10199)
第二至五层分别学习每塔的查询、值和前馈输出偏移，不改原矩阵。通用偏置微调对照，参数量少，无法单凭已有方法迁移认定原创。

### I05　Wang 等（2022）[AdaMix: Mixture-of-Adaptations for Parameter-efficient Model Tuning](https://arxiv.org/pdf/2205.12410)
第四层训练期独立抽取下投影和上投影，推理分别均值合并。不在候选上搜索，单次前向一对矩阵。小样本使专家训练不足。

### I06　Sung 等（2022）[LST: Ladder Side-Tuning for Parameter and Memory Efficient Transfer Learning](https://arxiv.org/pdf/2206.06522)
第 2 至 5 层各取压缩状态，与窄旁路逐层插值，第五层注回主干。不是全模型替换。窄路径可能丢失早期精细信息。

### I07　Huang 等（2016）[Deep Networks with Stochastic Depth](https://arxiv.org/pdf/1603.09382)
拟合时随机跳过第三层的整块残差或按保留率缩放，更新下游适配器，部署恢复完整路径。跳过的是整层训练残差，未丢弃合法词。训练和部署存在分布差。

### I08　Jain 等（2023）[NEFTune: Noisy Embeddings Improve Instruction Finetuning](https://arxiv.org/pdf/2310.05914)
训练时对含条件位的两路输入嵌入加入长度归一的均匀独立噪声，梯度进入中间适配器。区别于输出态对抗梯度，不在生成时扰动 Token。弱属性可能被噪声淹没。

### I09　Sanh 等（2019）[DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter](https://arxiv.org/pdf/1910.01108)
训练中用停止梯度的末层分布给第四层附加 KL，对两者使用原冻结头进行对齐。不另训学生网络、不复用 W42 编辑器。中层未必适配末层投影。

### I10　van den Oord 等（2018）[Representation Learning with Contrastive Predictive Coding](https://arxiv.org/pdf/1807.03748)
用第四层状态区分三步之后同一序列和其他序列的第七层状态，构造时间对比损失。跨样本事件归属判别，区别于未来隐态回归或同相位词对比，推理不用未来状态。

### I11　Vaswani 等（2017）[Attention Is All You Need](https://arxiv.org/pdf/1706.03762)
第五层每个塔用本塔查询读另一塔的因果键值并学习通道混合。寻址整个可见历史，区别于逐位置交叉缝合。可能稀释自注意力。

### I12　Zadeh 等（2017）[Tensor Fusion Network for Multimodal Sentiment Analysis](https://arxiv.org/pdf/1707.07250)
第五层两塔分别压缩到八维，加常数 1 后外积，包含单分支项和交互项再分写两塔。未复用词表双线性读出。外积可能放大条件偏差。

### I13　El-Nouby 等（2021）[XCiT: Cross-Covariance Image Transformers](https://arxiv.org/pdf/2106.09681)
第六层查询头和第三层输出头计算归一化相关矩阵，回读第二层头响应。受跨维注意力启发，只在同一时刻跨层对齐，不用未来信息。头语义可能没有对应关系。

### I14　He 等（2021）[Towards a Unified View of Parameter-Efficient Transfer Learning](https://arxiv.org/pdf/2110.04366)
第五层和第二层共享投影，从当前状态中减去沿浅层方向的投影，只注入正交余量。论文提供适配框架，本地自拟去投影规则。可能删掉需要保留的语义。

### I15　Cho 等（2014）[Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation](https://arxiv.org/pdf/1406.1078)
第 2 至 6 层依深度更新同一 GRU，以 32 维门控记忆注回第六层。不是时间轴前缀分类。深度次序依赖可能引入迟滞。

### I16　Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)
相邻两条已完成边的平移向量取叉积、点积和模长平方，在第二个平移词后注回。本地自拟关系特征，序列相邻不保证空间相邻，非三维实际键角。

### I17　Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)
对历史平移累积三阶方阵，编码迹、二阶主子式和及行列式。二阶方向共现与上批净平移不同。不是严格周期秩，更不能证明三维有效性。

### I18　Ying 等（2021）[Do Transformers Really Perform Bad for Graph Representation?](https://arxiv.org/pdf/2106.05234)
在已看到第二端点时，以无向对编号计算此前及当前出现次数并查表注入。显式处理多重边，未修改合法集。相同端点可有不同合法平移。

### I19　Vinyals 等（2015）[Pointer Networks](https://arxiv.org/pdf/1506.03134)
在可见声明中按原子编号找元素位置，读取学习的元素表示进入第四层。固定引用已生成端点，不预测指针或重新排列声明。依赖正确的词表角色。

### I20　Kipf 与 Welling（2016）[Semi-Supervised Classification with Graph Convolutional Networks](https://arxiv.org/pdf/1609.02907)
仅用读到的成对编号累积对称邻接阵，取端点的一阶重数、二跳覆盖及闭合游走数。自行实现因果游走特征，未运行整图 GCN。忽略平移，未闭合的端点对也可参与。
