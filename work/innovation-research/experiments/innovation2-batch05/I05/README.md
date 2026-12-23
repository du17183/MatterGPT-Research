## Batch05-I05　置换块矩阵 Monarch Channel Mixer

领域为混合模块。Fu 等（2023）[Monarch Mixer: A Simple Sub-Quadratic GEMM-Based Architecture](https://arxiv.org/pdf/2310.12109)

假设　低成本连接远隔通道。

实现　16 个 32 维块后对每一列使用不同的 16 维混合。

计算　H′[d,j]=Σc,i H[c,i]A[c,i,j]B[j,c,d]。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B03 Kronecker 在组间共享因子，此处随组及列改变，仅迁移通道因子。

风险　小矩阵访存开销可抵消节省。

实测　生成初筛 STOP。验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I05/test.py 或 python -B I05/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
