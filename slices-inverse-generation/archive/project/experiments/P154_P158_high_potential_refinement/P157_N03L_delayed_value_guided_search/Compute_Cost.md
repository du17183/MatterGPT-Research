# 成本

GPU 持卡 0.02354 GPU·h。两臂模型阶段批调用、缓存字节和墙钟见 Generation_Compute.csv。两臂混合实际 CIF CPU 重建 142.94s，P0 62.39s，ALIGNN 40.32s，同阶段并行，后续指标 11.29s。没有按臂隔离重建，故不声称端到端实测增速。
