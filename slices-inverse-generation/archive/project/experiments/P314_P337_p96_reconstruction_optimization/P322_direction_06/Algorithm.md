# 优化器重复试探精确记忆

固定结构内以 FP64 参数字节键记忆目标值，安全范围含盒内输入、同一参数上下文；一个轨迹结束即清空。比较容量 32 的 LRU 和无界缓存，命中是主要量。

实测入口 Stage2 repeated FD。主要终点 真实 SciPy 重复点数。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
