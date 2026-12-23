# 论文与迁移范围

列出第一作者、arXiv 首次提交年份及原文链接。每个原型的差异和限制均单独标注。无需把来源方法本身当作论文新贡献。

### I01　Zhang 与 Sennrich（2019）[Root Mean Square Layer Normalization](https://arxiv.org/pdf/1910.07467)
在第四层以按通道学习的 RMS 与 LayerNorm 差值，经冻结 QKV 矩阵同时修正三支。检验是否要保留被中心化丢掉的均值，不是全面替换归一化。

### I02　Shazeer（2020）[GLU Variants Improve Transformer](https://arxiv.org/pdf/2002.05202)
第五层 12 维瓶颈投影形成输入相关的 SiLU 门，乘入 2048 维原 GELU 激活。检验中间特征的竞争，保留原 FFN，不能声称复现整套 SwiGLU。

### I03　Ainslie 等（2023）[GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints](https://arxiv.org/pdf/2305.13245)
第六层每两个头共享 K 和 V 均值，学习原头与组中心的插值。测试共享偏置，缓存仍为八头，不主张节省显存。

### I04　Chowdhery 等（2022）[PaLM: Scaling Language Modeling with Pathways](https://arxiv.org/pdf/2204.02311)
第四层用注意力之前的输入再算并行 FFN，并学习替代原串联增量的比例。改变计算图的依赖关系，原型保留两次 FFN 计算。

### I05　Su 等（2021）[RoFormer: Enhanced Transformer with Rotary Position Embedding](https://arxiv.org/pdf/2104.09864)
第五层 Q 与 K 两两旋转，按头学习旋转增量，增量解码读取实际步号。W38 讨论过位置编码，本次验证在保留绝对位置的条件下小范围移植，不能归为新发明。

### I06　Vaswani 等（2017）[Attention Is All You Need](https://arxiv.org/pdf/1706.03762)
在第六层注意力写回前按归一化输入与可学习键的内积决定是否接收一个共享空消息。在注意力路径后增设拒收通路，不删除历史键，不改变硬掩码。公共向量可能吞掉有用信息。

### I07　Zbontar 等（2021）[Barlow Twins: Self-Supervised Learning via Redundancy Reduction](https://arxiv.org/pdf/2103.03230)
训练时将第四层双塔投影到 24 维，在有效位置上使跨相关矩阵接近单位阵。把两种条件表示看作两视图，风险是过分抹掉条件差别。

### I08　Yoo 与 Kweon（2019）[Learning Loss for Active Learning](https://arxiv.org/pdf/1905.03677)
用第四层表示回归逐词停止梯度的 log(1+交叉熵)，用 Huber 型误差训练。只使用损失预测思路，不进行主动选样，推理时移除辅助头。

### I09　Devlin 等（2018）[BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://arxiv.org/pdf/1810.04805)
训练时池化第四层有效状态，区分同一样本的条件塔与批内错位的塔。借用成对一致性目标，不传入未来状态，异组成负对未必能排除捷径。

### I10　Houlsby 等（2019）[Parameter-Efficient Transfer Learning for NLP](https://arxiv.org/pdf/1902.00751)
在中层 Adapter 上预测剩余平移标记数的奇偶、被三整除和被五整除的标签，只有训练使用后缀。论文提供适配器接口，算术目标为本地假设，可能仅记住长度。

### I11　Arevalo 等（2017）[Gated Multimodal Units for Information Fusion](https://arxiv.org/pdf/1702.01992)
第四层以双塔联合状态生成逐通道门，在 32 维空间合并两支非线性映射，共同写回双塔。与线性跨塔混合及乘积特征不同。共同写回可能损失属性分工，与 Batch04 的 I11 无关。

### I12　Shazeer 等（2017）[Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer](https://arxiv.org/pdf/1701.06538)
第二层产生四选二路由权重，控制第六层特征经过哪些专家回写。路由器与专家跨深度，原型用稠密张量执行，不声称加速。

### I13　Chen 等（2018）[Neural Ordinary Differential Equations](https://arxiv.org/pdf/1806.07366)
把残差层看作离散轨迹，在第五层反馈过去四个深度的三阶差分。仅借用深度动力系统观点，未求解连续方程。差分可能放大噪声。

### I14　Huang 与 Belongie（2017）[Arbitrary Style Transfer in Real-time with Adaptive Instance Normalization](https://arxiv.org/pdf/1703.06868)
第五层按八组通道将一塔状态的标准差向另一塔迁移并保留本塔均值。只跨塔传递二阶尺度，无均值替换，可能混淆属性量纲。

### I15　Kimi Team（2026）[Attention Residuals](https://arxiv.org/pdf/2603.15031)
第六层从前五层归一化表示按坐标取中位数，按通道写回稳健偏差。沿用跨深度访问，以非线性次序统计量取代加权注意力，可能压低关键少数通道。

### I16　Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)
第四层仅在平移位置取当前符号在此前含本步的对数频数，通过线性映射回写。借鉴可加聚合，不在池间调权，缺少端点语义。

### I17　Ying 等（2021）[Do Transformers Really Perform Bad for Graph Representation?](https://arxiv.org/pdf/2106.05234)
检测已闭合边两端编号相等的事件，在平移时刻用累计自环数调节主干。局部前缀图结构编码，不使用完整目标图，自环少时信号弱。

### I18　Shaw 等（2018）[Self-Attention with Relative Position Representations](https://arxiv.org/pdf/1803.02155)
第四层在连续数字端点处嵌入有向编号差，范围截断至正负七。把相对关系从词位置迁移至图编号，原子序号更换可能破坏表达。

### I19　Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)
第六层从已闭合边聚合每个端点被非零平移触及的轴，再向当前端点写回覆盖数。取邻接消息聚合思路，轴覆盖并非真实周期秩。

### I20　Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)
第五层按绝对平移的三位掩码查 Walsh 特征，因果累积后检测各奇偶投影是否均已出现两种符号。论文仅提供集合聚合思路。此处使用有限群奇偶特征，区别于二阶矩和单个符号计数，忽略方向与端点。
