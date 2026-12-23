# CPU Profile

84 份候选。状态 {'UNIQUE_CIF': 61, 'PARAMETERIZED_FAMILY': 12, 'INVALID_STRUCTURE': 7, 'NUMERIC_FAILURE': 3, 'CELL_COLLAPSE': 1}。有历史 CIF 的 61 份中，61 份复核逐位。同步多 CPU worker 的阶段总和为 429.431 s；非批次实际墙钟。CPU time/Wall Clock 同时测已入表，stage 子计时含 Python 自己的探针开销。NequIP 内部的 native 算子作为计算器总项。峰值 RSS 是进程高水位。

| 函数边界 | 调用 | 结构 | inclusive s | exclusive s | CPU s | P50 s | P95 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| p96_total | 84 | 84 | 429.43 | 1.6431 | 426.51 | 2.9949 | 16.767 |
| connected_to_structures | 65 | 65 | 414.43 | 0.28535 | 414 | 3.1267 | 17.179 |
| lbfgsb | 62 | 62 | 188.59 | 5.8254 | 188.56 | 0.96726 | 11.384 |
| objective | 271448 | 62 | 182.76 | 75.809 | 182.56 | 0.90444 | 11.058 |
| gfnff_target | 63 | 63 | 165.37 | 1.7908 | 165.22 | 1.8595 | 8.3418 |
| gfnff_helper | 63 | 63 | 155.21 | 0.062514 | 155.06 | 1.7423 | 8.0725 |
| gfnff_native_from_nbf | 63 | 63 | 155.06 | 155.06 | 154.95 | 1.7403 | 8.07 |
| tree_coordinates | 271572 | 62 | 107 | 107 | 106.76 | 0.47764 | 7.0707 |
| nequip_relax | 62 | 62 | 55.036 | 0.24428 | 54.799 | 0.88178 | 1.5967 |
| ase_optimizer | 62 | 62 | 49.9 | 22.744 | 49.761 | 0.8279 | 1.5433 |
| nequip_calculator | 3312 | 62 | 28.446 | 28.446 | 28.415 | 0.45235 | 0.88814 |
| legacy_integer_lattice | 207 | 77 | 11.061 | 11.061 | 11.055 | 0.10846 | 0.39291 |
| nbf_build | 63 | 63 | 8.3679 | 8.3679 | 8.3661 | 0.11284 | 0.25138 |
| p96_native_validate | 84 | 84 | 5.4614 | 0.3357 | 5.455 | 0.051241 | 0.16938 |
| legacy_native_validate | 65 | 65 | 4.34 | 0.065452 | 4.3387 | 0.048907 | 0.16079 |
| overlap_guard | 62 | 62 | 3.6022 | 3.6022 | 3.5561 | 0.011109 | 0.15026 |
| cif_serialize | 61 | 61 | 1.3151 | 1.3151 | 0.080809 | 0.015353 | 0.050004 |
| legacy_metric | 63 | 63 | 1.2551 | 1.2551 | 1.2521 | 0.016434 | 0.048021 |
| legacy_cycles | 207 | 77 | 1.1674 | 1.1674 | 1.1666 | 0.013274 | 0.036822 |
| legacy_cocycles | 205 | 77 | 0.82805 | 0.82805 | 0.82469 | 0.0068243 | 0.034481 |
| terminal_neighbor_guard | 61 | 61 | 0.6887 | 0.6887 | 0.68795 | 0.0099022 | 0.023525 |
| p96_parse_normalize | 84 | 84 | 0.61256 | 0.61256 | 0.61031 | 0.0072835 | 0.01097 |
| legacy_parse_normalize | 195 | 65 | 0.59045 | 0.59045 | 0.58997 | 0.0089283 | 0.013861 |
| p96_graph_construct_solve | 77 | 77 | 0.26642 | 0.26642 | 0.26604 | 0.0032138 | 0.0060283 |
| cif_parse | 61 | 61 | 0.25589 | 0.25589 | 0.22668 | 0.0042519 | 0.005362 |
| nbf_text_to_array | 63 | 63 | 0.087658 | 0.087658 | 0.087604 | 0.0013952 | 0.0020786 |
| slices_to_multigraph | 130 | 65 | 0.018443 | 0.018443 | 0.018326 | 0.00026442 | 0.00052901 |
| p96_observation_family | 12 | 12 | 0.0064204 | 0.0064204 | 0.0064058 | 0.00052825 | 0.00064931 |
| gfnff_list_export | 63 | 63 | 0.00024307 | 0.00024307 | 0.00019582 | 3.666e-06 | 5.0519e-06 |

[逐结构计时](../P314_p96_source_and_runtime_audit/P314_Stage_Timing.csv) · [端点](../P314_p96_source_and_runtime_audit/P314_Endpoint_Profile.csv) · [内存](../P314_p96_source_and_runtime_audit/P314_Memory_Profile.csv) · [失败](../P314_p96_source_and_runtime_audit/P314_Failure_Profile.csv)。

# GPU Profile

【已直接核查】CPU 合同实际使用冻结 NequIP-S CPU TorchScript 资产。CUDA 可见性为空。GPU kernel、H2D/D2H 与 Nsight 未适用。本轮 GPU 0。

原始逐阶段、端点、内存和失败表位于 [P314](../P314_p96_source_and_runtime_audit/)。
