# S01 相关工作边界

公开资料核查日期为 2026-12-09。FIFO 与 SPT 比较入队顺序和短任务优先，SPT 的常见队列延迟目标与本轮固定批 Makespan 不同。LPT 是已知机器并行任务组合的强尾部基准，因此单纯长任务优先无法建立贡献。 [Graham 1969](https://doi.org/10.1137/0117039)

| 方法 | 理想问题 | 本轮关系 |
|---|---|---|
| Backpressure / MaxWeight | 用队列状态安排受约束网络服务，重点稳定与吞吐。 | S01 的信用基于预期下游算时，存在严格槽位和保守内存包络。未证明随机到达网络稳定性。 [Tassiulas–Ephremides 1992](https://www.di.ens.fr/~busic/mar/projets/TE92.pdf) |
| Work-Stealing | 空闲 Worker 从其他 Worker 的局部队列取得工作，降低闲置。 | 保持 P96 continuation 在原 Worker，只迁移执行核归属。未验证分布式任务窃取或相关参数。 [Blumofe–Leiserson 1999](https://doi.org/10.1145/324133.324234) |
| Cost-aware / HEFT / CPOP | 以离线 DAG、执行与通信费用实现异构处理器上的较早完成。 | S01 用明确历史阶段、可见特征和本次已完成阶段耗时更新，驻留成本在运行时受限。冻结便捷后端仅验证 CPU，预检的 H20 已占用。 [Topcuoglu 等 2002](https://disco.ethz.ch/courses/fs14/seminar/paper/Jochen/4.pdf) |
| 任务流图系统 | 由阶段依赖触发异步执行，结合异构设备及传输。 | 本研究的实际可复用增量是保持原 P96 数值栈与 SHA/CIF 合同的原生阶段适配与资源计量，普适性和算法收益仍以独立对照为门。 [Augonnet 等、StarPU](https://doi.org/10.1002/cpe.1631) |

本轮固定优先级、硬槽位分配、受控任务在途与等待老化均有成熟先例。具体剩余工作量、阶段交接、包络和失败证据可以形成可复现系统实验。只有对简单排序和强基线的独立收益足够明确，才考虑计算机算法贡献。

在实测面板上是否优于成熟控制由固定判据决定。[配对效应](P386_Paired_Effects.csv) · [消融和运行条件](P386_Dev_Benchmark_Context.md)
