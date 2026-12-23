# N19 增量验证与 CIF 重建流水线

P10 已测试按精确输入复用。P96 具有按完整有序 SLICES 和重建种子的受守卫入口。P107–P109 已优化推理调度。这里新增的是整数环约束增量查询与冷重建实测归因。

[reconstruction_backend.py](@PROJECT_ROOT@/experiments/P96_component_aware_backend_repair/src/reconstruction_backend.py)、[P159S_End_to_End_Timing.csv](@PROJECT_ROOT@/experiments/P159_supplementary_validation/P159S_End_to_End_Timing.csv)
