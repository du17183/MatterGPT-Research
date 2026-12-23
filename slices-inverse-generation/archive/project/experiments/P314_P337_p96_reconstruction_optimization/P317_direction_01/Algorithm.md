# 保序根路径共享

对于树根 r，p[r]=0。按拓扑序对非根边 (u,v,e,s) 使用 p[v]=fl(p[u]±arc[e])。原生每条根路径相同左结合，沿深度归纳得到相同 FP64；重复前缀从多条路缩减到 O(n) 次加减。首个实际坐标探针逐位检查，未知拓扑退回。

实测入口 Stage2 tree 24.92%。主要终点 位级坐标与完整P96。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
