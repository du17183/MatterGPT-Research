# 停止记录

|编号|机制|停止原因|
|---|---|---|
|Batch01-I01|子空间门控注意力 Gated Subspace Attention|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I02|词类平衡原型注意力 Typed Prototype Cross-Attention|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I03|双线性读出 Bilinear Interaction Head|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I04|一致性投票胶囊 Agreement Capsules|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I05|词类共享尺度的方向适配 Type-Tied Directional Readout|quantity、quality 未通过|
|Batch01-I06|边内困难度损失 Edge Block Risk|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I07|尾部组成风险 Tail Composition Risk|dev-b seed[0] 18 < 21 (paired no-decline)|
|Batch01-I08|三轴边际似然 Axis Marginal Likelihood|dev-b seed[0] 18 < 21 (paired no-decline)|
|Batch01-I09|读出缺失通道去噪 Interleaved Latent Inpainting|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I10|同语法位置对比 Role-Matched Contrast|dev-b seed[0] 18 < 21 (paired no-decline)|
|Batch01-I11|提示末层依赖裁剪 Last-Block Prompt Liveness|rate 未通过|
|Batch01-I12|联合缓存写入 Joint KV Scatter|rate 未通过|
|Batch01-I13|读出子网分布搜索 Cross-Entropy Subnetwork Search|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I14|奇异方向贪心追踪 Singular Residual Pursuit|dev-b seed[0] 20 < 21 (paired no-decline)|
|Batch01-I15|声明径向风险核 Prompt RBF Critic|校准门未过|
|Batch01-I16|声明共享权重集成 Prompt Shared Ensemble|校准门未过|
|Batch01-I17|声明二阶风险分解 Prompt Factorized Interactions|校准门未过|
|Batch01-I18|残差原型记忆 Residual Prototype Memory|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I19|多尺度差分幅度 Haar Detail Readout|dev-b seed[0] 19 < 21 (paired no-decline)|
|Batch01-I20|冗余奇偶码词典 Parity-Coded Vocabulary|dev-a seed[0] 18 < 19 (paired no-decline)|
|Batch02-I01|双随机通道输运 Sinkhorn Channel Transport|生成筛查未过，见筛查原始分项|
|Batch02-I02|反对称关系注意力 Exterior Relation Attention|生成筛查未过，见筛查原始分项|
|Batch02-I03|保内积读出旋转 Isometric Paired Readout|quantity、quality 未通过|
|Batch02-I04|三元平移词图网络 Voltage-Lexicon GNN|生成筛查未过，见筛查原始分项|
|Batch02-I05|线性样条读出 Hinge Spline Readout|生成筛查未过，见筛查原始分项|
|Batch02-I06|词概率二次评分 Quadratic Proper Score|生成筛查未过，见筛查原始分项|
|Batch02-I07|困难竞争词间隔 Rival Margin Loss|生成筛查未过，见筛查原始分项|
|Batch02-I08|终止生存积分 Integrated Survival Risk|生成筛查未过，见筛查原始分项|
|Batch02-I09|受保护相位恢复 Protected Phase Recovery|生成筛查未过，见筛查原始分项|
|Batch02-I10|同角色隐空间插值 Role-Local Mixup|生成筛查未过，见筛查原始分项|
|Batch02-I11|跨阶段导入复用决策 Cross-Stage Import Sharing|rate 未通过|
|Batch02-I12|精确融合嵌入查表 Exact Position-Token Lookup|rate 未通过|
|Batch02-I13|词表树剪枝更新 Trie-Pruned Updates|生成筛查未过，见筛查原始分项|
|Batch02-I14|词类信赖域搜索 Lexical Trust Search|生成筛查未过，见筛查原始分项|
|Batch02-I15|两边前缀软决策树 Prefix Soft Tree|校准门未过|
|Batch02-I16|前缀证据强度预测 Evidence Prefix Critic|校准门未过|
|Batch02-I17|失效风险排序训练 Pairwise Failure Ranking|校准门未过|
|Batch02-I18|闭式联想读出 Ridge Associative Readout|生成筛查未过，见筛查原始分项|
|Batch02-I19|后继共现回投 Continuation Backprojection|生成筛查未过，见筛查原始分项|
|Batch02-I20|圆周隐变量读出 Circular Latent Features|生成筛查未过，见筛查原始分项|
|Batch03-I01|迭代联想注意力 Iterative Associative Attention|生成筛查未过，见筛查原始分项|
|Batch03-I02|柯西核头混合 Cauchy Kernel Attention|生成筛查未过，见筛查原始分项|
|Batch03-I03|克罗内克通道适配 Kronecker Adapter|生成筛查未过，见筛查原始分项|
|Batch03-I04|稀疏赢家神经头 K-Winner Residual|生成筛查未过，见筛查原始分项|
|Batch03-I05|张量列车残差 Tensor-Train Residual|生成筛查未过，见筛查原始分项|
|Batch03-I06|置信残差聚焦 Focal Residual Risk|生成筛查未过，见筛查原始分项|
|Batch03-I07|原型几何漂移惩罚 Soft Gram Retention|生成筛查未过，见筛查原始分项|
|Batch03-I08|端点累积分布风险 Endpoint CDF Risk|生成筛查未过，见筛查原始分项|
|Batch03-I09|次序自辨别 Relative Order Probe|生成筛查未过，见筛查原始分项|
|Batch03-I10|同角色半样本矩对齐 Split-Moment Matching|生成筛查未过，见筛查原始分项|
|Batch03-I11|按输出需求裁剪能量求导 Output-Selective Energy Execution|formal 未过 strict group failure formal-d|
|Batch03-I12|基于支持上限的排序消除 Support-Bounded Top-K Elision|rate 未通过|
|Batch03-I13|残差字典量化搜索 Residual Quantizer Search|生成筛查未过，见筛查原始分项|
|Batch03-I14|行增量退火搜索 Vocabulary Row Annealing|生成筛查未过，见筛查原始分项|
|Batch03-I15|前缀序列扫描风险 GRU Histogram Critic|校准门未过|
|Batch03-I16|局部卷积风险 Convolutional Eligibility Critic|校准门未过|
|Batch03-I17|非对称风险预测 Asymmetric Eligibility Loss|校准门未过|
|Batch03-I18|协方差白化读出 Shrunk Whitening|生成筛查未过，见筛查原始分项|
|Batch03-I19|符号哈希记忆 Hyperplane Hash Memory|生成筛查未过，见筛查原始分项|
|Batch03-I20|双曲词典残差 Hyperbolic Prototype Readout|生成筛查未过，见筛查原始分项|
|Batch04-I01|差分注意力 Differential Channel Attention|生成筛查未过，见筛查原始分项|
|Batch04-I02|单纯形稀疏注意力 Simplex Projection Attention|生成筛查未过，见筛查原始分项|
|Batch04-I03|梯度分域低秩读出 Split-Gradient LoRA|生成筛查未过，见筛查原始分项|
|Batch04-I04|深度卷积极值融合 Depthwise Extremum Fusion|生成筛查未过，见筛查原始分项|
|Batch04-I05|正弦递归读出 Iterated Sine Readout|生成筛查未过，见筛查原始分项|
|Batch04-I06|困难位置配分损失 Hard-Position Partition Penalty|生成筛查未过，见筛查原始分项|
|Batch04-I07|边端点软对齐 Soft Endpoint Assignment|生成筛查未过，见筛查原始分项|
|Batch04-I08|角色校准矩 Role Calibration Moment|生成筛查未过，见筛查原始分项|
|Batch04-I09|跨位置隐态预见 Delayed State Prediction|生成筛查未过，见筛查原始分项|
|Batch04-I10|切空间对抗增强 Tangent Adversarial Training|生成筛查未过，见筛查原始分项|
|Batch04-I12|因果掩码块查表 Causal Tile Bank|rate 未通过|
|Batch04-I13|凸线搜索读出 Likelihood Line Search|生成筛查未过，见筛查原始分项|
|Batch04-I14|置信上界通道删减 UCB Block Removal|生成筛查未过，见筛查原始分项|
|Batch04-I15|前缀谱风险 Spectral Prefix Critic|校准门未过|
|Batch04-I16|收缩判别校正 Shrunk Density Critic|校准门未过|
|Batch04-I17|输入梯度正则敏感性 Jacobian Critic|校准门未过|
|Batch04-I18|隐通道相关表示 Channel Autocorrelation|生成筛查未过，见筛查原始分项|
|Batch04-I19|训练态近邻投票 Nearest-State Vote|生成筛查未过，见筛查原始分项|
|Batch04-I20|周期平移轴对词表 Axis-Pair Codebook|生成筛查未过，见筛查原始分项|
