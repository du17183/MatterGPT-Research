# B03 计算机制

以 q_i=|F(x+h_i e_i)−F(x)|/ulp(F(x)) 作局部信号强弱记录。单个 FG 最多复算最低 q 四分之一索引且 q<128，采用 32h。ulp 只刻画结果表达分辨率，无法约束中间目标链的累计舍入。

证据入口 `P419_B03_cancellation_aware`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
