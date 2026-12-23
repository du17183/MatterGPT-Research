# MatterGPT / SLICES 第二创新点研究

独立分支为 research/innovation-discovery-4090，起点为 new-server-rebuild-20261210-v2。研究编号 P446–P465，方法编号 N01–N20。代码、锁定文件、日志、逐臂和逐组成计时、外部队列准入和代理差值随报告保留。当前裁决 RETAIN_B3。

- [最终裁决](Final_Second_Innovation_Decision.md)
- [20 项结果与裁决](N01_N20_Research_Table.md)
- [Top 5 开发比较](Top5_Development_Report.md) · [Top 2 外部确认](Top2_Independent_Confirmation.md)
- [历史目录](Historical_Innovation_Inventory.csv) · [历史核查](Historical_Audit_Report.md) · [文献与实现](Literature_and_Implementation_Matrix.csv)
- [RTX 4090 基线](RTX4090_Baseline_Profile.md) · [阶段时间](RTX4090_Stage_Breakdown.csv) · [GPU 台账](GPU_Resource_Ledger.csv) · [CPU 台账](CPU_Resource_Ledger.csv)
- [数据来源](Data_Provenance_Manifest.csv) · [重叠清单](Data_Split_Overlap_Audit.csv)

冻结 CPU、GPU 和 ALIGNN 虚拟环境仍由原恢复仓库提供。新分支附加历史评估入口需要的原 chemPotMP.json 和两个本地编译产物，路径映射与校验位于 environment。TorchSim 使用独立 Python 3.12 环境和官方 OAM-S 0.1 包，接口适配限于周期标记形状和连续数组布局。候选源码在 methods 与 scripts。重算前可核对输入和结束状态，再运行分析脚本。

本机绝对路径及临时缓存不作为可移植资产。归档包含研究产物和复现实验源，依赖、原始冻结资产和模型加载器由同机恢复路径提供。外部队列中的历史匿名商图族筛查忽略周期标签以从严排重，项目 CIF 另做匿名 StructureMatcher。可取得的 Alex 子集缺行到 CIF 索引，仅核查了组成。超出这些资产的历史结构族范围缺独立证据。

按 [SHA256SUMS](SHA256SUMS) 核对报告和工作证据。各方法也提供独立校验。GPU 预留时间按子进程计，CPU 核秒使用 GNU time 的 user 和 sys 汇总。
