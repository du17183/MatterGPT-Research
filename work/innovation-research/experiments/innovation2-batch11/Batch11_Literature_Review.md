# 论文与迁移范围

列出第一作者、arXiv 首次提交年份及原文链接。每个原型的差异和限制均单独标注。无需把来源方法本身当作论文新贡献。

### I01　Gal 与 Ghahramani（2015）[A Theoretically Grounded Application of Dropout in Recurrent Neural Networks](https://arxiv.org/pdf/1512.05287)
在第 4 层为六路抽取六张瓶颈单元可见表，每条全序列沿用一次固定抽样。借鉴时间一致 dropout，未改变注意力允许边。与训练时随机失活后推理取平均不同。

### I02　Wen 等（2020）[BatchEnsemble: An Alternative Approach to Efficient Ensemble and Lifelong Learning](https://arxiv.org/pdf/2002.06715)
在第 4 层对每路 V 的投影输入、输出设置专属因子，隐式形成六个共享权重的成员。六个成员各负责一个提议，不额外采样也不平均词分布。

### I03　van den Oord 等（2016）[Conditional Image Generation with PixelCNN Decoders](https://arxiv.org/pdf/1606.05328)
第三层以三个向量及对应反向量构成六种生成全程共享的隐变量。原文参考条件自回归思想，反向配对由本地设计。层内扰动和为零不代表概率不变。

### I04　Shazeer 等（2017）[Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer](https://arxiv.org/pdf/1701.06538)
在第 4 层计算六维路由分布，每路只拿对应的分量控制同一个值函数。不是前批浅层四选二专家，分工依赖预定成员身份，未稀疏化计算。

### I05　Michel 等（2019）[Are Sixteen Heads Really Better than One?](https://arxiv.org/pdf/1905.10650)
第四层以成员号循环重接各头输出，按头学习重接路径与原输出的插值。参考头的可替代性，未删头。与通用投影不同，候选使用不同通路。

### I06　Blundell 等（2015）[Weight Uncertainty in Neural Networks](https://arxiv.org/pdf/1505.05424)
固定六组标准噪声，第四层预测隐向量叠加可学习尺度噪声，训练约束尺度偏离单位高斯的代价。借鉴变分噪声思想，未估计完整权重后验。固定噪声避免每步重抽。

### I07　Mao 等（2019）[Mode Seeking Generative Adversarial Networks for Diverse Image Synthesis](https://arxiv.org/pdf/1903.05628)
对同一条件向量的六种潜码干预，鼓励瓶颈回写距离与码间距成比例。在中层条件位置估计响应，无对抗网络，无额外生成。分支差异可能被后层抵消。

### I08　Chen 等（2016）[InfoGAN: Interpretable Representation Learning by Information Maximizing Generative Adversarial Nets](https://arxiv.org/pdf/1606.03657)
第四层注入学习向量，第六层用池化状态恢复通路编号，部署移去预测头。候选号独立于真值，和真实结构模式条件化不同，可能只记住身份。

### I09　Kulesza 与 Taskar（2012）[Determinantal Point Processes for Machine Learning](https://arxiv.org/pdf/1207.6083)
通过中心化通道尺度经共同投影后得到六个向量，在训练中最大化正则化 Gram 行列式。只借用行列式度量，无候选事后筛选，无增加槽。矩阵满秩也不保证 3D 唯一。

### I10　Gal 与 Ghahramani（2015）[Dropout as a Bayesian Approximation: Representing Model Uncertainty in Deep Learning](https://arxiv.org/pdf/1506.02142)
同一激活下计算六个偏置分支平均响应，使其接近停止梯度的无偏置表示。只在单层内计算平均，避免六次完整生成。该局部一致性为自拟约束，可能压制探索。

### I11　Huang 等（2016）[Densely Connected Convolutional Networks](https://arxiv.org/pdf/1608.06993)
第七层按候选索引从前六层中各接入一个指定来源，经共享瓶颈回写。与拼接所有深度不同，每路拥有唯一来源深度，仍执行所有块。

### I12　He 等（2016）[Identity Mappings in Deep Residual Networks](https://arxiv.org/pdf/1603.05027)
比较第一层和末段投影的激活插值与插值后激活，六条路径在不同内插点取差。借用残差捷径观点，曲率项为自拟。首尾通路差值为零，作为抑制过度修改的锚点。

### I13　Arevalo 等（2017）[Gated Multimodal Units for Information Fusion](https://arxiv.org/pdf/1702.01992)
第六层读取本塔或另一塔的第二层，前后三条分支拥有不同连接图。改变来源而非只改变系数，未读取另一候选的未来信息，只有两类连接布局。

### I14　Vaswani 等（2017）[Attention Is All You Need](https://arxiv.org/pdf/1706.03762)
第五个历史层之前的状态在低维投影后按六个固定深度频率读出。原文提供正弦基动机，未改词位置编码。第六频率与低频方向可能相关。

### I15　Kimi Team（2026）[Attention Residuals](https://arxiv.org/pdf/2603.15031)
以当前状态和前六层残差增量夹角生成权重，让部分通路关注相近增量、部分关注相反增量。比较增量方向而非原始状态打分，各通路采用同一集合上的不同方向投影。

### I16　Yu 等（2023）[MEGABYTE: Predicting Million-byte Sequences with Multiscale Transformers](https://arxiv.org/pdf/2305.07185)
每完成一条边推进一次状态机，每条通路有不同初始相位，使用共享状态表写入。参考分组时标，不训练新的局部模型，不进行未来边数分类。

### I17　Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)
按正负与三个方向统计历史平移，中心化后每路只读取其对应方向的偏离量。使用不同部分观测，不改动候选间的词权重，缺少端点信息。

### I18　van den Oord 等（2016）[WaveNet: A Generative Model for Raw Audio](https://arxiv.org/pdf/1609.03499)
六路分别读取不同时间间隔的历史值，用当前词角色逐通道调制该值。与固定一步移位和同时求和不同，长跨度起初无历史可用。

### I19　Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)
通过元素词表取出有序节点，六路按各自编号循环选定源原子，在深层读其浅层值。不改变声明次序，区别于按当前端点回读。节点少时部分候选共用锚点。

### I20　Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)
对平移向量作累积，每路使用一种轴置换并减去三轴均值，共用线性映射。只变换内部观测，不变换输入图或最终结构。高对称前缀可能没有差异。
