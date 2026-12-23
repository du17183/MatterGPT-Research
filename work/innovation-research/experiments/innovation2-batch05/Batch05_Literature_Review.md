# 原始论文与本轮迁移边界

列出第一作者或双作者，年份按 arXiv 首次提交，I17 使用 AAAI 1998 Workshop 原文。按方法核对，均只实现迁移子机制。未复跑原论文数据集，也未把已有算法列为原创。

### I01　Shazeer 等（2020）[Talking-Heads Attention](https://arxiv.org/pdf/2003.02436)
将单步状态分为 8 个 64 维切片，在 4 个头的 softmax 前后混合。区别于 B04 差分头，学习两个跨头投影，沿切片而非时间计算。风险为切片不对应真实原子，未必可迁移。

### I02　Ho 等（2019）[Axial Attention in Multidimensional Transformers](https://arxiv.org/pdf/1912.12180)
将状态排为 4×4×32，沿两轴依次注意力并做残差。B02 Sinkhorn 使用双随机归一化，这里串联两次轴向通信。风险为人为网格可能无物理意义。

### I03　Trask 等（2018）[Neural Arithmetic Logic Units](https://arxiv.org/pdf/1808.00508)
对 32 维投影并置加法与对数乘法，门控后送回状态。B01 双线性没有对数域运算，现用截断的连续加乘门。风险为数值截断抹平罕见状态。

### I04　Bai 等（2019）[Deep Equilibrium Models](https://arxiv.org/pdf/1909.01377)
对列绝对和做上界约束，共享参数展开十次。不同于 B03 联想寻址。借用固定点思想，显式反传，无隐式求根。风险为多重小算子增加时延。

### I05　Fu 等（2023）[Monarch Mixer: A Simple Sub-Quadratic GEMM-Based Architecture](https://arxiv.org/pdf/2310.12109)
16 个 32 维块后对每一列使用不同的 16 维混合。B03 Kronecker 在组间共享因子，此处随组及列改变，仅迁移通道因子。风险为小矩阵访存开销可抵消节省。

### I06　Yu 等（2020）[Gradient Surgery for Multi-Task Learning](https://arxiv.org/pdf/2001.06782)
在共享读出参数空间计算三类梯度，按固定环序去除负投影。B04 是词类概率矩，这里直接改变反传方向，含终止位所属相位。风险为冲突可能本来就有用。

### I07　Liang 等（2021）[R-Drop: Regularized Dropout for Neural Networks](https://arxiv.org/pdf/2106.14448)
对同一状态独立丢弃两次，最小化对称 KL 和平均交叉熵。B01 恢复隐态，本项约束输出分布；仅训练读出。风险为增加训练成本，分布偏平。

### I08　Chen 等（2023）[Symbolic Discovery of Optimization Algorithms](https://arxiv.org/pdf/2302.06675)
用独立快慢动量权重计算参数步长符号并衰减参数。替代自适应二阶更新，属于优化器迁移对照，无新网络。风险为同一学习率可能不适合符号步长。

### I09　Chen 与 He（2020）[Exploring Simple Siamese Representation Learning](https://arxiv.org/pdf/2011.10566)
两个遮蔽视图经共享投影和单侧预测对齐。B01 同角色对比包含负例，本项无负例且使用停止梯度，部署移除预测器。风险为视图过于相似，可能忽略真实结构。

### I10　Clark 等（2020）[ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators](https://arxiv.org/pdf/2003.10555)
训练时用当前分布替换教师目标，检测替换结果是否真实改变。不用编辑已生成候选，不送入未来 Token，不加第二个在线模型。风险为辅助任务可能学习频率偏差。

### I11　Liu 等（2026）[Foundry: Template-Based CUDA Graph Context Materialization for Fast LLM Serving Cold Start](https://arxiv.org/pdf/2604.06664)
首桶预捕获，首次跨桶保存设备状态及预热会触及的 KV 行，捕获后原址恢复。参考论文持久化模板；本地为按需捕获。与 B04-I11 进程依赖裁剪、B04-I12 掩码表无关。风险为长尾序列会触发所有桶。

### I12　Yang 等（2021）[Equality Saturation for Tensor Graph Superoptimization](https://arxiv.org/pdf/2101.01332)
在不可变索引作用域内提取公共整数表达式，使掩码与所有层读写共享。参考等价重写思想，不构造等价图，与 B01 联合散写不同，K/V 写操作保留。风险为小整数核可能被其他阶段掩盖。

### I13　Yang 等（2017）[Breaking the Softmax Bottleneck: A High-Rank RNN Language Model](https://arxiv.org/pdf/1711.03953)
三个专家共享底座，训练内搜索目标词最优专家并加边际损失，在线精确边际化。有别于手工改采样权重，无额外生成分支，加入硬分配辅助项。风险为专家可能坍缩。

### I14　Mikolov 等（2013）[Distributed Representations of Words and Phrases and their Compositionality](https://arxiv.org/pdf/1310.4546)
仅用拟合集频率贪心合并最小两节点；修正子树概率比并沿路径还原全词表。B02 词表树仅剪更新，本项改变分支概率并解码所有叶，仍执行原 C2 掩码。风险为频率相近不代表结构相近。

### I15　Wang 等（2018）[Comparing the Max and Noisy-Or Pooling Functions in Multiple Instance Learning for Weakly Supervised Sequence Learning Tasks](https://arxiv.org/pdf/1804.01146)
将出现词视为危险事件，学习并联失败概率。无需后缀，与 B02 证据头不同，直接组合生存概率。风险为词相关会重复计数。

### I16　Agarwal 等（2020）[Neural Additive Models: Interpretable Machine Learning with Neural Nets](https://arxiv.org/pdf/2004.13912)
逐特征用独立 6 通道非线性后减去零点，汇总为风险。B03 卷积共享权重学习邻域，本项独立单变量函数。风险为不能表示联合结构。

### I17　McCallum 与 Nigam（1998）[A Comparison of Event Models for Naive Bayes Text Classification](https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf)
按训练类别估计平滑的出现和缺席概率，学习似然比温度与偏置。B04 收缩密度基于连续二阶统计，本项二元生成模型显式处理缺席。风险为独立性不成立时失准。

### I18　He（2024）[Mixture of A Million Experts](https://arxiv.org/pdf/2407.04153)
两个 12 键表联合索引 144 个单神经元专家，保留 8 个响应。B04 近邻读训练样本，此处学习组合键和值。小规模稠密算后门控。风险为不能推断大规模稀疏加速。

### I19　Ma 等（2024）[The Era of 1-bit LLMs: All Large Language Models are in 1.58 Bits](https://arxiv.org/pdf/2402.17764)
两个投影按均值绝对值做三值投影，以直通梯度训练。B03 搜索量化码本，此处在训练中量化新增投影，无专用整型核。风险为FP32 模拟不意味着加速。

### I20　Bojanowski 等（2016）[Enriching Word Vectors with Subword Information](https://arxiv.org/pdf/1607.04606)
带边界二三元组词典，归一计数矩阵映射词表残差。B04 轴对只处理平移词，本项按词面共享所有输出词，不改分词。风险为相同字符并不保证相同语义。

## 原作者项目
[SimSiam](https://github.com/facebookresearch/simsiam)、[ELECTRA](https://github.com/google-research/electra)、[fastText](https://github.com/facebookresearch/fastText) 仅用于方法核对。所有计时来自本机仓库。
