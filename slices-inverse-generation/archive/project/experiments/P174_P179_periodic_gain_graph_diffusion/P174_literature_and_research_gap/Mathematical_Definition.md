# 数学定义

把 lift 的顶点写作 (u,m)，m∈ℤ³。原生边 (u,v,t) 表示 (u,m) 到 (v,m+t)。反向是 (v,u,−t)。与 P124 相同，采用行向量 f、H，实际边向量为 (f_v+t−f_u)H。把位点改为 f'_i=f_i+φ_i，令 t'=t+φ_u−φ_v，两偏移抵消。图上相应的 lift 同构为 (u,m)→(u,m−φ_u)。沿带方向闭环的 φ 项逐项相消，因此保留非零绕行。保持 H' = UH 时，在行向量约定 n' = nU⁻¹。列向量记法可将变换方向通过重新定义 U 对齐，不能照搬到原生行向量。GL 与顶点切换不同，也未允许超胞索引改变。

对同一有向基比较整数环向量，换树后比较其列 HNF 子格。SNF 给出不变因子。合并和每分量有各自的整数周期秩，普通环空间维数 E−V+c 不同于增益的秩。具有相同 SNF 的合成非同构例已登记。

数据语义有两层。Strategy 4 对逆向非自环交换端点并取负，把相同 (u,v,t) 归并。自镜像 u=v 时不合并 +t/-t。保留原始 SLICES 文本、tuple 原序、原生有符号的唯一记录。物理 E2 视图才把无向自镜像对视为同一 lift 关系，不能把折叠视图直接交给原生后端。零环、±自镜像及真正不同图像的平行边不混在一个类别中。

[SLICES 源码 298–332, 471–558](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/core.py) · [P124_Coordinate_Gauge_Audit.md](@PROJECT_ROOT@/experiments/P124_gauge_consistent_multi_edge_geometry/P124_Coordinate_Gauge_Audit.md)
