# Batch08　20 个主干机制

两条 8 层条件塔共用原词表、输出投影和 C2 合法域。各方法使用独立小模块，512 维状态在原双塔最终拼接前改变。新增参数采用 192 个拟合组成和 64 个互斥验证组成，训练 24 步，使用首个端点后的词及 EOS 标签。没有在本批的 80 个组成上更新参数。仅验证论文中的子机制和本地迁移假设，不代表已证明原创性或复现整篇论文。

## Batch08-I01　RMS 与中心化通路差分

Zhang 与 Sennrich（2019）[Root Mean Square Layer Normalization](https://arxiv.org/pdf/1910.07467)

在第四层以按通道学习的 RMS 与 LayerNorm 差值，经冻结 QKV 矩阵同时修正三支。检验是否要保留被中心化丢掉的均值，不是全面替换归一化。
首个实测变化在第 4 层。新增参数 1024，验证 NLL 0.422781。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I01/algorithm.py) · [配置](I01/config.json) · [记录](I01/record.json)

## Batch08-I02　前馈乘法门

Shazeer（2020）[GLU Variants Improve Transformer](https://arxiv.org/pdf/2002.05202)

第五层 12 维瓶颈投影形成输入相关的 SiLU 门，乘入 2048 维原 GELU 激活。检验中间特征的竞争，保留原 FFN，不能声称复现整套 SwiGLU。
首个实测变化在第 5 层。新增参数 30732，验证 NLL 0.422766。两套筛查带改变 3/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I02/algorithm.py) · [配置](I02/config.json) · [记录](I02/record.json)

## Batch08-I03　分组 K/V 汇聚

Ainslie 等（2023）[GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints](https://arxiv.org/pdf/2305.13245)

第六层每两个头共享 K 和 V 均值，学习原头与组中心的插值。测试共享偏置，缓存仍为八头，不主张节省显存。
首个实测变化在第 6 层。新增参数 16，验证 NLL 0.422766。两套筛查带改变 20/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I03/algorithm.py) · [配置](I03/config.json) · [记录](I03/record.json)

## Batch08-I04　并联 FFN 旁支

Chowdhery 等（2022）[PaLM: Scaling Language Modeling with Pathways](https://arxiv.org/pdf/2204.02311)

第四层用注意力之前的输入再算并行 FFN，并学习替代原串联增量的比例。改变计算图的依赖关系，原型保留两次 FFN 计算。
首个实测变化在第 4 层。新增参数 1024，验证 NLL 0.422734。两套筛查带改变 5/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I04/algorithm.py) · [配置](I04/config.json) · [记录](I04/record.json)

## Batch08-I05　局部旋转位置路径

Su 等（2021）[RoFormer: Enhanced Transformer with Rotary Position Embedding](https://arxiv.org/pdf/2104.09864)

第五层 Q 与 K 两两旋转，按头学习旋转增量，增量解码读取实际步号。W38 讨论过位置编码，本次验证在保留绝对位置的条件下小范围移植，不能归为新发明。
首个实测变化在第 5 层。新增参数 16，验证 NLL 0.422655。两套筛查带改变 16/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I05/algorithm.py) · [配置](I05/config.json) · [记录](I05/record.json)

## Batch08-I06　可拒收的注意力消息

Vaswani 等（2017）[Attention Is All You Need](https://arxiv.org/pdf/1706.03762)

在第六层注意力写回前按归一化输入与可学习键的内积决定是否接收一个共享空消息。在注意力路径后增设拒收通路，不删除历史键，不改变硬掩码。公共向量可能吞掉有用信息。
首个实测变化在第 6 层。新增参数 2048，验证 NLL 0.422588。两套筛查带改变 20/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I06/algorithm.py) · [配置](I06/config.json) · [记录](I06/record.json)

## Batch08-I07　双塔跨相关去冗余

Zbontar 等（2021）[Barlow Twins: Self-Supervised Learning via Redundancy Reduction](https://arxiv.org/pdf/2103.03230)

训练时将第四层双塔投影到 24 维，在有效位置上使跨相关矩阵接近单位阵。把两种条件表示看作两视图，风险是过分抹掉条件差别。
首个实测变化在第 4 层。新增参数 36912，验证 NLL 0.422576。两套筛查带改变 9/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I07/algorithm.py) · [配置](I07/config.json) · [记录](I07/record.json)

## Batch08-I08　中层预测末端损失

Yoo 与 Kweon（2019）[Learning Loss for Active Learning](https://arxiv.org/pdf/1905.03677)

用第四层表示回归逐词停止梯度的 log(1+交叉熵)，用 Huber 型误差训练。只使用损失预测思路，不进行主动选样，推理时移除辅助头。
首个实测变化在第 4 层。新增参数 25113，验证 NLL 0.422580。两套筛查带改变 8/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I08/algorithm.py) · [配置](I08/config.json) · [记录](I08/record.json)

## Batch08-I09　双塔配对辨识

Devlin 等（2018）[BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://arxiv.org/pdf/1810.04805)

训练时池化第四层有效状态，区分同一样本的条件塔与批内错位的塔。借用成对一致性目标，不传入未来状态，异组成负对未必能排除捷径。
首个实测变化在第 4 层。新增参数 25625，验证 NLL 0.422573。两套筛查带改变 9/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I09/algorithm.py) · [配置](I09/config.json) · [记录](I09/record.json)

## Batch08-I10　剩余边数的算术监督

Houlsby 等（2019）[Parameter-Efficient Transfer Learning for NLP](https://arxiv.org/pdf/1902.00751)

在中层 Adapter 上预测剩余平移标记数的奇偶、被三整除和被五整除的标签，只有训练使用后缀。论文提供适配器接口，算术目标为本地假设，可能仅记住长度。
首个实测变化在第 4 层。新增参数 26139，验证 NLL 0.422574。两套筛查带改变 10/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I10/algorithm.py) · [配置](I10/config.json) · [记录](I10/record.json)

## Batch08-I11　双条件共享潜变量

Arevalo 等（2017）[Gated Multimodal Units for Information Fusion](https://arxiv.org/pdf/1702.01992)

第四层以双塔联合状态生成逐通道门，在 32 维空间合并两支非线性映射，共同写回双塔。与线性跨塔混合及乘积特征不同。共同写回可能损失属性分工，与 Batch04 的 I11 无关。
首个实测变化在第 4 层。新增参数 82528，验证 NLL 0.422194。两套筛查带改变 15/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I11/algorithm.py) · [配置](I11/config.json) · [记录](I11/record.json)

## Batch08-I12　浅层选择深层专家

Shazeer 等（2017）[Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer](https://arxiv.org/pdf/1701.06538)

第二层产生四选二路由权重，控制第六层特征经过哪些专家回写。路由器与专家跨深度，原型用稠密张量执行，不声称加速。
首个实测变化在第 6 层。新增参数 124980，验证 NLL 0.422657。两套筛查带改变 8/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I12/algorithm.py) · [配置](I12/config.json) · [记录](I12/record.json)

## Batch08-I13　深度三阶差分反馈

Chen 等（2018）[Neural Ordinary Differential Equations](https://arxiv.org/pdf/1806.07366)

把残差层看作离散轨迹，在第五层反馈过去四个深度的三阶差分。仅借用深度动力系统观点，未求解连续方程。差分可能放大噪声。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.422969。两套筛查带改变 24/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I13/algorithm.py) · [配置](I13/config.json) · [记录](I13/record.json)

## Batch08-I14　跨塔特征离散度交换

Huang 与 Belongie（2017）[Arbitrary Style Transfer in Real-time with Adaptive Instance Normalization](https://arxiv.org/pdf/1703.06868)

第五层按八组通道将一塔状态的标准差向另一塔迁移并保留本塔均值。只跨塔传递二阶尺度，无均值替换，可能混淆属性量纲。
首个实测变化在第 5 层。新增参数 16，验证 NLL 0.422874。两套筛查带改变 14/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I14/algorithm.py) · [配置](I14/config.json) · [记录](I14/record.json)

## Batch08-I15　多层稳健中位数

Kimi Team（2026）[Attention Residuals](https://arxiv.org/pdf/2603.15031)

第六层从前五层归一化表示按坐标取中位数，按通道写回稳健偏差。沿用跨深度访问，以非线性次序统计量取代加权注意力，可能压低关键少数通道。
首个实测变化在第 6 层。新增参数 1024，验证 NLL 0.422979。两套筛查带改变 29/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I15/algorithm.py) · [配置](I15/config.json) · [记录](I15/record.json)

## Batch08-I16　平移符号在线重现记忆

Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)

第四层仅在平移位置取当前符号在此前含本步的对数频数，通过线性映射回写。借鉴可加聚合，不在池间调权，缺少端点语义。
首个实测变化在第 4 层。新增参数 13824，验证 NLL 0.422756。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I16/algorithm.py) · [配置](I16/config.json) · [记录](I16/record.json)

## Batch08-I17　周期自环事件累积

Ying 等（2021）[Do Transformers Really Perform Bad for Graph Representation?](https://arxiv.org/pdf/2106.05234)

检测已闭合边两端编号相等的事件，在平移时刻用累计自环数调节主干。局部前缀图结构编码，不使用完整目标图，自环少时信号弱。
首个实测变化在第 6 层。新增参数 4608，验证 NLL 0.422789。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I17/algorithm.py) · [配置](I17/config.json) · [记录](I17/record.json)

## Batch08-I18　边内端点编号相对距离

Shaw 等（2018）[Self-Attention with Relative Position Representations](https://arxiv.org/pdf/1803.02155)

第四层在连续数字端点处嵌入有向编号差，范围截断至正负七。把相对关系从词位置迁移至图编号，原子序号更换可能破坏表达。
首个实测变化在第 4 层。新增参数 8192，验证 NLL 0.422863。两套筛查带改变 19/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I18/algorithm.py) · [配置](I18/config.json) · [记录](I18/record.json)

## Batch08-I19　端点平移轴覆盖状态

Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)

第六层从已闭合边聚合每个端点被非零平移触及的轴，再向当前端点写回覆盖数。取邻接消息聚合思路，轴覆盖并非真实周期秩。
首个实测变化在第 6 层。新增参数 2048，验证 NLL 0.422685。两套筛查带改变 12/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I19/algorithm.py) · [配置](I19/config.json) · [记录](I19/record.json)

## Batch08-I20　平移奇偶支撑谱

Zaheer 等（2017）[Deep Sets](https://arxiv.org/pdf/1703.06114)

第五层按绝对平移的三位掩码查 Walsh 特征，因果累积后检测各奇偶投影是否均已出现两种符号。论文仅提供集合聚合思路。此处使用有限群奇偶特征，区别于二阶矩和单个符号计数，忽略方向与端点。
首个实测变化在第 5 层。新增参数 4096，验证 NLL 0.422459。两套筛查带改变 26/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。
[算法](I20/algorithm.py) · [配置](I20/config.json) · [记录](I20/record.json)

