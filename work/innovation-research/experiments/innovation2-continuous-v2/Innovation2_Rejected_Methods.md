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
|Batch05-I01|跨头双投影 Talking-Heads Readout|验证 NLL 0.42673 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I02|双轴读出 Axial Readout|验证 NLL 0.42667 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I03|加乘门控 Arithmetic Readout|验证 NLL 0.42675 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I04|收缩平衡层 Contractive Refinement|验证 NLL 0.42710 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I05|置换块矩阵 Monarch Channel Mixer|验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I06|语法角色梯度投影 Role PCGrad|验证 NLL 0.42656 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I07|双扰动一致性 Dual-Pass R-Drop|验证 NLL 0.42646 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I08|符号动量更新 Sign Momentum|验证 NLL 0.43425 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I09|停止梯度双视图 Stop-Gradient Siamese Head|验证 NLL 0.42682 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I10|替换词鉴别 Replaced-Token Auxiliary|验证 NLL 0.42676 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I11|按需捕获与状态恢复 Transactional Bucket Capture|完整吞吐相对同底座 -0.61%，低于 5%。|
|Batch05-I12|跨层缓存地址公共式提升 Cross-Layer KV Address Hoist|完整吞吐相对同底座 +0.38%，低于 5%。|
|Batch05-I13|潜分支最大后验分配 Latent Expert Decoder|验证 NLL 0.42749 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I14|最短加权码树解码 Huffman Mass Decoder|验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I15|多实例前缀危险率 Noisy-OR Prefix Risk|校准 Brier 高于常数。盲集结果仅展示。|
|Batch05-I16|逐词形状函数 Neural Additive Risk|校准 Brier 高于常数。盲集结果仅展示。|
|Batch05-I17|缺席词证据 Bernoulli Absence Critic|校准 Brier 高于常数。盲集结果仅展示。|
|Batch05-I18|乘积键专家检索 Product-Key Experts|验证 NLL 0.42670 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I19|三值残差编码 Ternary Residual|验证 NLL 0.42681 高于冻结 0.42278，未测 B3 产出。|
|Batch05-I20|词面子串共享 Subword Logit Tying|验证 NLL 0.42701 高于冻结 0.42278，未测 B3 产出。|
|Batch06-I01|深度注意力 Depth Attention|初筛未通过，详见双带记录|
|Batch06-I02|守恒双流传输 Conservative Two-Stream|初筛未通过，详见双带记录|
|Batch06-I03|首层值残差 First-Value Skip|初筛未通过，详见双带记录|
|Batch06-I04|跨层键值重读 Shallow KV Retrieval|初筛未通过，详见双带记录|
|Batch06-I05|条件分支交叉缝合 Cross-Stitch|未通过 quantity,quality,rate|
|Batch06-I06|双向条件调制 Reciprocal FiLM|初筛未通过，详见双带记录|
|Batch06-I07|查询键长度校正 QK-Norm Bridge|初筛未通过，详见双带记录|
|Batch06-I08|并行虚拟前缀 Parallel Prefix Bank|初筛未通过，详见双带记录|
|Batch06-I09|内部激活重标定 IA3 Scaling|仅诊断，不允许晋级|
|Batch06-I10|前馈组压缩激励 Grouped SE|初筛未通过，详见双带记录|
|Batch06-I11|历史值时移 Temporal Shift|仅诊断，不允许晋级|
|Batch06-I12|动态边窗卷积 Dynamic Edge Window|初筛未通过，详见双带记录|
|Batch06-I13|正特征核路径 Positive-Kernel Path|初筛未通过，详见双带记录|
|Batch06-I14|多尺度指数记忆 Multi-Pole History|初筛未通过，详见双带记录|
|Batch06-I15|前驱寻址后继取值 Induction Retrieval|初筛未通过，详见双带记录|
|Batch06-I16|周期平移前缀矩 Translation Moments|初筛未通过，详见双带记录|
|Batch06-I17|同端点重访间隔 Endpoint Return Time|初筛未通过，详见双带记录|
|Batch06-I18|前缀关联计数分布 Incidence Profile|初筛未通过，详见双带记录|
|Batch06-I19|闭边三元绑定 Edge Binding|初筛未通过，详见双带记录|
|Batch06-I20|端点定向消息 Incident Message Memory|仅诊断，不允许晋级|
|Batch07-I01|主奇异子空间更新 Query PiSSA|合格但未进入方向名额|
|Batch07-I02|分块高秩共享更新 Block MoRA|合格但未进入方向名额|
|Batch07-I03|共享随机基对角调节 VeRA|初筛未通过，详见双带记录|
|Batch07-I04|多层偏置更新 BitFit|未通过 quantity,quality,rate|
|Batch07-I05|随机适配器重组 AdaMix|初筛未通过，详见双带记录|
|Batch07-I06|阶梯旁路 Ladder Side Network|合格但未进入方向名额|
|Batch07-I07|随机整块旁路 Stochastic Depth|初筛未通过，详见双带记录|
|Batch07-I08|输入嵌入噪声 NEFTune|合格但未进入方向名额|
|Batch07-I09|层间在线自蒸馏 Internal Distillation|未通过 quantity,rate|
|Batch07-I10|跨序列事件预测 Event CPC|合格但未进入方向名额|
|Batch07-I11|条件塔交叉寻址 Reciprocal Cross-Attention|初筛未通过，详见双带记录|
|Batch07-I12|增广张量融合 Augmented Tensor Fusion|未通过 quantity,quality,rate,paired|
|Batch07-I13|跨深度头协方差 Depth Head Correlation|初筛未通过，详见双带记录|
|Batch07-I14|正交增量融合 Orthogonal Innovation|合格但未进入方向名额|
|Batch07-I15|沿深度循环融合 Depth GRU|合格但未进入方向名额|
|Batch07-I16|相邻位移转角 Adjacent Translation Turns|初筛未通过，详见双带记录|
|Batch07-I17|平移二阶谱矩 Translation Scatter Invariants|初筛未通过，详见双带记录|
|Batch07-I18|无向端点对重数 Pair Multiplicity|初筛未通过，详见双带记录|
|Batch07-I19|按编号回读元素 Declaration Binding|仅诊断，不允许晋级|
|Batch07-I20|前缀短程游走 Local Walk Features|初筛未通过，详见双带记录|
|Batch08-I01|RMS 与中心化通路差分|初筛未通过，详见双带记录|
|Batch08-I02|前馈乘法门|初筛未通过，详见双带记录|
|Batch08-I03|分组 K/V 汇聚|初筛未通过，详见双带记录|
|Batch08-I04|并联 FFN 旁支|初筛未通过，详见双带记录|
|Batch08-I05|局部旋转位置路径|初筛未通过，详见双带记录|
|Batch08-I06|可拒收的注意力消息|仅诊断，不允许晋级|
|Batch08-I07|双塔跨相关去冗余|初筛未通过，详见双带记录|
|Batch08-I08|中层预测末端损失|初筛未通过，详见双带记录|
|Batch08-I09|双塔配对辨识|仅诊断，不允许晋级|
|Batch08-I10|剩余边数的算术监督|初筛未通过，详见双带记录|
|Batch08-I11|双条件共享潜变量|未通过 quantity,quality,rate,paired|
|Batch08-I12|浅层选择深层专家|初筛未通过，详见双带记录|
|Batch08-I13|深度三阶差分反馈|初筛未通过，详见双带记录|
|Batch08-I14|跨塔特征离散度交换|初筛未通过，详见双带记录|
|Batch08-I15|多层稳健中位数|初筛未通过，详见双带记录|
|Batch08-I16|平移符号在线重现记忆|初筛未通过，详见双带记录|
|Batch08-I17|周期自环事件累积|初筛未通过，详见双带记录|
|Batch08-I18|边内端点编号相对距离|初筛未通过，详见双带记录|
|Batch08-I19|端点平移轴覆盖状态|初筛未通过，详见双带记录|
|Batch08-I20|平移奇偶支撑谱|未通过 quantity,quality,retention,rate,paired|
|Batch09-I01|查询方向与模长分解|初筛未通过，详见双带记录|
|Batch09-I02|Hadamard 因子值写入|初筛未通过，详见双带记录|
|Batch09-I03|反射链键适配|未通过 quantity,quality,rate|
|Batch09-I04|动态分段前馈激活|初筛未通过，详见双带记录|
|Batch09-I05|同位置跨头响应归一化|初筛未通过，详见双带记录|
|Batch09-I06|双头联合地址通路|初筛未通过，详见双带记录|
|Batch09-I07|端点回归等待监督|初筛未通过，详见双带记录|
|Batch09-I08|新平移到达监督|初筛未通过，详见双带记录|
|Batch09-I09|边进度估计|合格但未进入方向名额|
|Batch09-I10|同源边关系重建|未通过 quantity,quality,rate|
|Batch09-I11|多深度级联瓶颈|未通过 quantity,quality,rate,paired|
|Batch09-I12|远距离可控直通|初筛未通过，详见双带记录|
|Batch09-I13|跨层扩张时间卷积|初筛未通过，详见双带记录|
|Batch09-I14|跨层增量幂均值|初筛未通过，详见双带记录|
|Batch09-I15|跨层最小二乘重建残差|初筛未通过，详见双带记录|
|Batch09-I16|端点有向平移通量|初筛未通过，详见双带记录|
|Batch09-I17|未触及节点计数|更正后未过筛，原 I18 诊断不计有效结论，见 Batch09/Correction.md|
|Batch09-I18|元素同类连接密度|更正后未过筛，原 I18 诊断不计有效结论，见 Batch09/Correction.md|
|Batch09-I19|重复行连续游程状态|初筛未通过，详见双带记录|
|Batch09-I20|序列化端点顺序统计|初筛未通过，详见双带记录|
|Batch10-I01|多层标量残差步长|初筛未通过，详见双带记录|
|Batch10-I02|可学习因子噪声适配|初筛未通过，详见双带记录|
|Batch10-I03|跨层共享非线性通道|合格但未进入方向名额|
|Batch10-I04|自值与均值校正注意力|初筛未通过，详见双带记录|
|Batch10-I05|块后统计量回投|初筛未通过，详见双带记录|
|Batch10-I06|零和 QKV 低秩更新|未通过 quantity,quality,rate,paired|
|Batch10-I07|同语法位置内的序列去拥挤|未通过 quantity,quality,rate,paired|
|Batch10-I08|输出配分稳定项反传至主干|初筛未通过，详见双带记录|
|Batch10-I09|前后段损失差正则|初筛未通过，详见双带记录|
|Batch10-I10|跨头最近回指重建|初筛未通过，详见双带记录|
|Batch10-I11|浅层生成深层线性算子|仅诊断，不允许晋级|
|Batch10-I12|跨深度动态限幅|初筛未通过，详见双带记录|
|Batch10-I13|多层注意力有符号对比变换|初筛未通过，详见双带记录|
|Batch10-I14|跨塔分歧驱动深浅融合|初筛未通过，详见双带记录|
|Batch10-I15|最大加法深度路径|初筛未通过，详见双带记录|
|Batch10-I16|连续三平移的定向体积|初筛未通过，详见双带记录|
|Batch10-I17|前缀分量起始事件|初筛未通过，详见双带记录|
|Batch10-I18|最长重复后缀记忆|初筛未通过，详见双带记录|
|Batch10-I19|声明元素丰富度|仅诊断，不允许晋级|
|Batch10-I20|分轴符号翻转过程|初筛未通过，详见双带记录|
|Batch11-I01|六路固定掩码的瓶颈网络|初筛未通过，详见双带记录|
|Batch11-I02|批内秩一权值集成|初筛未通过，详见双带记录|
|Batch11-I03|反向配对的隐变量|初筛未通过，详见双带记录|
|Batch11-I04|软路由与生成分支绑定|未通过 quantity,rate,paired|
|Batch11-I05|按成员重接注意力头|初筛未通过，详见双带记录|
|Batch11-I06|瓶颈高斯扰动与尺度先验|初筛未通过，详见双带记录|
|Batch11-I07|通路间距保持目标|初筛未通过，详见双带记录|
|Batch11-I08|深层恢复早期分支身份|合格但未进入方向名额|
|Batch11-I09|分支更新体积正则|初筛未通过，详见双带记录|
|Batch11-I10|反事实平均表示约束|未通过 quantity,quality,rate,paired|
|Batch11-I11|按候选分派不同层直连|初筛未通过，详见双带记录|
|Batch11-I12|非线性路径曲率残差|初筛未通过，详见双带记录|
|Batch11-I13|分支限定的跨塔读写|仅诊断，不允许晋级|
|Batch11-I14|深度正弦基分工|初筛未通过，详见双带记录|
|Batch11-I15|方向相似度分位读取|初筛未通过，详见双带记录|
|Batch11-I16|边相位轮转状态|初筛未通过，详见双带记录|
|Batch11-I17|有向平移轴各路专属观测|初筛未通过，详见双带记录|
|Batch11-I18|多时间跨度的角色回读|仅诊断，不允许晋级|
|Batch11-I19|按分支绑定原子锚点|初筛未通过，详见双带记录|
|Batch11-I20|六个坐标系下的前缀表示|初筛未通过，详见双带记录|
