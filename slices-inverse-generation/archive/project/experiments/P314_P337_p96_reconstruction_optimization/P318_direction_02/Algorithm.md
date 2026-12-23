# 稀疏目标保序累加

保持 Gram 槽和原角、键索引顺序。对角项含固定 r 下限和 12 次幂，非对角项为加权平方误差。C 只保顺序，libm pow 和 NumPy 标量计算仍可能不同。

实测入口 Stage2 objective。主要终点 目标位级与耗时。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
