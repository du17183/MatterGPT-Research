# 无文本拓扑入参

参数名、元素原子序和 20×N 邻接固定，直接传 int32 contiguous 缓冲到 frozen C 初始化入口。使用相同 vendor 和全量返回。

实测入口 GFN-FF helper。主要终点 输入逐位与解析耗时。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
