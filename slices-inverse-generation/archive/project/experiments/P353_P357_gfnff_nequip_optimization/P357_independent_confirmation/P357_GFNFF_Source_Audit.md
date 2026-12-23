# GFN-FF 真实目标构建

P96 验证周期商图后调用冻结的 P95 原生重建。get_inner_p_target 先生成 NBF 和中心单胞键索引。get_nbf_blist 按固定顺序遍历 27 个像和输入边，丢弃有限立方体外的边，去掉零邻接虚拟原子，按原槽序截断到 19 邻接。零平移、自镜像和多重边保留原序。真实几何半径和坐标从未传入 NBF。角关系来自 vendor 拓扑，P96 在导出后定向匹配中心键和两条共享中心的角边。键目标是缩放后的平衡键长平方，角目标是带方向符号的键长乘积乘角余弦。键与角刚度各自归一化。这里产出 Gram 目标与残差权重。GFN-FF 的单点能量和梯度在这条链上没有调用。 [P96](../source_snapshot/reconstruction_backend.py#L50) · [NBF](../source_snapshot/core.py#L934) · [目标组装](../source_snapshot/core.py#L1130)

ABI 输入是有序 20×N 邻居表、元素号、总荷 0 和参数路径。沿用 legacy86_overlay 原参数模式。from_nbf 检查类型、邻接槽度与索引，再按行打包。Fortran 构造确定性的临时坐标并调用正常初始化，随后 topology_sizes 和 topology_copy 导出，再释放计算器。物理 XYZ、晶胞改变而图、顺序、元素和参数保持时，这个输入态保持。改变有序图时需要新证据。 [Python ABI](../source_snapshot/calculator.py#L153) · [Fortran 补丁](../source_snapshot/0001-export-topology-api.patch#L821) · [库身份](../source_snapshot/portable_manifest.json)

一次性成本包括 Python import、ctypes 动态装载和 OS 页缓存预热。参数选择与原生拓扑初始化在每个进入目标阶段的请求各一次，共 45 条。strace 被宿主 ptrace 拒绝，文件实际打开次数不可核实。native allocator 的分配次数未由 ABI 暴露。显式导出四个数组，保留内存下界和 Python 分配探针。 [调用](../P353_gfnff_target_build_profiling/P353_Target_Build_Profile.csv) · [内存](../P353_gfnff_target_build_profiling/P353_Memory_Profile.csv) · [跟踪日志](../logs/native_open_trace.log)
