# 三处主要耗时

完整 60 条请求，累计请求墙钟 302.929 秒。L-BFGS-B 46.50%，GFN-FF 目标 35.39%，NequIP 精修 13.54%，其它 4.58%。历史参照为 43.9%、38.5%、12.8%、4.8%。本轮在不同开发面板独立计时。L-BFGS-B 的既有工程优化不再重复。GFN 最大的未分解块是 vendor 原生初始化；NequIP 的主要受测子调用是联合模型，而精修阶段还包括 ASE BFGS 和重试。[P353 剖面](../P353_gfnff_target_build_profiling/P353_Bottleneck_Analysis.md) · [P354 剖面](../P354_nequip_refinement_profiling/P354_Bottleneck_Analysis.md)
