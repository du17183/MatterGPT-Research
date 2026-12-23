# Batch04 文献与复现边界

P7，Shaowen Wang、Linxi Yu、Jian Li，[LoRA-GA: Low-Rank Adaptation with Gradient Approximation](https://arxiv.org/abs/2407.05000)，2024，按 arXiv 预印本版本引用。[方法第 3.2 至 3.4 节](https://arxiv.org/html/2407.05000v1)及[作者实现](https://github.com/Outsider565/LoRA-GA)。该文用梯度的奇异向量分别初始化低秩因子，并在基座补偿初值。I03 取首个训练小批次的因果续写读出梯度，用互斥的两个八维子空间初始化，在读出函数内减去初始乘积。没有修改原模型张量、复现作者的大模型训练或声称这一初始化是自主首创。

I11 使用本地 Python 导入时间、实际源码符号引用和冻结代理输出开发。已知技术包括延迟加载、可选依赖隔离和按需执行。上一批 I11 原样保留作强对照。只将跨三进程识别多个引入源、按调用者选择延迟边并实测输出一致性作为本批研究对象，不能据此主张通用延迟加载首创。其余 B 项为本任务具体组合。
