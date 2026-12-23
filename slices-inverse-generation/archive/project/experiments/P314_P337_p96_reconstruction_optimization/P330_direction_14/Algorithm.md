# 原参数签名严格跨请求去重

严格键为有序原子序、邻接张量、dtype/shape/字节和不变 vendor 配置；测试中配置单一，生产设计必须把参数摘要、源码和标志加入 key。历史 graph SHA 只负责挑选查询。

实测入口 GFN Native 36.11%。主要终点 新增可共享命中。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
