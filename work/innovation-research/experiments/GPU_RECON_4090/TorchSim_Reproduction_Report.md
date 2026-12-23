# G04 TorchSim 复现

采用 Py3.12、TorchSim 0.7.0、NequIP 0.17.1 和 RTX 4090。真实 P96 精修前快照先由冻结预处理输出，再通过 ASE trajectory 跨 Python 版本，保留坐标、晶胞和元素。图审计复制完全同坐标的体系，当前选用试验中边数 1120、跨体系边数 0。首条官方 AlchemiOps 接口超过默认 80 个邻居时抛错，复验可扩充邻居缓冲区，cutoff 保持 4.5 Å。默认邻居路径的容量重试明细为 {'80': 134, '160': 0, '320': 0}。

对照同设备冻结 ASE，原 TorchSim 邻居路径在 8 个真实起点的最大力差 2.76e-05 eV/Å，邻居多重集合存在差别的个数为 0/8。这一对照优先于 TorchSim 内部 singleton/batch 一致性。

|力批量大小|GPU singleton resident P50 ms|GPU batch resident P50 ms|GPU batch 含 packing P50 ms|
|---:|---:|---:|---:|
|1|4.236|4.206|4.613|
|2|9.075|4.780|5.039|
|4|19.638|6.798|6.957|
|8|38.107|7.222|7.873|
|16|72.552|7.243|7.576|
|32|140.088|7.641|8.110|
|64|285.469|7.428|8.593|

内部批量与自身 GPU singleton 的最大绝对差分别为能量 3.12e-05 eV、力 6.47e-05 eV/Å、应力 2.26e-06 eV/Å³。原生 TorchSim FIRE 走自身晶胞更新与收敛检查，BFGS 对照走冻结 ASE 的 ExpCellFilter。较短力评估可以成立，完整优化仍以轨迹、回退和末态为准。

[TorchSim 原论文](https://arxiv.org/abs/2508.06628) · [力计时](Batch_Size_Benchmark.csv) · [真实起点核查](stage3_batch_refinement/ase-interface-probe/initial_ase_torchsim.csv) · [完整优化](Dynamic_Convergence_Batching_Report.md)
