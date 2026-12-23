# G02 N13 精修稳定性

用三份保存的精修前输入分别运行 CPU 和 GPU。每份各重复两次。使用同批冻结 OAM-S 参数、ASE BFGS、ExpCellFilter、联合力阈值 0.2 与 100 步。晶胞退化后的预处理起点和 FIRE 回退沿用冻结实现。另选三份新开发结构做成对回归。逐次计算器调用保存坐标、晶胞、应力、力、能量和时间。轨迹比较按调用序号，回退以后调用序号可能对应不同的物理阶段。

|输入|CPU 两次步数|GPU 两次步数|CPU/GPU 第一次末态匹配|CPU/GPU 第一次末态体积差 Å³|
|---|---|---|---|---:|
|n13_b3|100, 100|100, 100|False|43.05|
|n13_trf_jac|100, 100|100, 100|False|59.92|
|n13_guarded|200, 200|100, 200|False|3.49|

新开发结构的首次 CPU/GPU 末态双向匹配为 3/3。N13 的旧三臂输入在精修前构型等价，另有同一精确输入的 GPU 重复也可落入不同末态或改变塌缩回退分支。观测支持迭代的数值敏感性。它没有唯一归因到某个算子、邻居排列或 TF32。一次结构匹配不能代替重复收敛或代理合同。

[各设备收敛表](stage1_refinement_analysis/control/relax_runs.csv) · [轨迹对照](stage1_refinement_analysis/control/trajectory_comparison.csv) · [轨迹图](reports/figures/n13_trajectory.png)
