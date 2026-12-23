# Force-field 目标与梯度

18 次实际 GFN 调用包含 69.95s 全目标构建和 64.87s helper。vendor 发生在 Stage2 之前，构建有限拓扑角键目标，Stage2 数值导数没有调用其力。原生 NBF、参数文件及 C/Fortran 路径分离；ABI 内参数解析、静电负载与索引子函数单独计时未核查。P314 的实测中 NBF Python 约占 1.95%，vendor 36.11%。Stage3 OAM-S 使用独立邻居与力应力调用。 [逐请求](P340_GFNFF_Profile.csv)

6 个相同原生初始点的 Stage2 猜测。BFGS 原盒和上限保持。P6 解析和 P6 对角在相同物理目标上后验检查原生 f。trust-constr 的内部终止不同，仅作用于证伪的外部对照。原生目标恶化门按历史 P6 1% 或 1e−6，另报告精确 x 和结构比较。

| 臂 | n | Stage2 s | f 护栏通过 | 结构匹配 | x 逐位相同 |
|---|---:|---:|---:|---:|---:|
| native | 6 | 9.450 | 6 | 6 | 6 |
| D01 | 6 | 6.167 | 6 | 6 | 6 |
| P6_vector | 6 | 0.860 | 6 | 5 | 1 |
| P6_joint | 6 | 0.106 | 6 | 5 | 1 |
| P6_diagonal | 6 | 0.092 | 6 | 6 | 0 |
| trust_constr_probe | 6 | 2.960 | 4 | 3 | 0 |

[求解器](P340_Geometry_Quality.csv) · [几何](P340_Geometry_Quality.csv)
