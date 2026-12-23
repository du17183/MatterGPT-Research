# 差分弧列秩一更新

以 V=A B、B 的单元素扰动 ΔB 为输入，更新 V[:,c]+=A[:,j]Δ。该恒等式在实数成立，浮点直接重乘和局部加法可能不同。测目标与 1e−8 差分。

实测入口 Stage2 objective。主要终点 梯度有误差和算术量。

[冻结注册](../P316_twenty_new_directions/P316_20_Directions_Registry.csv)
