# Batch07　20 个主干机制

两条 8 层条件塔共用原词表、输出投影和 C2 合法域。各方法使用独立小模块，512 维状态在原双塔最终拼接前改变。新增参数采用 192 个拟合组成和 64 个互斥验证组成，训练 24 步，使用首个端点后的词及 EOS 标签。没有在本批的 80 个组成上更新参数。仅验证论文中的子机制和本地迁移假设，不代表已证明原创性或复现整篇论文。

## Batch07-I01　主奇异子空间更新 Query PiSSA

Meng 等（2024）[PiSSA: Principal Singular Values and Singular Vectors Adaptation of Large Language Models](https://arxiv.org/pdf/2404.02948)

第四层双塔查询权重各取前 8 个奇异方向，学习其分解因子并减去初始矩阵，使原始残差冻结。改变内部查询的主奇异方向，区别于词表行搜索。小样本可能扭曲强方向。
首个实测变化在第 4 层。新增参数 16384，验证 NLL 0.421902。两套筛查带改变 14/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I01/algorithm.py) · [配置](I01/config.json) · [记录](I01/record.json)

## Batch07-I02　分块高秩共享更新 Block MoRA

Jiang 等（2024）[MoRA: High-Rank Updating for Parameter-Efficient Fine-Tuning](https://arxiv.org/pdf/2405.12130)

第五层将状态分成 16 个 32 维组，用一个共享方阵分别更新值通路，合成块对角映射。修改内部 V，有效秩不受单个方阵维数限制，块间共享可能过强。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.422454。两套筛查带改变 3/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I02/algorithm.py) · [配置](I02/config.json) · [记录](I02/record.json)

## Batch07-I03　共享随机基对角调节 VeRA

Kopiczko 等（2023）[VeRA: Vector-based Random Matrix Adaptation](https://arxiv.org/pdf/2310.11454)

三层值分支共享两个冻结随机投影，只学习层内瓶颈和输出对角尺度。不学习低秩矩阵本身。与直接激活重标定不同，要求固定随机基覆盖有效方向。
首个实测变化在第 3 层。新增参数 1608，验证 NLL 0.422758。两套筛查带改变 1/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I03/algorithm.py) · [配置](I03/config.json) · [记录](I03/record.json)

## Batch07-I04　多层偏置更新 BitFit

Ben-Zaken 等（2021）[BitFit: Simple Parameter-efficient Fine-tuning for Transformer-based Masked Language-models](https://arxiv.org/pdf/2106.10199)

第二至五层分别学习每塔的查询、值和前馈输出偏移，不改原矩阵。通用偏置微调对照，参数量少，无法单凭已有方法迁移认定原创。
首个实测变化在第 2 层。新增参数 12288，验证 NLL 0.420782。两套筛查带改变 21/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I04/algorithm.py) · [配置](I04/config.json) · [记录](I04/record.json)

## Batch07-I05　随机适配器重组 AdaMix

Wang 等（2022）[AdaMix: Mixture-of-Adaptations for Parameter-efficient Model Tuning](https://arxiv.org/pdf/2205.12410)

第四层训练期独立抽取下投影和上投影，推理分别均值合并。不在候选上搜索，单次前向一对矩阵。小样本使专家训练不足。
首个实测变化在第 4 层。新增参数 49152，验证 NLL 0.422767。两套筛查带改变 1/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I05/algorithm.py) · [配置](I05/config.json) · [记录](I05/record.json)

## Batch07-I06　阶梯旁路 Ladder Side Network

Sung 等（2022）[LST: Ladder Side-Tuning for Parameter and Memory Efficient Transfer Learning](https://arxiv.org/pdf/2206.06522)

第 2 至 5 层各取压缩状态，与窄旁路逐层插值，第五层注回主干。不是全模型替换。窄路径可能丢失早期精细信息。
首个实测变化在第 5 层。新增参数 62651，验证 NLL 0.422521。两套筛查带改变 6/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I06/algorithm.py) · [配置](I06/config.json) · [记录](I06/record.json)

## Batch07-I07　随机整块旁路 Stochastic Depth

Huang 等（2016）[Deep Networks with Stochastic Depth](https://arxiv.org/pdf/1603.09382)

拟合时随机跳过第三层的整块残差或按保留率缩放，更新下游适配器，部署恢复完整路径。跳过的是整层训练残差，未丢弃合法词。训练和部署存在分布差。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.422630。两套筛查带改变 3/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I07/algorithm.py) · [配置](I07/config.json) · [记录](I07/record.json)

## Batch07-I08　输入嵌入噪声 NEFTune

Jain 等（2023）[NEFTune: Noisy Embeddings Improve Instruction Finetuning](https://arxiv.org/pdf/2310.05914)

训练时对含条件位的两路输入嵌入加入长度归一的均匀独立噪声，梯度进入中间适配器。区别于输出态对抗梯度，不在生成时扰动 Token。弱属性可能被噪声淹没。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.422570。两套筛查带改变 3/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I08/algorithm.py) · [配置](I08/config.json) · [记录](I08/record.json)

## Batch07-I09　层间在线自蒸馏 Internal Distillation

Sanh 等（2019）[DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter](https://arxiv.org/pdf/1910.01108)

训练中用停止梯度的末层分布给第四层附加 KL，对两者使用原冻结头进行对齐。不另训学生网络、不复用 W42 编辑器。中层未必适配末层投影。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.422563。两套筛查带改变 3/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I09/algorithm.py) · [配置](I09/config.json) · [记录](I09/record.json)

## Batch07-I10　跨序列事件预测 Event CPC

van den Oord 等（2018）[Representation Learning with Contrastive Predictive Coding](https://arxiv.org/pdf/1807.03748)

用第四层状态区分三步之后同一序列和其他序列的第七层状态，构造时间对比损失。跨样本事件归属判别，区别于未来隐态回归或同相位词对比，推理不用未来状态。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.422567。两套筛查带改变 3/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I10/algorithm.py) · [配置](I10/config.json) · [记录](I10/record.json)

## Batch07-I11　条件塔交叉寻址 Reciprocal Cross-Attention

Vaswani 等（2017）[Attention Is All You Need](https://arxiv.org/pdf/1706.03762)

第五层每个塔用本塔查询读另一塔的因果键值并学习通道混合。寻址整个可见历史，区别于逐位置交叉缝合。可能稀释自注意力。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.422599。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I11/algorithm.py) · [配置](I11/config.json) · [记录](I11/record.json)

## Batch07-I12　增广张量融合 Augmented Tensor Fusion

Zadeh 等（2017）[Tensor Fusion Network for Multimodal Sentiment Analysis](https://arxiv.org/pdf/1707.07250)

第五层两塔分别压缩到八维，加常数 1 后外积，包含单分支项和交互项再分写两塔。未复用词表双线性读出。外积可能放大条件偏差。
首个实测变化在第 5 层。新增参数 92176，验证 NLL 0.422379。两套筛查带改变 10/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I12/algorithm.py) · [配置](I12/config.json) · [记录](I12/record.json)

## Batch07-I13　跨深度头协方差 Depth Head Correlation

El-Nouby 等（2021）[XCiT: Cross-Covariance Image Transformers](https://arxiv.org/pdf/2106.09681)

第六层查询头和第三层输出头计算归一化相关矩阵，回读第二层头响应。受跨维注意力启发，只在同一时刻跨层对齐，不用未来信息。头语义可能没有对应关系。
首个实测变化在第 6 层。新增参数 16，验证 NLL 0.422787。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I13/algorithm.py) · [配置](I13/config.json) · [记录](I13/record.json)

## Batch07-I14　正交增量融合 Orthogonal Innovation

He 等（2021）[Towards a Unified View of Parameter-Efficient Transfer Learning](https://arxiv.org/pdf/2110.04366)

第五层和第二层共享投影，从当前状态中减去沿浅层方向的投影，只注入正交余量。论文提供适配框架，本地自拟去投影规则。可能删掉需要保留的语义。
首个实测变化在第 5 层。新增参数 33376，验证 NLL 0.422506。两套筛查带改变 9/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I14/algorithm.py) · [配置](I14/config.json) · [记录](I14/record.json)

## Batch07-I15　沿深度循环融合 Depth GRU

Cho 等（2014）[Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation](https://arxiv.org/pdf/1406.1078)

第 2 至 6 层依深度更新同一 GRU，以 32 维门控记忆注回第六层。不是时间轴前缀分类。深度次序依赖可能引入迟滞。
首个实测变化在第 6 层。新增参数 39648，验证 NLL 0.422485。两套筛查带改变 6/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I15/algorithm.py) · [配置](I15/config.json) · [记录](I15/record.json)

## Batch07-I16　相邻位移转角 Adjacent Translation Turns

Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)

相邻两条已完成边的平移向量取叉积、点积和模长平方，在第二个平移词后注回。本地自拟关系特征，序列相邻不保证空间相邻，非三维实际键角。
首个实测变化在第 5 层。新增参数 12968，验证 NLL 0.422744。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I16/algorithm.py) · [配置](I16/config.json) · [记录](I16/record.json)

## Batch07-I17　平移二阶谱矩 Translation Scatter Invariants

Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)

对历史平移累积三阶方阵，编码迹、二阶主子式和及行列式。二阶方向共现与上批净平移不同。不是严格周期秩，更不能证明三维有效性。
首个实测变化在第 4 层。新增参数 8768，验证 NLL 0.422996。两套筛查带改变 11/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I17/algorithm.py) · [配置](I17/config.json) · [记录](I17/record.json)

## Batch07-I18　无向端点对重数 Pair Multiplicity

Ying 等（2021）[Do Transformers Really Perform Bad for Graph Representation?](https://arxiv.org/pdf/2106.05234)

在已看到第二端点时，以无向对编号计算此前及当前出现次数并查表注入。显式处理多重边，未修改合法集。相同端点可有不同合法平移。
首个实测变化在第 5 层。新增参数 5120，验证 NLL 0.422685。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I18/algorithm.py) · [配置](I18/config.json) · [记录](I18/record.json)

## Batch07-I19　按编号回读元素 Declaration Binding

Vinyals 等（2015）[Pointer Networks](https://arxiv.org/pdf/1506.03134)

在可见声明中按原子编号找元素位置，读取学习的元素表示进入第四层。固定引用已生成端点，不预测指针或重新排列声明。依赖正确的词表角色。
首个实测变化在第 4 层。新增参数 22272，验证 NLL 0.422676。两套筛查带改变 14/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I19/algorithm.py) · [配置](I19/config.json) · [记录](I19/record.json)

## Batch07-I20　前缀短程游走 Local Walk Features

Kipf 与 Welling（2016）[Semi-Supervised Classification with Graph Convolutional Networks](https://arxiv.org/pdf/1609.02907)

仅用读到的成对编号累积对称邻接阵，取端点的一阶重数、二跳覆盖及闭合游走数。自行实现因果游走特征，未运行整图 GCN。忽略平移，未闭合的端点对也可参与。
首个实测变化在第 5 层。新增参数 12920，验证 NLL 0.422794。两套筛查带改变 5/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I20/algorithm.py) · [配置](I20/config.json) · [记录](I20/record.json)

