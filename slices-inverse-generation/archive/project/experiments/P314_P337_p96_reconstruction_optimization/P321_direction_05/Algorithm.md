# 差分槽批量张量化

对每个盒差分 stencil 使用前缀相同的度量 G，对 arcs B×E×3 计算一批 Gram；np.einsum、共享度量单点循环是对照。未替换 SciPy 整体接口。

实测入口 Stage2 repeated FD。主要终点 耗时临界和重构 valid。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
