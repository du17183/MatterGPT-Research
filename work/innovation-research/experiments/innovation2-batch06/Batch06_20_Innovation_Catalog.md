# Batch06　20 个主干机制

两条 8 层条件塔共用原词表、输出投影和 C2 合法域。各方法使用独立小模块，512 维状态在原双塔最终拼接前改变。新增参数采用 192 个拟合组成和 64 个互斥验证组成，训练 24 步，使用首个端点后的词及 EOS 标签。没有在本批的 80 个组成上更新参数。仅验证论文中的子机制和本地迁移假设，不代表已证明原创性或复现整篇论文。

## Batch06-I01　深度注意力 Depth Attention

Kimi Team（2026）[Attention Residuals](https://arxiv.org/pdf/2603.15031)

第六层以分支专用向量对前五层归一化状态打分，按深度 softmax 读取原状态。借用深度检索，不累加注意力分数。浅层信号可能干扰深层。
首个实测变化在第 6 层。新增参数 1024，验证 NLL 0.423000。两套筛查带改变 13/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I01/algorithm.py) · [配置](I01/config.json) · [记录](I01/record.json)

## Batch06-I02　守恒双流传输 Conservative Two-Stream

Xie 等（2025）[mHC: Manifold-Constrained Hyper-Connections](https://arxiv.org/pdf/2512.24880)

第三至五层在主流和辅助流间按二阶双随机矩阵搬运状态差，另学残差写入。只保留双流闭式约束，未使用完整 mHC。与通道双随机注意力作用轴不同。
首个实测变化在第 4 层。新增参数 6，验证 NLL 0.422784。两套筛查带改变 7/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I02/algorithm.py) · [配置](I02/config.json) · [记录](I02/record.json)

## Batch06-I03　首层值残差 First-Value Skip

Zhou 等（2024）[Value Residual Learning](https://arxiv.org/pdf/2410.17897)

第 4、6 层逐通道插值本层和首层 V。改写值而非改输出词。早期位置信息可能过强。
首个实测变化在第 4 层。新增参数 1024，验证 NLL 0.422635。两套筛查带改变 9/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I03/algorithm.py) · [配置](I03/config.json) · [记录](I03/record.json)

## Batch06-I04　跨层键值重读 Shallow KV Retrieval

Brandon 等（2024）[Reducing Transformer Key-Value Cache Size with Cross-Layer Attention](https://arxiv.org/pdf/2405.12981)

第六层查询第三层缓存，用头级门融合两次注意力结果。保留原缓存与主通路，未主张压缩显存。多一次注意力。
首个实测变化在第 6 层。新增参数 16，验证 NLL 0.422758。两套筛查带改变 8/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I04/algorithm.py) · [配置](I04/config.json) · [记录](I04/record.json)

## Batch06-I05　条件分支交叉缝合 Cross-Stitch

Misra 等（2016）[Cross-stitch Networks for Multi-task Learning](https://arxiv.org/pdf/1604.03539)

第四层属性和晶系状态按每通道可学习 2×2 矩阵交叉混合，从单位矩阵起步。第 5 至 8 层共同处理交互结果。条件可能互相稀释。
首个实测变化在第 4 层。新增参数 2048，验证 NLL 0.422549。两套筛查带改变 6/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I05/algorithm.py) · [配置](I05/config.json) · [记录](I05/record.json)

## Batch06-I06　双向条件调制 Reciprocal FiLM

Perez 等（2017）[FiLM: Visual Reasoning with a General Conditioning Layer](https://arxiv.org/pdf/1709.07871)

第五层的另一分支产生本分支逐词缩放和偏移，双向同时更新。依赖输入内容的非线性仿射调制，弱条件可能导致偏置。
首个实测变化在第 5 层。新增参数 25616，验证 NLL 0.422691。两套筛查带改变 8/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I06/algorithm.py) · [配置](I06/config.json) · [记录](I06/record.json)

## Batch06-I07　查询键长度校正 QK-Norm Bridge

Henry 等（2020）[Query-Key Normalization for Transformers](https://arxiv.org/pdf/2010.04245)

第四层逐头混合原向量及学习尺度的单位查询和键。在点积前柔性校正长度，未屏蔽任何合法词。可能损失置信信息。
首个实测变化在第 4 层。新增参数 32，验证 NLL 0.422786。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I07/algorithm.py) · [配置](I07/config.json) · [记录](I07/record.json)

## Batch06-I08　并行虚拟前缀 Parallel Prefix Bank

Li 与 Liang（2021）[Prefix-Tuning: Optimizing Continuous Prompts for Generation](https://arxiv.org/pdf/2101.00190)

第四层查询额外 6 个连续记忆向量，与原注意力分开归一后相加。无文本词和新提议，不挤占词位。额外参数可能过拟合。
首个实测变化在第 4 层。新增参数 12288，验证 NLL 0.422752。两套筛查带改变 2/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I08/algorithm.py) · [配置](I08/config.json) · [记录](I08/record.json)

## Batch06-I09　内部激活重标定 IA3 Scaling

Liu 等（2022）[Few-Shot Parameter-Efficient Fine-Tuning is Better and Cheaper than In-Context Learning](https://arxiv.org/pdf/2205.05638)

第五层分别调节键、值及前馈扩张通道的幅值。同时进入 KV 和 MLP。通用高效适配对照。
首个实测变化在第 5 层。新增参数 6144，验证 NLL 0.422655。两套筛查带改变 2/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I09/algorithm.py) · [配置](I09/config.json) · [记录](I09/record.json)

## Batch06-I10　前馈组压缩激励 Grouped SE

Hu 等（2017）[Squeeze-and-Excitation Networks](https://arxiv.org/pdf/1709.01507)

第四层前馈激活按 32 组计算幅度均值，小网络根据当前输入重新激励各组。不用未来词。组均值可能抹去稀疏激活。
首个实测变化在第 4 层。新增参数 552，验证 NLL 0.422786。两套筛查带改变 3/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I10/algorithm.py) · [配置](I10/config.json) · [记录](I10/record.json)

## Batch06-I11　历史值时移 Temporal Shift

Peng 等（2023）[RWKV: Reinventing RNNs for the Transformer Era](https://arxiv.org/pdf/2305.13048)

第五层查询与上一时间步第四层值之间逐通道插值。借用时间混合，不替换整体注意力。跨层坐标系可能不对齐。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.422668。两套筛查带改变 8/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I11/algorithm.py) · [配置](I11/config.json) · [记录](I11/record.json)

## Batch06-I12　动态边窗卷积 Dynamic Edge Window

Wu 等（2019）[Pay Less Attention with Lightweight and Dynamic Convolutions](https://arxiv.org/pdf/1901.10430)

第四层按当前状态为每头预测 4 个非负权重，聚合最近四个值。因果核覆盖一个三元组及相邻词。短窗边界可能错位。
首个实测变化在第 4 层。新增参数 16416，验证 NLL 0.423027。两套筛查带改变 16/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I12/algorithm.py) · [配置](I12/config.json) · [记录](I12/record.json)

## Batch06-I13　正特征核路径 Positive-Kernel Path

Katharopoulos 等（2020）[Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention](https://arxiv.org/pdf/2006.16236)

第五层用 ELU+1 映射查询与键，归一化正特征点积后聚合历史值。显式计算因果矩阵以核对算法，不声称线性推理复杂度。
首个实测变化在第 5 层。新增参数 528，验证 NLL 0.422838。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I13/algorithm.py) · [配置](I13/config.json) · [记录](I13/record.json)

## Batch06-I14　多尺度指数记忆 Multi-Pole History

Ma 等（2022）[Mega: Moving Average Equipped Gated Attention](https://arxiv.org/pdf/2209.10655)

第五层按每头可学习衰减生成历史值的因果指数均值，当前查询控制读取强度。未替换缓存。对长程稀有事件可能过度遗忘。
首个实测变化在第 5 层。新增参数 4120，验证 NLL 0.423204。两套筛查带改变 16/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I14/algorithm.py) · [配置](I14/config.json) · [记录](I14/record.json)

## Batch06-I15　前驱寻址后继取值 Induction Retrieval

Olsson 等（2022）[In-context Learning and Induction Heads](https://transformer-circuits.pub/2022/in-context-learning-and-induction-heads/index.html)

第五层查询与第四层历史键比较，将检索权重右移一位读取后继值。按隐态相似寻找可用后继，不重排候选。可能强化重复。
首个实测变化在第 5 层。新增参数 16，验证 NLL 0.422832。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I15/algorithm.py) · [配置](I15/config.json) · [记录](I15/record.json)

## Batch06-I16　周期平移前缀矩 Translation Moments

Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)

第四层累积三轴净平移和绝对平移，以已完成边数的平方根归一并投影回残差。受集合聚合启发，自行定义有符号特征，受边定向影响。
首个实测变化在第 4 层。新增参数 17120，验证 NLL 0.422756。两套筛查带改变 7/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I16/algorithm.py) · [配置](I16/config.json) · [记录](I16/record.json)

## Batch06-I17　同端点重访间隔 Endpoint Return Time

Shaw 等（2018）[Self-Attention with Relative Position Representations](https://arxiv.org/pdf/1803.02155)

第四层只对已出现的同编号端点计算距上次出现的词步数，在 17 截断并嵌入。关系条件相对距离，不预测端点指针。未出现与极远共桶。
首个实测变化在第 4 层。新增参数 9216，验证 NLL 0.422812。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I17/algorithm.py) · [配置](I17/config.json) · [记录](I17/record.json)

## Batch06-I18　前缀关联计数分布 Incidence Profile

Ying 等（2021）[Do Transformers Really Perform Bad for Graph Representation?](https://arxiv.org/pdf/2106.05234)

第四层记录编号出现次数，聚合为已见、一次、两次、高次及最高频五维量，取 log1p 注入。只用已生成的编号，含未闭合的边，不用目标图。不同拓扑可有同分布。
首个实测变化在第 4 层。新增参数 17088，验证 NLL 0.422722。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I18/algorithm.py) · [配置](I18/config.json) · [记录](I18/record.json)

## Batch06-I19　闭边三元绑定 Edge Binding

Kim 等（2016）[Hadamard Product for Low-Rank Bilinear Pooling](https://arxiv.org/pdf/1610.04325)

第四层仅在读到平移词时将前两端点值和三轴平移投影后逐维相乘，写入注意力输出。绑定已完成边，不修改任何候选。低秩交互可能丢信息。
首个实测变化在第 4 层。新增参数 49344，验证 NLL 0.422793。两套筛查带改变 2/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I19/algorithm.py) · [配置](I19/config.json) · [记录](I19/record.json)

## Batch06-I20　端点定向消息 Incident Message Memory

Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)

第五层遇到端点时汇总此前已完成的入射边，以入出方向和差积累平移和计数，映射回隐藏状态。无需真实图或额外重构。按前缀聚合，非原论文的整图传播。
首个实测变化在第 5 层。新增参数 8848，验证 NLL 0.422659。两套筛查带改变 5/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I20/algorithm.py) · [配置](I20/config.json) · [记录](I20/record.json)

