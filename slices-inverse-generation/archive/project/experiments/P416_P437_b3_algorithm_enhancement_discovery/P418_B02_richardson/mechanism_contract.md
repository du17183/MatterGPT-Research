# B02 计算机制

真实单边梯度误差为 O(h)。若同支路 D(a)=g+c a+O(a²)，用 (a D(b)−b D(a))/(a−b) 消去首阶项。a、b 是浮点坐标变化，默认目标步长 10⁻⁸ 与 5·10⁻⁹。两个步长均付费；近等价分母与舍入消减会放大误差。

证据入口 `P418_B02_richardson`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
