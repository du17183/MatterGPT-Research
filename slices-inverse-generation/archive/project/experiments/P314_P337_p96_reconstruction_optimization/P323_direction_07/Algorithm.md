# 度量种类缓存

按初始度量 identity、lattice_type 和改变度量的前 d 个参数编译可缓存键。相同 cocycle stencil 的最强已知基线直接复用固定 G，不涉及全局状态。

实测入口 Stage2 repeated FD。主要终点 fixed stencil缓存效率。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
