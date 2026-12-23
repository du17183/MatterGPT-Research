# Batch01 论文与开源实现

文献检索覆盖 2023–2026。采用三篇能映射到可运行读出或验证模块的工作。其他机制按本项目设计记录，未声称学界首创。未直接复制论文的模型、权重或基准数值。

|编号|来源及实现|核对的方法与本地差别|
|---|---|---|
|P1|Zihan Qiu、Zekun Wang、Bo Zheng、Zeyu Huang、Kaiyue Wen、Songlin Yang、Rui Men、Le Yu、Fei Huang、Suozhi Huang、Dayiheng Liu、Jingren Zhou、Junyang Lin，NeurIPS 2025，[Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free](https://papers.neurips.cc/paper_files/paper/2025/file/904e89bb4e632e75fb47f093b620b257-Paper-Conference.pdf)，[仓库](https://github.com/qiuzh20/gated_attention)|方法段对比门放置位置、粒度和非线性。I01 借鉴点积注意力后乘门，注意力只在同一 Token 的通道子块间计算，原模型时序注意力保持冻结。|
|P2|Shih-Yang Liu、Chien-Yi Wang、Hongxu Yin、Pavlo Molchanov、Yu-Chiang Frank Wang、Kwang-Ting Cheng、Min-Hung Chen，ICML 2024，[DoRA: Weight-Decomposed Low-Rank Adaptation](https://proceedings.mlr.press/v235/liu24bn.html)，[方法正文](https://arxiv.org/pdf/2402.09353)，[仓库](https://github.com/NVlabs/DoRA)|方法段将预训练权重拆为方向和幅值，低秩方向更新后按向量重新归一。I05 限于读出端，沿输出行分解，四类共享比例增益。低秩本身已有先例。|
|P3|Yury Gorishniy、Akim Kotelnikov、Artem Babenko，ICLR 2025，[TabM: Advancing Tabular Deep Learning With Parameter-Efficient Ensembling](https://proceedings.iclr.cc/paper_files/paper/2025/file/c1ba41c694834aeef91ae161711d4939-Paper-Conference.pdf)，[仓库](https://github.com/yandex-research/tabm)|§3.2 及后续方法讨论以成员独立缩放向量共享大矩阵。I16 取其共享方式，用五路声明输入和风险监督，未重现原表格基准。|

早期的普通差分注意力已有本地历史记录。核对 Tianzhu Ye、Li Dong、Yuqing Xia、Yutao Sun、Yi Zhu、Gao Huang、Furu Wei 的 [Differential Transformer](https://arxiv.org/pdf/2410.05258)（ICLR 2025，[仓库](https://github.com/microsoft/unilm/tree/master/Diff-Transformer)）后，确认双 softmax 相减已在 W39 讨论，未计入新机制。


# Batch02 新文献与机制边界

* P4，Weiyang Liu、Zeju Qiu、Yao Feng、Yuliang Xiu、Yuxuan Xue、Longhui Yu、Haiwen Feng、Zhen Liu、Juyeon Heo、Songyou Peng、Yandong Wen、Michael J. Black、Adrian Weller、Bernhard Schölkopf，ICLR 2024，[Parameter-Efficient Orthogonal Finetuning via Butterfly Factorization](https://arxiv.org/html/2311.06243v2)，[项目与会议](https://boft.wyliu.com/)，[代码](https://github.com/wy1iu/butterfly-oft)。方法段用分解的正交变换共享调整预训练权重。I03 采用三个固定间距的成对旋转，使所有输出行的内积在实数下保持不变，未复刻论文训练规模。
* P5，Xiaohu Chai、Tianyu Zhou、Keyang Hu、Jianfeng Tan、Tiwei Bie、Anqi Shen、Dawei Shen、Qi Xing、Shun Song、Tongkai Yang、Le Gao、Feng Yu、Zhengyu He、Dong Du、Yubin Xia、Kang Chen、Yu Chen，OSDI 2025，[Fork in the Road: Reflections and Optimizations for Cold Start Latency in Production Serverless Systems](https://www.usenix.org/conference/osdi25/presentation/chai-xiaohu)，[方法正文](https://www.usenix.org/system/files/osdi25-chai-xiaohu.pdf)，[AFaaS 公开轨迹](https://github.com/antgroup/AFaaS)。方法第 4 节讨论种子分层、运行时调用和资源准备。公开轨迹与可复现实验的运行时代码分开。I11 借鉴祖先状态共享，按本机导入成本估计 D4 是否应从几何进程派生。冷启动到 D4 计入全部初始化时间。

历史差异见 [前批机制和源码散列](history/batch01.json)。统一加载和进程写时复制已用于原共享快版。I11 的增量限于跨异构阶段的状态继承和代价选择。两种可选执行计划即使节约了时间，也仍需隔离提前启动贡献。


# Batch03 文献与实现

P6，Chuin Wei Tan、Marc L. Descoteaux、Mit Kotak、Gabriel de Miranda Nascimento、Seán R. Kavanagh、Laura Zichi、Menghang Wang、Aadit Saluja、Yizhong R. Hu、Tess Smidt、Anders Johansson、William C. Witt、Boris Kozinsky、Albert Musaelian，[High-performance training and inference for deep equivariant interatomic potentials](https://arxiv.org/abs/2504.16068)，2025 年预印本版本，[方法 §II](https://arxiv.org/html/2504.16068v1)，[NequIP 源码](https://github.com/mir-group/nequip)。方法覆盖计算图转化、训练及推理编译、张量运算优化。采用预印本身份，不推断会议。

I11 的本地假设来自检查冻结 P0 与 TorchScript 实际调用链。E3 使用的 P0 只读取总能量，完整接口还包含位置和应变的反向求导。保留同一模型字节、邻接、化学势校正和单位，把 P0 的单结构调用限定在能量子图，其他输入回到原调用。B3 仍需要力，保持原样。没有把论文的编译器贡献或通用自动微分裁剪主张为原创。

另一因子只复用 [Batch02-I11](../innovation2-batch02/I11/README.md)。与原有 D4 启动优化分开比较。其余方案为自拟任务组合，未主张基础算法本身首次出现。


# Batch04 文献与复现边界

P7，Shaowen Wang、Linxi Yu、Jian Li，[LoRA-GA: Low-Rank Adaptation with Gradient Approximation](https://arxiv.org/abs/2407.05000)，2024，按 arXiv 预印本版本引用。[方法第 3.2 至 3.4 节](https://arxiv.org/html/2407.05000v1)及[作者实现](https://github.com/Outsider565/LoRA-GA)。该文用梯度的奇异向量分别初始化低秩因子，并在基座补偿初值。I03 取首个训练小批次的因果续写读出梯度，用互斥的两个八维子空间初始化，在读出函数内减去初始乘积。没有修改原模型张量、复现作者的大模型训练或声称这一初始化是自主首创。

I11 使用本地 Python 导入时间、实际源码符号引用和冻结代理输出开发。已知技术包括延迟加载、可选依赖隔离和按需执行。上一批 I11 原样保留作强对照。只将跨三进程识别多个引入源、按调用者选择延迟边并实测输出一致性作为本批研究对象，不能据此主张通用延迟加载首创。其余 B 项为本任务具体组合。

## [Batch05 论文与迁移边界](../innovation2-batch05/Batch05_Literature_Review.md)

- [跨头双投影 Talking-Heads Readout](https://arxiv.org/pdf/2003.02436)
- [双轴读出 Axial Readout](https://arxiv.org/pdf/1912.12180)
- [加乘门控 Arithmetic Readout](https://arxiv.org/pdf/1808.00508)
- [收缩平衡层 Contractive Refinement](https://arxiv.org/pdf/1909.01377)
- [置换块矩阵 Monarch Channel Mixer](https://arxiv.org/pdf/2310.12109)
- [语法角色梯度投影 Role PCGrad](https://arxiv.org/pdf/2001.06782)
- [双扰动一致性 Dual-Pass R-Drop](https://arxiv.org/pdf/2106.14448)
- [符号动量更新 Sign Momentum](https://arxiv.org/pdf/2302.06675)
- [停止梯度双视图 Stop-Gradient Siamese Head](https://arxiv.org/pdf/2011.10566)
- [替换词鉴别 Replaced-Token Auxiliary](https://arxiv.org/pdf/2003.10555)
- [按需捕获与状态恢复 Transactional Bucket Capture](https://arxiv.org/pdf/2604.06664)
- [跨层缓存地址公共式提升 Cross-Layer KV Address Hoist](https://arxiv.org/pdf/2101.01332)
- [潜分支最大后验分配 Latent Expert Decoder](https://arxiv.org/pdf/1711.03953)
- [最短加权码树解码 Huffman Mass Decoder](https://arxiv.org/pdf/1310.4546)
- [多实例前缀危险率 Noisy-OR Prefix Risk](https://arxiv.org/pdf/1804.01146)
- [逐词形状函数 Neural Additive Risk](https://arxiv.org/pdf/2004.13912)
- [缺席词证据 Bernoulli Absence Critic](https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf)
- [乘积键专家检索 Product-Key Experts](https://arxiv.org/pdf/2407.04153)
- [三值残差编码 Ternary Residual](https://arxiv.org/pdf/2402.17764)
- [词面子串共享 Subword Logit Tying](https://arxiv.org/pdf/1607.04606)

## [Batch06 论文与迁移边界](../innovation2-batch06/Batch06_Literature_Review.md)

- [深度注意力 Depth Attention](https://arxiv.org/pdf/2603.15031)
- [守恒双流传输 Conservative Two-Stream](https://arxiv.org/pdf/2512.24880)
- [首层值残差 First-Value Skip](https://arxiv.org/pdf/2410.17897)
- [跨层键值重读 Shallow KV Retrieval](https://arxiv.org/pdf/2405.12981)
- [条件分支交叉缝合 Cross-Stitch](https://arxiv.org/pdf/1604.03539)
- [双向条件调制 Reciprocal FiLM](https://arxiv.org/pdf/1709.07871)
- [查询键长度校正 QK-Norm Bridge](https://arxiv.org/pdf/2010.04245)
- [并行虚拟前缀 Parallel Prefix Bank](https://arxiv.org/pdf/2101.00190)
- [内部激活重标定 IA3 Scaling](https://arxiv.org/pdf/2205.05638)
- [前馈组压缩激励 Grouped SE](https://arxiv.org/pdf/1709.01507)
- [历史值时移 Temporal Shift](https://arxiv.org/pdf/2305.13048)
- [动态边窗卷积 Dynamic Edge Window](https://arxiv.org/pdf/1901.10430)
- [正特征核路径 Positive-Kernel Path](https://arxiv.org/pdf/2006.16236)
- [多尺度指数记忆 Multi-Pole History](https://arxiv.org/pdf/2209.10655)
- [前驱寻址后继取值 Induction Retrieval](https://transformer-circuits.pub/2022/in-context-learning-and-induction-heads/index.html)
- [周期平移前缀矩 Translation Moments](https://arxiv.org/pdf/1703.06114)
- [同端点重访间隔 Endpoint Return Time](https://arxiv.org/pdf/1803.02155)
- [前缀关联计数分布 Incidence Profile](https://arxiv.org/pdf/2106.05234)
- [闭边三元绑定 Edge Binding](https://arxiv.org/pdf/1610.04325)
- [端点定向消息 Incident Message Memory](https://arxiv.org/pdf/1704.01212)

## [Batch07 论文与迁移边界](../innovation2-batch07/Batch07_Literature_Review.md)

- [主奇异子空间更新 Query PiSSA](https://arxiv.org/pdf/2404.02948)
- [分块高秩共享更新 Block MoRA](https://arxiv.org/pdf/2405.12130)
- [共享随机基对角调节 VeRA](https://arxiv.org/pdf/2310.11454)
- [多层偏置更新 BitFit](https://arxiv.org/pdf/2106.10199)
- [随机适配器重组 AdaMix](https://arxiv.org/pdf/2205.12410)
- [阶梯旁路 Ladder Side Network](https://arxiv.org/pdf/2206.06522)
- [随机整块旁路 Stochastic Depth](https://arxiv.org/pdf/1603.09382)
- [输入嵌入噪声 NEFTune](https://arxiv.org/pdf/2310.05914)
- [层间在线自蒸馏 Internal Distillation](https://arxiv.org/pdf/1910.01108)
- [跨序列事件预测 Event CPC](https://arxiv.org/pdf/1807.03748)
- [条件塔交叉寻址 Reciprocal Cross-Attention](https://arxiv.org/pdf/1706.03762)
- [增广张量融合 Augmented Tensor Fusion](https://arxiv.org/pdf/1707.07250)
- [跨深度头协方差 Depth Head Correlation](https://arxiv.org/pdf/2106.09681)
- [正交增量融合 Orthogonal Innovation](https://arxiv.org/pdf/2110.04366)
- [沿深度循环融合 Depth GRU](https://arxiv.org/pdf/1406.1078)
- [相邻位移转角 Adjacent Translation Turns](https://arxiv.org/pdf/1704.01212)
- [平移二阶谱矩 Translation Scatter Invariants](https://arxiv.org/pdf/1703.06114)
- [无向端点对重数 Pair Multiplicity](https://arxiv.org/pdf/2106.05234)
- [按编号回读元素 Declaration Binding](https://arxiv.org/pdf/1506.03134)
- [前缀短程游走 Local Walk Features](https://arxiv.org/pdf/1609.02907)

## [Batch08 论文与迁移边界](../innovation2-batch08/Batch08_Literature_Review.md)

- [RMS 与中心化通路差分](https://arxiv.org/pdf/1910.07467)
- [前馈乘法门](https://arxiv.org/pdf/2002.05202)
- [分组 K/V 汇聚](https://arxiv.org/pdf/2305.13245)
- [并联 FFN 旁支](https://arxiv.org/pdf/2204.02311)
- [局部旋转位置路径](https://arxiv.org/pdf/2104.09864)
- [可拒收的注意力消息](https://arxiv.org/pdf/1706.03762)
- [双塔跨相关去冗余](https://arxiv.org/pdf/2103.03230)
- [中层预测末端损失](https://arxiv.org/pdf/1905.03677)
- [双塔配对辨识](https://arxiv.org/pdf/1810.04805)
- [剩余边数的算术监督](https://arxiv.org/pdf/1902.00751)
- [双条件共享潜变量](https://arxiv.org/pdf/1702.01992)
- [浅层选择深层专家](https://arxiv.org/pdf/1701.06538)
- [深度三阶差分反馈](https://arxiv.org/pdf/1806.07366)
- [跨塔特征离散度交换](https://arxiv.org/pdf/1703.06868)
- [多层稳健中位数](https://arxiv.org/pdf/2603.15031)
- [平移符号在线重现记忆](https://arxiv.org/pdf/1703.06114)
- [周期自环事件累积](https://arxiv.org/pdf/2106.05234)
- [边内端点编号相对距离](https://arxiv.org/pdf/1803.02155)
- [端点平移轴覆盖状态](https://arxiv.org/pdf/1704.01212)
- [平移奇偶支撑谱](https://arxiv.org/pdf/1703.06114)

## [Batch09 论文与迁移边界](../innovation2-batch09/Batch09_Literature_Review.md)

- [查询方向与模长分解](https://arxiv.org/pdf/2402.09353)
- [Hadamard 因子值写入](https://arxiv.org/pdf/2108.06098)
- [反射链键适配](https://arxiv.org/pdf/2405.17484)
- [动态分段前馈激活](https://arxiv.org/pdf/2003.10027)
- [同位置跨头响应归一化](https://arxiv.org/pdf/2301.00808)
- [双头联合地址通路](https://arxiv.org/pdf/2002.07028)
- [端点回归等待监督](https://arxiv.org/pdf/2002.09291)
- [新平移到达监督](https://arxiv.org/pdf/1902.00751)
- [边进度估计](https://arxiv.org/pdf/1904.07418)
- [同源边关系重建](https://arxiv.org/pdf/1611.07308)
- [多深度级联瓶颈](https://arxiv.org/pdf/1608.06993)
- [远距离可控直通](https://arxiv.org/pdf/1505.00387)
- [跨层扩张时间卷积](https://arxiv.org/pdf/1511.07122)
- [跨层增量幂均值](https://arxiv.org/pdf/2006.07739)
- [跨层最小二乘重建残差](https://arxiv.org/pdf/1912.10557)
- [端点有向平移通量](https://arxiv.org/pdf/1704.01212)
- [未触及节点计数](https://arxiv.org/pdf/1703.06114)
- [元素同类连接密度](https://arxiv.org/pdf/1706.02216)
- [重复行连续游程状态](https://arxiv.org/pdf/2002.09291)
- [序列化端点顺序统计](https://arxiv.org/pdf/1803.02155)

## [Batch10 论文与迁移边界](../innovation2-batch10/Batch10_Literature_Review.md)

- [多层标量残差步长](https://arxiv.org/pdf/2003.04887)
- [可学习因子噪声适配](https://arxiv.org/pdf/1706.10295)
- [跨层共享非线性通道](https://arxiv.org/pdf/1909.11942)
- [自值与均值校正注意力](https://arxiv.org/pdf/2311.01906)
- [块后统计量回投](https://arxiv.org/pdf/2002.04745)
- [零和 QKV 低秩更新](https://arxiv.org/pdf/2106.09685)
- [同语法位置内的序列去拥挤](https://arxiv.org/pdf/2202.06417)
- [输出配分稳定项反传至主干](https://arxiv.org/pdf/2202.08906)
- [前后段损失差正则](https://arxiv.org/pdf/1902.00751)
- [跨头最近回指重建](https://arxiv.org/pdf/1611.07308)
- [浅层生成深层线性算子](https://arxiv.org/pdf/1609.09106)
- [跨深度动态限幅](https://arxiv.org/pdf/1805.06085)
- [多层注意力有符号对比变换](https://arxiv.org/pdf/1608.06993)
- [跨塔分歧驱动深浅融合](https://arxiv.org/pdf/1702.01992)
- [最大加法深度路径](https://arxiv.org/pdf/1603.05027)
- [连续三平移的定向体积](https://arxiv.org/pdf/1704.01212)
- [前缀分量起始事件](https://arxiv.org/pdf/1706.02216)
- [最长重复后缀记忆](https://arxiv.org/pdf/1706.03762)
- [声明元素丰富度](https://arxiv.org/pdf/1703.06114)
- [分轴符号翻转过程](https://arxiv.org/pdf/2002.09291)

## [Batch11 论文与迁移边界](../innovation2-batch11/Batch11_Literature_Review.md)

- [六路固定掩码的瓶颈网络](https://arxiv.org/pdf/1512.05287)
- [批内秩一权值集成](https://arxiv.org/pdf/2002.06715)
- [反向配对的隐变量](https://arxiv.org/pdf/1606.05328)
- [软路由与生成分支绑定](https://arxiv.org/pdf/1701.06538)
- [按成员重接注意力头](https://arxiv.org/pdf/1905.10650)
- [瓶颈高斯扰动与尺度先验](https://arxiv.org/pdf/1505.05424)
- [通路间距保持目标](https://arxiv.org/pdf/1903.05628)
- [深层恢复早期分支身份](https://arxiv.org/pdf/1606.03657)
- [分支更新体积正则](https://arxiv.org/pdf/1207.6083)
- [反事实平均表示约束](https://arxiv.org/pdf/1506.02142)
- [按候选分派不同层直连](https://arxiv.org/pdf/1608.06993)
- [非线性路径曲率残差](https://arxiv.org/pdf/1603.05027)
- [分支限定的跨塔读写](https://arxiv.org/pdf/1702.01992)
- [深度正弦基分工](https://arxiv.org/pdf/1706.03762)
- [方向相似度分位读取](https://arxiv.org/pdf/2603.15031)
- [边相位轮转状态](https://arxiv.org/pdf/2305.07185)
- [有向平移轴各路专属观测](https://arxiv.org/pdf/1703.06114)
- [多时间跨度的角色回读](https://arxiv.org/pdf/1609.03499)
- [按分支绑定原子锚点](https://arxiv.org/pdf/1704.01212)
- [六个坐标系下的前缀表示](https://arxiv.org/pdf/1703.06114)
