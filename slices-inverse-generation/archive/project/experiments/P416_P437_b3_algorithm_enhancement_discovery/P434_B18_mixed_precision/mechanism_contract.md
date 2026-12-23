# B18 计算机制

只有 bitcast64(U)=bitcast64(fp64(fp32(U))) 时才允许低精度存储。Context 的原始矩阵在本原型仍保留权威副本，浮点目标消费前升回 FP64。非精确往返时 B3 回退继续占用原精度。

证据入口 `P434_B18_mixed_precision`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
