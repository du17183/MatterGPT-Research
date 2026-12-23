# B17 计算机制

仅编译 B16 的 FP64 度量构造，保持顺序、编译禁止 FMA 合并及 fast-math，其他任意行照用 B3。编译、加载、单点首轮与热迭代分列。

证据入口 `P433_B17_jit_aot`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
