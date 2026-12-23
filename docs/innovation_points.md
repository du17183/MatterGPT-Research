# 源码路径与算法边界

## 端点引用和覆盖约束

[条件模型](../vendor/SLICES-v4.0.2/MatterGPT/1_train_generate/model.py)在提示下预测下一个词。[主实验](../slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/src/run116_aligned.py)导入 [P115 生成器](../slices-inverse-generation/archive/project/experiments/P115_c2_d4_integrated_validation/src/generate115.py)、[提示调度](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation/src/b2_prompt.py)以及 [P107 状态与随机流](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/src/request_state_manager.py)。[缓存压缩](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/src/kv_cache_compaction.py)与[连续批处理](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/src/continuous_batching.py)承担执行调度。

语法基础在 [P15](../slices-inverse-generation/archive/project/p15_20261122/src/constraints.py)。实际入口为 [P30 curriculum](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/src/mask30.py)。Prefix 更新声明和边相位，Masks 在采样前删除越界端点和剩余长度不可完成的选择。完整边界处还需检查覆盖和 EOS。对不同解码条件保留原始随机流和 Top-k、Top-p 参数。覆盖约束不会证明商图连通、空间群保持或物理稳定。[双因素结果](../outputs/Thesis_R5_Linux/evidence/ablation_requests.csv)把端点与覆盖拆开，完整检查与三维结果分别记账。

## 保序批量有限差分

[扰动与预算](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/objective_budget_validated.py)按活动变量和边界决定单侧步长。每个扰动分量使用实际可表示的分母，按原下标回填差商。[批量核](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py)汇集周期矢量、Gram 项和距离计算，[有序归约](../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation/src/batch_reduce.c)固定单点加法次序。普通数组实现可能改变浮点归约顺序。复现时保留原编译选项和浮点路径，不能用最终误差很小代替逐位检查。

[物理求值计数](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P403_physical_evaluation_budget/P403_Budget_Controller.py)在批开始前预留，区分已启动、完成与释放。一次 Python 回调可含多个物理求值点。P406 采用该目录下的原保序全批方案。更早的同名分支、自适应小批、W46 的对象复用和 I11 的进程优化均另列。[正式阶段](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_README.md)及[强基线复核](../outputs/Thesis_Phase2_20261222/01_B3_Independent_Contribution.md)保留各自参照。

## 评价与系统

[P111 评价](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation/src/metrics111.py)调用 [E3 双向匹配](../slices-inverse-generation/archive/project/experiments/P65_evaluation_reliability_audit/src/reference65.py)和 [结构距离](../slices-inverse-generation/archive/project/experiments/P38_token_level_diversity_attribution/src/geometry38.py)。[D4](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation/src/select111.py)在有效、有指纹和分数且 P0 误差不超过 0.35 的候选中由质量最高者起步，迭代最大化到当前集合的最小距离，若不足则按质量排序补位。[I11 开关](../work/innovation-research/experiments/innovation2-i11-factorial/src/switches.py)分别控制共享预载、目标专算和依赖裁剪，属于系统配置。
