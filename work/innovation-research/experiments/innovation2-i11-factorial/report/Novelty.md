# 研究贡献与可主张的边界

## 研究问题

保持 C2 合法性、冻结 B3 目标、代理打分和 D4 判定，怎样在单卡 GPU 生成与多进程 CPU 求解重叠的情况下，缩短每批从冷启动到最终交付的关键路径？本次分解的三个开关都在生成器下游，不涉及 Transformer 结构学习。相对三候选多交付的结构，须归在原六选三路线。

## D　跨阶段初始化共享

已有的 [SOCK，USENIX ATC 2018](https://www.usenix.org/conference/atc18/presentation/oakes) 使用预加载进程与派生机制减少包初始化。[Forklift](https://www.serverlesscomputing.org/wosc10/papers/p3) 进一步把 Python 包依赖和进程派生树作为优化对象。进程派生、写时复制、共享导入和预热本身都已有前例。

本地 [D4 计划及进程实现](../../innovation2-batch02/I11/algorithm.py) 将 B3 初始化后的只读 CPU 环境用作 D4 的父进程。单线程约束、释放时点、模块重叠、派生成本和最后一个 B3 槽构成具体决策。独立 D4 也提前启动，二者使用相同的 select_d4.py 和预加载边界。因此 D 比的是共享和独立预加载两种执行路径。D 包含继承、启动时刻、IPC 和竞争变化，端到端差不能全算为写时复制的贡献。

该策略从历史 timing.csv 估计独立初始化成本，令候选 x 取共享或独立，按 max(末个 B3 时刻，D4 预测完成时刻) 加 0.1 倍初始化代价评分。所有开启 D 的运行均使用同一历史输入，并要求结果为共享。它没有学习新负载，也没有观察到在线切换。因此可以主张在本任务上验证了跨阶段共享的收益，尚不能主张自适应调度器优于固定共享。

## P　面向评分目标的计算限制

[NequIP 的 ForceStressOutput 源码](https://github.com/mir-group/nequip/blob/main/nequip/nn/grad_output.py) 已包含关闭力与应力输出的机制。本机 0.17.1 的 [实现](../../../../../slices-inverse-generation/.venv-rebuild/lib/python3.10/site-packages/nequip/nn/grad_output.py) 第 109 行在禁用导数时直接返回能量函数，第 313 行提供 disable_ForceStressOutput。[官方模型说明](https://nequip.readthedocs.io/en/latest/guide/configuration/model.html) 也区分仅能量和导数配置。已有 API 的适用范围和序列化模型是否保留该开关是两个问题。

本地 [P0 实现](../../innovation2-batch03/I11/energy.py) 从完全相同的 TorchScript 文件取得底层网络，冻结推理图，只返回 total_energy，保留原始输入适配与化学势校正。只有 P0 评分使用，B3 弛豫仍计算需要的力。应把它定位为面向冻结模型的目标专用推理和等价性验证。即使有大幅局部加速，不能宣称发明能量计算、反向传播裁剪或新的势函数。

## C　导入点发现与联合取舍

[Scientific Python SPEC 1](https://scientific-python.org/specs/spec-0001/) 说明了按需加载子模块与函数的通用做法。基于剖析信息优化启动也有 [ColdSpy](https://deepblue.lib.umich.edu/bitstream/handle/2027.42/193119/Al_Zein_Thesis_Profile_Guided_Optimization.pdf?isAllowed=y&sequence=1) 等工作。普通延迟加载是应当保留的强控制。

本地 [选择器](../../innovation2-i11-rescue/src/plan.py) 限定人工批准的功能族，依据实际导入与 AST 使用点生成动作，联合考虑同一模块的多个加载路径。三个阶段分别有 3、1、3 个二元动作。上一轮在 CPU 上枚举 18 个子集各三次，先保留离最短阶段中位时间不超过 60 毫秒的组合，再优先选动作少的组合。预计算开销不计入单批，使用时的加载与检查计入冷启动。该算法只按阶段目标筛选，未全局优化最后交付时刻。这里直接复用 [原策略](../config/policy.json)，未在本次数据上重新挑选动作。候选发现、共享依赖路径联合消除、按阶段定策略是可以论述的具体方法；穷举、白名单、延迟导入和禁用可选绘图分支本身不宜主张为新算法。

对比 C 和关闭 C 可以说明这套机制相对完全不裁剪的价值。对比 DPC 与 DP 加普通延迟加载才能看出自动策略相对常规方案的增量。二者动作也不同，不能独立证明搜索算法本身优于手工最优解。

## 论文定位

适合的论题是“输出等价约束下的材料逆向生成跨阶段执行优化”。建议写明可行执行计划、资源依赖、交付时刻目标、正确性约束、复杂度和失效条件。实验把同输出的时间收益与六选三产生的结构收益分开，并给出不同负载上各阶段的作用和相互遮蔽。消融只能回答执行效果，不能证明技术首创。文献核查用于限定可主张范围，不构成全球首创性查新或学校学位认定。
