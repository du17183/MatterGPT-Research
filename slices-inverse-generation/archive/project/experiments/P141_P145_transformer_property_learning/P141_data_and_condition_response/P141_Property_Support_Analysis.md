# P141 · 连续属性数据支持

形成能 / 带隙按原物理单位读取和同时比较，允许带隙真实零值。近邻查询来源于训练组观测属性，保留同组成且同晶系和同元素化学系统且同晶系两档。以形成能 0.35 eV/atom、带隙 0.50 eV 标准化。只保留真实间隔 [1.05,2.60] 且至少一个属性越过容差的同方向中/远对。真实条件始终在同一个结构上保持。这验证局部化学支持，不能据跨化学计量的记录证明完全同组成支持。

获得 354 个可用训练/验证/校准查询组。按范围与主轴计数为 `{'same_chemical_system_and_crystal_system/1': 245, 'same_chemical_system_and_crystal_system/0': 91, 'same_composition_system/1': 18}`。Train 有 136 个组成组，Validation 与 Calibration 的更有限样本支持真实但较弱。没有将原快照标签解释为新计算 DFT。

[P141 查询记录](../data/T01_queries.jsonl.gz) · [功效](../manifests/power_planning.csv)。以原历史 C2–C0 的成对 SD 0.2254 作为粗情景。12 组完全方差时 80% MDE 21.7pp；方差减四倍对应 SD 系数 0.5，MDE 仍 10.9pp。小效应的置信区间宽，需要三独立 Seed 与目标不重叠复验；模拟与实际效应分开。
