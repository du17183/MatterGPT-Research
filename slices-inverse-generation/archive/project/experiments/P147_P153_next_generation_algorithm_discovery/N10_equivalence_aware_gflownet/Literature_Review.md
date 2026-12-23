# 周期图等价终点 GFlowNet原始文献

核查时间 2026-12-02（中国标准时间）。作者实现页面与无法核实的代码单独标注。

- **GFlowNet Foundations**，Yoshua Bengio 等，2023，JMLR，22-0364。多路径有向无环图的流量与终点奖励比例。每个终点奖励一次即可，路径数倒数在本试验恰导致偏差。 [论文](https://jmlr.org/papers/v24/22-0364.html) · [代码](https://github.com/milaforscience/gflownet)
- **Crystal-GFN: sampling crystals with desirable properties and constraints**，Alex Hernandez-Garcia 等，2023-10，arXiv 版本，arXiv:2310.04925。依据性质和硬约束生成晶体，流网络采样。直接晶体先例；本轮仅测试周期图等价终点有限图。 [论文](https://arxiv.org/abs/2310.04925) · [代码](https://github.com/milaforscience/gflownet)
- **Efficient Symmetry-Aware Materials Generation via Hierarchical Generative Flow Networks**，Tri Minh Nguyen 等，2024-11，arXiv 版本，arXiv:2411.04323。SHAFT 的按空间群、晶胞参数、原子分层流模型。对称规范和条件 GFN 已有，实际 SLICES 可逆编辑态仍缺证据。 [论文](https://arxiv.org/abs/2411.04323) · 官方代码未核实
