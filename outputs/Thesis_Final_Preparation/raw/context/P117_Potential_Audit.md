# P117 独立 MLIP

原始 MatterSim 5M 权重 e3df9fa708725e3d453140646c7d1838324b347a3d1214cf1440522146f872b5。本地文件 @EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_mattersim_p13/models/mattersim_5m/mattersim-v1.0.0-5M.pth。运行包 1.2.3、原权重 v1.0.0、FP32 CPU、无 TF32。固定 Git 提交 e59b088ee621cafe0df1b399a27299f3e9092ede 的官方模型与 MIT 许可。MatterSim 作者报告训练与验证覆盖广泛温压下的第一性原理构型（报道范围 0–5000 K、压力最高 1000 GPa），当前代码接收原子序数到 Z=94，对罕见组合、相变、磁序和动力学稳定性没有本队列认证。原 D4 用 NequIP-OAM-L 门/评分（权重 d5471e528161b67b74391917e190aefcac87b4dc8650eb7b2af4ec56aa6bd04e）及 ALIGNN 报告属性；MatterSim 权重和拟合模型独立，公开来源的数据可能重叠，统计或物理完全独立性无法认证。结果只覆盖抽样中的结构和本次弛豫设置。

加载沿用 P13 已核验唯一缺失的确定性系数缓冲 `sbf.coef`，全部可训练参数经过校验。 [加载日志](logs/) · [历史加载证据](@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_mattersim_p13/audit/model_audit.md) · [作者一手方法与训练范围](https://arxiv.org/abs/2405.04967) · [固定模型卡](https://github.com/microsoft/mattersim/blob/e59b088ee621cafe0df1b399a27299f3e9092ede/MODEL_CARD.md)。
