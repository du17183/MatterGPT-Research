# B11 计算机制

固定分区叶子按原项次计算，分区总和按固定叶子顺序合并。另一方式对原完整目标行做独立线程分片，保留每行原 FP64 左折叠，按原 index 形成输出。两者以 1、2、4 核测同一真实面板。

证据入口 `P427_B11_deterministic_parallel_reduction`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
