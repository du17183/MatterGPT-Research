# 论文与迁移范围

列出第一作者、arXiv 首次提交年份及原文链接。每个原型的差异和限制均单独标注。无需把来源方法本身当作论文新贡献。

### I01　Liu 等（2024）[DoRA: Weight-Decomposed Low-Rank Adaptation](https://arxiv.org/pdf/2402.09353)
第四层对两塔冻结 Q 权重的每行分离模长和方向，以低秩更新方向并额外训练每行模长。未把读出层按词类缩放，学习的是注意力打分方向，部署原型不合并投影。

### I02　Hyeon-Woo 等（2021）[FedPara: Low-Rank Hadamard Product for Communication-Efficient Federated Learning](https://arxiv.org/pdf/2108.06098)
第五层以两份独立因子积的逐元素乘积构造 V 更新矩阵。复用矩阵参数化，无联邦训练。与块对角更新不同，两个方向均需学习。

### I03　Yuan 等（2024）[Bridging the Gap Between Low-Rank and Orthogonal Adaptation via Householder Reflection Adaptation](https://arxiv.org/pdf/2405.17484)
在第五层的 K 入缓存前串联八个 Householder 反射，成对同向初始化，仅旋转键。Q 不随之旋转，故改变匹配，单键模长不变。整体 512 维正交不能保证每头范数不变。

### I04　Chen 等（2020）[Dynamic ReLU](https://arxiv.org/pdf/2003.10027)
由第四层输入动态给出每组两条直线的斜率截距，取最大值后与激活作残差融合。改变激活曲线，区别于仅乘一个输入门。控制分支可能过拟合。

### I05　Woo 等（2023）[ConvNeXt V2: Co-designing and Scaling ConvNets with Masked Autoencoders](https://arxiv.org/pdf/2301.00808)
在第五层对一个词的八个头计算响应长度除以头间均值，学习相对响应反馈。将全局响应归一化局限于单词，避免未来信息，幅值不代表重要度。

### I06　Bhojanapalli 等（2020）[Low-Rank Bottleneck in Multi-head Attention Models](https://arxiv.org/pdf/2002.07028)
以额外的一条 128 维查询对第六层两个头拼接后的历史键同时寻址，聚合其值并回写。测试单头打分维度瓶颈，不使用新缓存，但增加一次注意力。

### I07　Zuo 等（2020）[Transformer Hawkes Process](https://arxiv.org/pdf/2002.09291)
从第四层有效端点预测到下一次同编号出现的等待区间，包括未再出现一类。借用事件时间建模，未拟合连续强度函数。与记录已经过去的时间区别在于目标为未来等待。

### I08　Houlsby 等（2019）[Parameter-Efficient Transfer Learning for NLP](https://arxiv.org/pdf/1902.00751)
在普通中层适配器上辅助预测下一个平移是否为本序列首次出现，只在平移目标上计算。适配器沿用原理，标签为本地设计，推理不看下一个词。区别于直接写入当前符号次数。

### I09　Takase 与 Okazaki（2019）[Positional Encoding to Control Output Sequence Length](https://arxiv.org/pdf/1904.07418)
由有效隐藏态预测完整边累计进度的八分位区间，分母仅在训练阶段出现。采用相对进度监督，不要求推理知道总长，容易依赖绝对位置。

### I10　Kipf 与 Welling（2016）[Variational Graph Auto-Encoders](https://arxiv.org/pdf/1611.07308)
第四层对所有闭合边的中间表示计算余弦相似度，预测两条边是否有同一首端点。只参考关系内积解码器，不引入变分图编码器。辅助目标只在训练使用，有记忆编号的风险。

### I11　Huang 等（2016）[Densely Connected Convolutional Networks](https://arxiv.org/pdf/1608.06993)
第六层把第一、二、三、五层状态并列拼接，统一降到 32 维再非线性回写。保留层间独立坐标直至投影，不是注意力求和，新增投影尺寸较大。

### I12　Srivastava 等（2015）[Highway Networks](https://arxiv.org/pdf/1505.00387)
第六层由局部输入生成逐词逐维通行门，选择保留第二层输入或接受深层组合。改变远端捷径，区别于同深度两塔门控，不减少前向。

### I13　Yu 与 Koltun（2015）[Multi-Scale Context Aggregation by Dilated Convolutions](https://arxiv.org/pdf/1511.07122)
从两层历史值取一、二、四步延迟，以深度和时间联合卷积回写。与单层移位、动态短边窗不同，直接学习二维非连续模板。仅六参数。

### I14　Li 等（2020）[DeeperGCN: All You Need to Train Deeper GCNs](https://arxiv.org/pdf/2006.07739)
将五层状态增量投影到正特征空间，取三次幂均值返回深层。借用幂均值聚合，不构造新 GNN，强调强增量可能放大异常。

### I15　Monga 等（2019）[Algorithm Unrolling: Interpretable, Efficient Deep Learning for Signal and Image Processing](https://arxiv.org/pdf/1912.10557)
把当前层和四个历史状态投影到低维，以四步展开的带正则线性迭代近似拟合当前状态，把剩余信息写回。监督目标仍为 MLE，与相邻单步正交化不同，展开增加推理开销，没有改变物理求解器。

### I16　Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)
将闭合边平移给首尾节点累加相反有向消息，当前端点读取局部净向量。定向通量与非负轴覆盖不同，正负抵消可能隐去复杂性。

### I17　Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)
原子声明数减去已出现的端点编号集合大小，端点时向中层回写剩余覆盖。计数只估计当前覆盖缺口，不更改合法词集合，不能保证连通。

### I18　Hamilton 等（2017）[Inductive Representation Learning on Large Graphs](https://arxiv.org/pdf/1706.02216)
由两端编号回读原子声明，计算已完成边中同元素边比例并写回区间嵌入。借鉴节点属性聚合。比单点元素读取多一层关系统计，单元素体系退化。

### I19　Zuo 等（2020）[Transformer Hawkes Process](https://arxiv.org/pdf/2002.09291)
闭合边后有限状态统计连续重复同一行起点的次数，最多回看四条边。事件模型提供动机。此处用连续出现而非历史总频率，不建模连续时间。

### I20　Shaw 等（2018）[Self-Attention with Relative Position Representations](https://arxiv.org/pdf/1803.02155)
比较相邻边首端和尾端编号相对顺序，对六个升平降计数归一化后回写。使用相邻边序列的序统计，与同一边的编号差不同，依赖线性化次序。
