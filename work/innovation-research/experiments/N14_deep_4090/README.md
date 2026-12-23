# N14-DEEP

在独立实验目录开展的 MatterGPT/SLICES 求解控制研究。冻结 Git 起点为 new-server-rebuild-20261210-v2。上一轮证据、B3、C2 及 R2 的原位置保留。此目录的源码和历史基线复制品均有校验。

| 实验编号 | 范围 |
| --- | --- |
| P466 | 数据分组及真实 P96 捕获 |
| P467 | 解析残差、逐迭代日志及强基线 |
| P468–P475 | N14-A–H，包含三种子控制器 |
| P476 | N13 历史结构差异诊断 |
| P477 | N15 耦合和代价 |
| P478 | 组合开发、学习闭环与设备探测 |
| P479 | 事前锁定的新外部比较 |
| P480 | 固定八请求真实端到端系统 |

- [最终裁决](Final_Second_Innovation_Decision.md) · [研究总表](N14_Research_Total_Table.md)
- [源审计](N14_Source_Audit.md) · [机制设计](N14_A_H_Method_Design.md) · [开发强基线](N14_Strong_Baseline_Comparison.csv)
- [闭环结果](Learning_Controller_Closed_Loop_Report.md) · [反事实状态清单](Counterfactual_State_Manifest.csv)
- [固定外部合同](Independent_Confirmation_Protocol.md) · [外部结果](Independent_Confirmation_Results.csv)
- [系统复核](Full_Pipeline_Performance_Report.md) · [质量护栏](Geometry_Quality_Guard_Report.md)
- [GPU 台账](GPU_Resource_Ledger.csv) · [CPU 台账](CPU_Resource_Ledger.csv)

source 下保留冻结参照副本、真实算法、分析及实验脚本。同机复跑从已恢复的 CPU、GPU 和 ALIGNN 环境载入固定资产，正常输入来自 datasets 中的带哈希登记。本地 pickle 为同机 P96 捕获，快照身份和所需变量见反事实状态文件。外部比较同工作站同组成组内轮转、按请求计入失败、回退和 CPU。目录中的阶段性 CSV 是机器生成的数值证据。若有绝对路径，其路径仅定位本机进程收据和冻结源。打包不包含运行时缓存和未请求的基础模型复制品。

[校验清单](SHA256SUMS)
