# 历史重叠审计

冻结研究分支基于 `new-server-rebuild-20261210-v2` 的 `2d6997998dbd9abfc72d74a716874d48c7a516f9`。历史输出、原仓库和 R2 文件保留在原处。C2、B3、R2 及前两轮证据通过 [历史校验记录](environment/historical_seals.sha256)。仅从正式成果读取公开结论和身份排除信息。P146 Final 未打开，未用于任何步骤。

|方向|已有实际结果|本轮可度量增量|
|---|---|---|
|N13 / N14|N13 的 Stage 2 不同求解器可得到精修前匹配的结构，精修后有失败。N14-D 的 87 组成技术复核比 B3 快 11.42%，比解析 TRF 慢 7.20%，结构匹配 70/73。|对同一份精修前输入重复同机 CPU/GPU，保存原优化器、逐步坐标和力。以前的 87 组不作正式确认。|
|N18|真实 OAM-S，8 个已重建结构的力 31.96 → 4.42 ms。短程 FIRE 与冷动态入口都已有。|从真实 P96 精修入口起步，恢复每晶体 BFGS+晶胞自由度，计入退出、补入、长尾和回退，与 TorchSim 原生批处理同机对照。|
|N19|6 份 Stage 2 线性化，FP32 640/640 触发双精复算。B128 双精约 0.87 ms，保护路径约 1.80 ms。|真实多晶体解析残差和 Jacobian、多迭代有界优化、精度门控和 P96 末态检验。|
|N20 / P107|已有 SlotKV/B2 及合法掩码调度。N20 在 batch 16 的解码循环约降时 2.96%。|本轮固定生成器，评估真实 GPU 生成和 CPU 重建及 D4 之间的传递及固定时间预算。|
|P381–386 S01|75 批实际 P96 执行。S01 含阶段交接、工作量估计、软硬资源信用、老化和背压。GPU 分配未启用。暖态相对 B5 的合理唯一吞吐 −1.83%，95% CI −5.31% 至 +1.73%。|加上同机实时生成、代理、真实 D4 交付和截止前计数。普通 FIFO、背压、时分及 CUDA stream 属成熟工程手段。|
|P406 / P410|P406 Native/Hard 配对逐位轨迹与逐字节 CIF 51/51，已锁定合同。P410 固定资源是历史重放。|本轮固定预算从在线提交到 D4 输出时标直接计量。本轮数值、耗时结果使用开发口径。|
|B08/B18 和旧混合精度|单晶体精度切换或有限差分路径存在历史版本。|新增范围是跨真实 P96 输入批处理、原残差检查和可见的单晶体终止状态。|

本轮引用的是成熟实现的原论文、官方实现和数学背景。TorchSim 提供原生批状态与 in-flight API。Ceres 文档区分稠密 QR、正规方程以及低精度线性因子加残差迭代修正。ORCA 的 iteration-level continuous batching 说明 refill 的算法已有先例。[TorchSim 原论文](https://arxiv.org/abs/2508.06628) · [官方实现](https://github.com/TorchSim/torch-sim) · [NequIP 发行](https://zenodo.org/records/18775904) · [Ceres 求解器说明](https://ceres-solver.org/nnls_solving.html) · [Carson 与 Higham](https://doi.org/10.1137/17M1140819) · [ORCA OSDI 论文](https://www.usenix.org/conference/osdi22/presentation/yu)
