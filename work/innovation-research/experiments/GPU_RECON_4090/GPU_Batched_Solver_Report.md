# G07 有界 GPU 批量 LM

构建每条晶体独立的投影梯度、活跃边界、阻尼、步长半径和独立停止。候选点按边界投影，用真实残差重新计算下降比。实现 Cholesky、QR、SVD，正规方程异常时走阻尼增广矩阵 SVD。此批中冻结 B3 属完整 P96 静态基线，解析 TRF 是独立的 CPU 强对照。另测 GPU singleton 与周期活跃行压缩。GPU 求解时间含迭代调度与同步，pack 另列。Stage 2 的跨目标在线补批、实际 CPU/GPU 分阶段接续为 NOT_RUN。

最大求解子批 24，CPU 解析 TRF 单路中位 0.389 s、四路 0.493 s。FP64 基准 GPU 0.082 s，内部停止 12/24，相较独立 TRF 终点目标劣于相对 10⁻⁶ 的有 3 例。迭代上限同时生效，不把达到预算当作收敛。检测到的线性回退事件 0。9 份起点 Jacobian 在 10⁻¹² 相对阈值下表现秩亏，样本数 64。

实际 P96 末态审计 16 条，GPU 参数通过身份、边界和停止护栏后送入冻结后半程 12 条，双向末态不匹配或无可交付 CIF 的有 1 条。其余使用原 B3，保留回退回执。离线移交用来验证质量，所测时延不代表在线加速。已完成 12 组成对冻结代理，联合命中 B3 1 条，GPU 参数路径 1 条。

[原生目标及停止](stage4_gpu_solver/full/solver_gpu.csv) · [CPU TRF](stage4_gpu_solver/full/solver_cpu.csv) · [耗时](stage4_gpu_solver/full/solver_timings.csv) · [P96 端点配对](stage4_gpu_solver/endpoints/endpoint_comparison.csv) · [代理配对](stage4_gpu_solver/endpoints-proxies/paired_proxies.csv)
