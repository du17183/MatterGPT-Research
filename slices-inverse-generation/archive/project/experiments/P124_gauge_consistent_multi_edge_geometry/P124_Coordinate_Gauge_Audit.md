# P124 坐标规约

**PASS。** 48 个 P6 上下文逐边与留存的原生弧向量一致。480 个 Cartesian 恒等性检查、240 个循环检查、144 个换基检查全部通过。Cartesian 最大误差 2.22e-14 Å，晶胞基变换下为 1.98e-14 Å，度量合同变换误差 9.09e-13 Å²。错误地配用树坐标和原标签的负控 48/48 被发现。Stage 1 额外与原生弧最大误差 1.93e-14 Å。

[Strategy 4 的字符电压和边方向](../../repositories/SLICES-v4.0.2/src/slices/core.py#L298) 把 -,o,+ 解释为 −1,0,+1。[Net](../../repositories/SLICES-v4.0.2/src/slices/tobascco_net.py#L346) 以带符号循环乘电压。[实存原生坐标](../../repositories/SLICES-v4.0.2/src/slices/core.py#L1359) 按生成树的弧累积。pymatgen 的 jimage 距离也逐边匹配。采用行向量 \(r=fH\)，\(d=(f_j+n-f_i)H\)。节点切换 \(f'_i=f_i+k_i\) 必须与 \(n'=n+k_i-k_j\) 一起变换，反向边交换端点并取负。自镜像  \(i=j\) 时节点规约抵消。闭环 \(\sum (k_i-k_j)=0\)，使用同一有向环则绕行逐项整数相等，改变树会改变循环基，因此比较该基产生的绕行子格 HNF。含自镜像与平行边的生成树、环基、绕行和原生弧对照已保存。4/48 个原图实际含自镜像，39/48 个含多边。反序树和固定随机树分别有 48/48、46/48 与原生树不同。

对行基 \(H'=UH\)，\(f'=fU^{-1}\)、\(n'=nU^{-1}\) 和 \(G'=UGU^T\)。检验了两种非正交整数变换与 \(\det U=-1\) 的置换，并施加 wrap 的节点切换。结论覆盖本轮语法、图及变换，超出此范围的未知全局坐标配准另作问题。

[节点与反边](P124_Gauge_Transform_Tests.csv) · [绕行](P124_Cycle_Invariant_Tests.csv) · [基变换](P124_Lattice_Basis_Tests.csv) · [逐边证据](data/gauge_records.jsonl.gz)。
