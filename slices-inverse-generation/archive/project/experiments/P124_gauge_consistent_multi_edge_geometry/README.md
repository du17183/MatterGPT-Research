# P124 Gauge-Consistent Periodic Multi-Edge Geometry Audit

2026-12-02。独立 CPU 研究目录。建模训练、完整新弛豫、DFT 和 GPU·h 均为 0。先完成坐标规约，再复验 I01 的边聚合和条件可逆性，最后在同原生起点上比较真实旧目标的求解与辅助诊断。

- [最终裁决](P124_GO_STOP_Decision.md)
- [规约与循环](P124_Coordinate_Gauge_Audit.md) · [碰撞复现](P124_Counterexample_Reproduction.md) · [表示可逆性](P124_Representation_Information_Audit.md)
- [固定与联合辨识](P124_Cell_Identifiability.md) · [原生与简化目标](P124_Objective_Consistency.md) · [逐案与失败](P124_GFN_FF_Failure_Analysis.md)
- [数值比较和共同单点](P124_Geometry_Mechanism_Results.md) · [文献](P124_Literature_Novelty_Audit.md) · [草案](P124_Optional_I02B_Protocol.md)
- [用户原协议](manifests/user_protocol.md) · [运行前合同](manifests/prereg.md) · [SHA256](SHA256SUMS)

## 复现顺序

用现有项目 Python 和冻结历史资产。按照 src/run_stage.sh 依次运行 A 阶段 gauge124.py，B 阶段 representation124.py，C 阶段 ident124.py，DE 阶段 mechanism124.py，physical 阶段 physical124.py，最后 finish124.py 和 check124.py。每段的 stdout、CPU 时间及进程峰值 RSS 写新目录 logs。单点调用是显式 CPU 的本地已编译 OAM-L 权重，全臂相同。研究代码对 P123 与 I01 只执行读入。NequIP 单点和图算子彼此独立。
