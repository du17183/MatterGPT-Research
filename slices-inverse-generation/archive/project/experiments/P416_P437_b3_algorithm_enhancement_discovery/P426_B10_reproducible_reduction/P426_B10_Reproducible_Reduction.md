# P426_B10 · Order-independent FP64 reduction

Use exact integer superaccumulation as partition-invariant reference; compare fsum and left fold.

真正的项来自冻结 P96 的几何和分支。项物化与原目标值分别记账，原生目标重算只用于外部参照。超累加器用于对照算术，未改写 B3。

冻结接口为 Replace reduction only in a separate mode。风险为 Correct rounding differs from sequential left fold。历史对照 `P401_P406_ordered_fp64_algorithm_refinement/P401_source_mechanism_audit/P401_Reduction_Order_Analysis.md`。文献 `ReproBLAS` 解析见 P416 统一文献表。
