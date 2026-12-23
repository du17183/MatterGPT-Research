# Batch05　20 个独立算法原型

所有实验方法固定六条提议、三个计费槽。以冻结 C2 检查每一步，未改原始主干、B3、E3、D4。候选编号仅代表研究假设，能否构成原创贡献须看独立验证。成本见[实测表](Batch05_Experiment_Results.csv)。

## Batch05-I01　跨头双投影 Talking-Heads Readout
领域为注意力。Shazeer 等（2020）[Talking-Heads Attention](https://arxiv.org/pdf/2003.02436)
假设　不同头的亲和关系难以交流。
实现　将单步状态分为 8 个 64 维切片，在 4 个头的 softmax 前后混合。
计算　A=softmax((QKᵀ/√12)P)R。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　区别于 B04 差分头，学习两个跨头投影，沿切片而非时间计算。
风险　切片不对应真实原子，未必可迁移。
实测　生成初筛 STOP。验证 NLL 0.42673 高于冻结 0.42278，未测 B3 产出。 [源码](I01/algorithm.py) · [记录](I01/record.json)

## Batch05-I02　双轴读出 Axial Readout
领域为注意力。Ho 等（2019）[Axial Attention in Multidimensional Transformers](https://arxiv.org/pdf/1912.12180)
假设　一次全连接混合没有显式分区传播。
实现　将状态排为 4×4×32，沿两轴依次注意力并做残差。
计算　H₂=ColAttn(RowAttn(H))。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B02 Sinkhorn 使用双随机归一化，这里串联两次轴向通信。
风险　人为网格可能无物理意义。
实测　生成初筛 STOP。验证 NLL 0.42667 高于冻结 0.42278，未测 B3 产出。 [源码](I02/algorithm.py) · [记录](I02/record.json)

## Batch05-I03　加乘门控 Arithmetic Readout
领域为混合模块。Trask 等（2018）[Neural Arithmetic Logic Units](https://arxiv.org/pdf/1808.00508)
假设　计数和比例可能需要不同运算。
实现　对 32 维投影并置加法与对数乘法，门控后送回状态。
计算　g·hW+(1−g)·exp(log(abs(h)+ε)W)。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B01 双线性没有对数域运算，现用截断的连续加乘门。
风险　数值截断抹平罕见状态。
实测　生成初筛 STOP。验证 NLL 0.42675 高于冻结 0.42278，未测 B3 产出。 [源码](I03/algorithm.py) · [记录](I03/record.json)

## Batch05-I04　收缩平衡层 Contractive Refinement
领域为混合模块。Bai 等（2019）[Deep Equilibrium Models](https://arxiv.org/pdf/1909.01377)
假设　能否反复修正读出而限制放大。
实现　对列绝对和做上界约束，共享参数展开十次。
计算　hᵢ₊₁=tanh(b+hᵢA)，∥A∥₁≤0.65。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　不同于 B03 联想寻址。借用固定点思想，显式反传，无隐式求根。
风险　多重小算子增加时延。
实测　生成初筛 STOP。验证 NLL 0.42710 高于冻结 0.42278，未测 B3 产出。 [源码](I04/algorithm.py) · [记录](I04/record.json)

## Batch05-I05　置换块矩阵 Monarch Channel Mixer
领域为混合模块。Fu 等（2023）[Monarch Mixer: A Simple Sub-Quadratic GEMM-Based Architecture](https://arxiv.org/pdf/2310.12109)
假设　低成本连接远隔通道。
实现　16 个 32 维块后对每一列使用不同的 16 维混合。
计算　H′[d,j]=Σc,i H[c,i]A[c,i,j]B[j,c,d]。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B03 Kronecker 在组间共享因子，此处随组及列改变，仅迁移通道因子。
风险　小矩阵访存开销可抵消节省。
实测　生成初筛 STOP。验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。 [源码](I05/algorithm.py) · [记录](I05/record.json)

## Batch05-I06　语法角色梯度投影 Role PCGrad
领域为优化。Yu 等（2020）[Gradient Surgery for Multi-Task Learning](https://arxiv.org/pdf/2001.06782)
假设　边起点、终点、平移的更新可能抵消。
实现　在共享读出参数空间计算三类梯度，按固定环序去除负投影。
计算　gᵢ←gᵢ−min(gᵢ·gⱼ,0)gⱼ/∥gⱼ∥²。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B04 是词类概率矩，这里直接改变反传方向，含终止位所属相位。
风险　冲突可能本来就有用。
实测　生成初筛 STOP。验证 NLL 0.42656 高于冻结 0.42278，未测 B3 产出。 [源码](I06/algorithm.py) · [记录](I06/record.json)

## Batch05-I07　双扰动一致性 Dual-Pass R-Drop
领域为优化。Liang 等（2021）[R-Drop: Regularized Dropout for Neural Networks](https://arxiv.org/pdf/2106.14448)
假设　微调读出对状态缺失不稳。
实现　对同一状态独立丢弃两次，最小化对称 KL 和平均交叉熵。
计算　L=mean(CE)+0.1·symKL。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B01 恢复隐态，本项约束输出分布；仅训练读出。
风险　增加训练成本，分布偏平。
实测　生成初筛 STOP。验证 NLL 0.42646 高于冻结 0.42278，未测 B3 产出。 [源码](I07/algorithm.py) · [记录](I07/record.json)

## Batch05-I08　符号动量更新 Sign Momentum
领域为优化。Chen 等（2023）[Symbolic Discovery of Optimization Algorithms](https://arxiv.org/pdf/2302.06675)
假设　短程更新是否被梯度幅值支配。
实现　用独立快慢动量权重计算参数步长符号并衰减参数。
计算　Δw∝−sign(0.9m+0.1g)，m←0.99m+0.01g。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　替代自适应二阶更新，属于优化器迁移对照，无新网络。
风险　同一学习率可能不适合符号步长。
实测　生成初筛 STOP。验证 NLL 0.43425 高于冻结 0.42278，未测 B3 产出。 [源码](I08/algorithm.py) · [记录](I08/record.json)

## Batch05-I09　停止梯度双视图 Stop-Gradient Siamese Head
领域为自监督。Chen 与 He（2020）[Exploring Simple Siamese Representation Learning](https://arxiv.org/pdf/2011.10566)
假设　同一结构状态受通道扰动。
实现　两个遮蔽视图经共享投影和单侧预测对齐。
计算　L=CE+0.025Σ(1−cos(p₁,sg(z₂)))。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B01 同角色对比包含负例，本项无负例且使用停止梯度，部署移除预测器。
风险　视图过于相似，可能忽略真实结构。
实测　生成初筛 STOP。验证 NLL 0.42682 高于冻结 0.42278，未测 B3 产出。 [源码](I09/algorithm.py) · [记录](I09/record.json)

## Batch05-I10　替换词鉴别 Replaced-Token Auxiliary
领域为自监督。Clark 等（2020）[ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators](https://arxiv.org/pdf/2003.10555)
假设　强似然的错误词难识别。
实现　训练时用当前分布替换教师目标，检测替换结果是否真实改变。
计算　L=CE+0.1·BCE(判别分数,词有变化)。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　不用编辑已生成候选，不送入未来 Token，不加第二个在线模型。
风险　辅助任务可能学习频率偏差。
实测　生成初筛 STOP。验证 NLL 0.42676 高于冻结 0.42278，未测 B3 产出。 [源码](I10/algorithm.py) · [记录](I10/record.json)

## Batch05-I11　按需捕获与状态恢复 Transactional Bucket Capture
领域为推理。Liu 等（2026）[Foundry: Template-Based CUDA Graph Context Materialization for Fast LLM Serving Cold Start](https://arxiv.org/pdf/2604.06664)
假设　预捕获冷启动可能浪费未用长桶。
实现　首桶预捕获，首次跨桶保存设备状态及预热会触及的 KV 行，捕获后原址恢复。
计算　成本=首桶+Σ命中长桶(保存+捕获+恢复)。
无训练参数。直接安装到 DeviceLoop，在合法掩码和采样口径不变下复现原序列。
两带 Token 及全层有效 KV 一致，再以同输出完整吞吐超过开发三对照至少 5% 为目标。
与已有方案的差别　参考论文持久化模板；本地为按需捕获。与 B04-I11 进程依赖裁剪、B04-I12 掩码表无关。
风险　长尾序列会触发所有桶。
实测　开发 STOP。完整吞吐相对同底座 -0.61%，低于 5%。 [源码](I11/algorithm.py) · [记录](I11/record.json)

## Batch05-I12　跨层缓存地址公共式提升 Cross-Layer KV Address Hoist
领域为推理。Yang 等（2021）[Equality Saturation for Tensor Graph Superoptimization](https://arxiv.org/pdf/2101.01332)
假设　每层重复计算读写位置。
实现　在不可变索引作用域内提取公共整数表达式，使掩码与所有层读写共享。
计算　2L+1 次 index+1 变成 1 次。
无训练参数。直接安装到 DeviceLoop，在合法掩码和采样口径不变下复现原序列。
两带 Token 及全层有效 KV 一致，再以同输出完整吞吐超过开发三对照至少 5% 为目标。
与已有方案的差别　参考等价重写思想，不构造等价图，与 B01 联合散写不同，K/V 写操作保留。
风险　小整数核可能被其他阶段掩盖。
实测　开发 STOP。完整吞吐相对同底座 +0.38%，低于 5%。 [源码](I12/algorithm.py) · [记录](I12/record.json)

## Batch05-I13　潜分支最大后验分配 Latent Expert Decoder
领域为搜索解码。Yang 等（2017）[Breaking the Softmax Bottleneck: A High-Rank RNN Language Model](https://arxiv.org/pdf/1711.03953)
假设　单个输出分布难以表达竞争词。
实现　三个专家共享底座，训练内搜索目标词最优专家并加边际损失，在线精确边际化。
计算　p(t)=Σπⱼpⱼ(t)，训练用 0.8 边际与 0.2 最优联合负对数。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　有别于手工改采样权重，无额外生成分支，加入硬分配辅助项。
风险　专家可能坍缩。
实测　生成初筛 STOP。验证 NLL 0.42749 高于冻结 0.42278，未测 B3 产出。 [源码](I13/algorithm.py) · [记录](I13/record.json)

## Batch05-I14　最短加权码树解码 Huffman Mass Decoder
领域为搜索解码。Mikolov 等（2013）[Distributed Representations of Words and Phrases and their Compositionality](https://arxiv.org/pdf/1310.4546)
假设　稀有词缺少共享决策。
实现　仅用拟合集频率贪心合并最小两节点；修正子树概率比并沿路径还原全词表。
计算　Δz=Σ路径 log(p′分支/p分支)。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B02 词表树仅剪更新，本项改变分支概率并解码所有叶，仍执行原 C2 掩码。
风险　频率相近不代表结构相近。
实测　生成初筛 STOP。验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。 [源码](I14/algorithm.py) · [记录](I14/record.json)

## Batch05-I15　多实例前缀危险率 Noisy-OR Prefix Risk
领域为风险。Wang 等（2018）[Comparing the Max and Noisy-Or Pooling Functions in Multiple Instance Learning for Weakly Supervised Sequence Learning Tasks](https://arxiv.org/pdf/1804.01146)
假设　能否聚合罕见失效迹象。
实现　将出现词视为危险事件，学习并联失败概率。
计算　P=1−exp(−Σsoftplus(hᵢ))。
W40–42 开发原六候选，使用声明和前两边词频，预测最终原生或拓扑未过。按组成拆分，只在拟合集更新，不改变路由。
校准集平衡准确率 >60%、失败召回 ≥70%、Brier 小于拟合阳性率常数，三项缺一不干预。
与已有方案的差别　无需后缀，与 B02 证据头不同，直接组合生存概率。
风险　词相关会重复计数。
实测　预测初筛 STOP。校准 Brier 高于常数。盲集结果仅展示。 [源码](I15/algorithm.py) · [记录](I15/record.json)

## Batch05-I16　逐词形状函数 Neural Additive Risk
领域为风险。Agarwal 等（2020）[Neural Additive Models: Interpretable Machine Learning with Neural Nets](https://arxiv.org/pdf/2004.13912)
假设　不同词频影响曲线可能非线性。
实现　逐特征用独立 6 通道非线性后减去零点，汇总为风险。
计算　logit=b+Σ(fᵢ(xᵢ)−fᵢ(0))。
W40–42 开发原六候选，使用声明和前两边词频，预测最终原生或拓扑未过。按组成拆分，只在拟合集更新，不改变路由。
校准集平衡准确率 >60%、失败召回 ≥70%、Brier 小于拟合阳性率常数，三项缺一不干预。
与已有方案的差别　B03 卷积共享权重学习邻域，本项独立单变量函数。
风险　不能表示联合结构。
实测　预测初筛 STOP。校准 Brier 高于常数。盲集结果仅展示。 [源码](I16/algorithm.py) · [记录](I16/record.json)

## Batch05-I17　缺席词证据 Bernoulli Absence Critic
领域为风险。McCallum 与 Nigam（1998）[A Comparison of Event Models for Naive Bayes Text Classification](https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf)
假设　缺席事件可能提供信息。
实现　按训练类别估计平滑的出现和缺席概率，学习似然比温度与偏置。
计算　logit=log先验比+τΣlog似然比+b。
W40–42 开发原六候选，使用声明和前两边词频，预测最终原生或拓扑未过。按组成拆分，只在拟合集更新，不改变路由。
校准集平衡准确率 >60%、失败召回 ≥70%、Brier 小于拟合阳性率常数，三项缺一不干预。
与已有方案的差别　B04 收缩密度基于连续二阶统计，本项二元生成模型显式处理缺席。
风险　独立性不成立时失准。
实测　预测初筛 STOP。校准 Brier 高于常数。盲集结果仅展示。 [源码](I17/algorithm.py) · [记录](I17/record.json)

## Batch05-I18　乘积键专家检索 Product-Key Experts
领域为检索表示。He（2024）[Mixture of A Million Experts](https://arxiv.org/pdf/2407.04153)
假设　单一记忆查询容量有限。
实现　两个 12 键表联合索引 144 个单神经元专家，保留 8 个响应。
计算　sᵢⱼ=q₁kᵢ+q₂kⱼ。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B04 近邻读训练样本，此处学习组合键和值。小规模稠密算后门控。
风险　不能推断大规模稀疏加速。
实测　生成初筛 STOP。验证 NLL 0.42670 高于冻结 0.42278，未测 B3 产出。 [源码](I18/algorithm.py) · [记录](I18/record.json)

## Batch05-I19　三值残差编码 Ternary Residual
领域为检索表示。Ma 等（2024）[The Era of 1-bit LLMs: All Large Language Models are in 1.58 Bits](https://arxiv.org/pdf/2402.17764)
假设　小样本读出是否需要连续权重。
实现　两个投影按均值绝对值做三值投影，以直通梯度训练。
计算　Q(W)=s·clip(round(W/s),−1,1)。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B03 搜索量化码本，此处在训练中量化新增投影，无专用整型核。
风险　FP32 模拟不意味着加速。
实测　生成初筛 STOP。验证 NLL 0.42681 高于冻结 0.42278，未测 B3 产出。 [源码](I19/algorithm.py) · [记录](I19/record.json)

## Batch05-I20　词面子串共享 Subword Logit Tying
领域为检索表示。Bojanowski 等（2016）[Enriching Word Vectors with Subword Information](https://arxiv.org/pdf/1607.04606)
假设　相似端点编号与图符号能否共享数据。
实现　带边界二三元组词典，归一计数矩阵映射词表残差。
计算　z=Wh+0.04·A·Uh。
W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。
验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。
与已有方案的差别　B04 轴对只处理平移词，本项按词面共享所有输出词，不改分词。
风险　相同字符并不保证相同语义。
实测　生成初筛 STOP。验证 NLL 0.42701 高于冻结 0.42278，未测 B3 产出。 [源码](I20/algorithm.py) · [记录](I20/record.json)
