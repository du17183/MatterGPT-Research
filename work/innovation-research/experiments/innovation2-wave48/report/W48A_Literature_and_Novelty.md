# W48-A　与已有算法最接近的部分

**判断**　I11 的潜在贡献集中在冻结推理流水线的执行方法、约束检验和实测归因。共享祖先进程、只算目标输出、延迟导入均已有技术基础。若要称为独立的自动优化算法，需要展示决策本身超过固定的成熟组合。本轮直接测试这一点。

本次按机制查考论文原文、官方摘要、开源实现与本机冻结版本。核对范围截至 2026-12-14。关键词包括 zygote / fork、dependency-aware cold starts、serverless DAG prewarming、partial evaluation、output pruning、energy-only inference、lazy imports、inference serving、SLICES inverse design。以下是最接近的公开工作及差异。检索范围不支持排他性的首创声明。

|问题|先行工作及已知能力|本项目的边界|
|---|---|---|
|材料逆向生成与恢复|[SLICES，Nature Communications 2023](https://www.nature.com/articles/s41467-023-42870-7) 研究晶体编码和三维恢复。[MatterGPT](https://arxiv.org/abs/2408.07608) 使用生成式 Transformer 处理属性条件逆向设计。|冻结生成与重构，在相同候选和重构槽上优化从启动到最后一批交付的时间。不能据此主张生成器学到了新的分布。|
|跨进程复用 D|[SOCK，ATC 2018](https://www.usenix.org/conference/atc18/presentation/oakes) 以预初始化父进程减少冷启动成本。[Forklift](https://www.serverlesscomputing.org/wosc10/papers/p3) 根据 Python 依赖拟合可派生进程树。|只在已经初始化的单线程 CPU 几何父进程和独立 D4 之间做二选一，固定 D 组合复用相同派生实现。没有学习任意进程树，也没有发明 fork。|
|端到端时延与争用|[ORION，OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/mahgoub) 联合考虑 DAG 的耗时依赖、资源、打包和预热。[Fork in the Road，OSDI 2025](https://www.usenix.org/conference/osdi25/presentation/chai-xiaohu) 研究控制路径、争用和用户初始化。|当前 D 只有一个共享点，实测时机、争用、IPC 也随之变化。用阶段耗时相加会重复计算重叠时间。|
|关键路径调度|[HEFT 与 CPOP，IEEE TPDS 2002，原文](https://disco.ethz.ch/courses/fs14/seminar/paper/Jochen/4.pdf) 处理异构处理器上的任务排序与映射。|I11 固定 B3 通道和核分配，沿用既有派发逻辑。D 的估分没有求一般 DAG 调度解，不能把执行时间图称作新调度算法。|
|推理系统优化|[INFaaS，ATC 2021](https://www.usenix.org/conference/atc21/presentation/romero) 选择满足性能、成本和精度要求的推理变体。[ServerlessLLM，OSDI 2024](https://www.usenix.org/conference/osdi24/presentation/fu) 处理加载、迁移和调度。|单机、固定精度、冻结权重、实际输出一致。没有替代 checkpoint、缩减物理计算预算或改变 GPU 加载格式。|
|目标专用计算 P|[Jones 1996](https://researchprofiles.ku.dk/en/publications/an-introduction-to-partial-evaluation/) 讨论静态已知信息与程序专门化。[Grappler 官方文档](https://www.tensorflow.org/guide/graph_optimization) 介绍依赖优化与无关输出节点裁剪。|P0 的已知需求是总能量，取出冻结包中现成的内层网络。没有编写通用图切分器或通用偏求值编译器。|
|能量与导数|[NequIP 模型配置](https://nequip.readthedocs.io/en/latest/guide/configuration/model.html) 区分是否计算导数，[ForceStressOutput 源码](https://github.com/mir-group/nequip/blob/main/nequip/nn/grad_output.py) 提供开关。|本机安装包有开关，部署归档没有保留可调用的对应字段。对照直接用相同归档中的能量子网络，保留真实输入和下游校正。B3 仍按原协议求力。|
|冻结与通用推理优化|[PyTorch 2.9 freeze](https://docs.pytorch.org/docs/2.9/generated/torch.jit.freeze.html) 可冻结评估图。[optimize_for_inference](https://docs.pytorch.org/docs/2.9/generated/torch.jit.optimize_for_inference.html) 在需要时先冻结，并应用构建特定的优化，文档标注为原型。|分别比较直接子模块、通用推理优化、I11 原 freeze。额外加载与图处理进入冷启动计时。通用优化并无普遍加速保证。|
|自动依赖裁剪 C|[Scientific Python SPEC 1](https://scientific-python.org/specs/spec-0001/) 已推荐按需加载子模块与函数。Forklift 也已探索依赖感知的初始化。|在受限调用点上枚举子集，并在特定消费者中关闭绘图能力探测。普通组同样延迟显式调用。只有超出强组合的实测差值才支持增加搜索复杂度。|

## 实验能回答什么

1. 原始六选三与 I11 的配对固定生成器、候选、槽位和下游判据，衡量执行方案整体收益。
2. 上轮八格消融测 D、P、C 的条件效应。上轮 ordinary 和 auto 的 D、P 一致，可检验自动选择相对普通延迟导入的净值。
3. 本轮 plain、jit 和 auto 使用相同的派生原语，比较两套能实际部署的强组合。两组都继承了项目的进程接入和 P0 适配代码，刻意让对照享有这些工程收益。没有在本机部署 SOCK、ORION 或 TensorFlow，也没有把其他论文的数字混入本机计时。
4. 两个新组合相对 auto 同时改变了计划、P0 子图处理和导入策略，不能单凭一列差值归因于 C。CPU 单项复核与上轮固定其余因素的对照用于补足归因。

## 可辩护的研究问题

在冻结 C2、B3、E3、D4 且保持同预算输出一致时，初始化共享与代理计算专门化如何改变最后交付所等待的阶段，哪些工作负载能获得完整收益？这与 C2 定义合法生成集合的任务分开。即使方法在原系统上达标，自动选路能否优于固定共享、适用范围是否覆盖新负载，仍要分别检验。

[执行模型](W48B_Execution_Model.md) · [强对照](W48C_Strong_Baselines.md) · [跨负载复验](W48D_Transfer.md)
