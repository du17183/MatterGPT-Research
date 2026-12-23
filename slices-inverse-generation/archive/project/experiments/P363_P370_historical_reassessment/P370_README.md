# P363–P370 历史成果再挖掘

**结论为 CONDITIONAL GO。保序 FP64 批量差分获得独立工程确认。新增算法候选还没有同时满足第二创新点六项资格。**

| 阶段 | 交付和实际进度 |
|---|---|
| P363 | 161 个历史目录、7,582 个文件的只读索引。966 条状态提及系统归档，13 条重点机制逐项回看，并从 5 个多方向登记表逐条提取了 100 个命名方向。缺少完整证据的 STOP 条目仍需逐项复审。 |
| P364 | 目录增量地图、关键机制与公平基线登记。以是否可证实新增贡献作为重开标准。 |
| P365 | A 的六臂 CPU 实测，B 的五臂 P96，C 的真实反例与重建，D 的冻结端点回放和新 CPU 推理，E 的同池重算与真实在线 Beam 烟测。 |
| P366 | 深推 B 和 C。另验证 B 的定长内存约束分块。C 已进行原生终态与 P96 个案确认，四例不足以扩算。 |
| P367 | B 完整 64 结构 × 5 臂，另在同一批结构做 64 × 2 臂的 B11 对照。对 A、C、D、E 的欠缺部署、独立或预算证据标记未运行。 |
| P368–P370 | 相关工作、六项资格矩阵、结果和论文定位一并归档。 |

## 最重要的结果

- **B 有序 FP64。** 相对 D01 的完整 P96 时间降低 **7.51%**（配对 95% CI **1.76%–12.57%**），Stage 2 优化对降时 **39.49%**（**25.80%–47.80%**）。64/64 终态、CIF 及优化器收据身份一致，49/49 写出的 CIF 字节一致。作为进一步探索的 B11 把最大**估计工作数组**从 7.37 MB 降到 0.523 MB，完整墙钟降时 **+0.05%［−9.47%，+8.68%］**，未过 5% 非劣护栏。
- **A C2 热路径。** 复现 26,299 前缀与 591,918 个合法后继，另有 17,893 个结构变换前缀和 1,408 个规约夹具前缀，通过原状态和逐事件保留检查。组合相对单 SIMD 在两套轨迹分别表现为 −11.30%、−13.97% 的降时。部署端到端吞吐未测。
- **C 反例回退。** 新子句排序、固定最后位置、随机局部分别在同 4 个旧失败上得到 **3、2、1** 个合理 CIF。三组采用相同原生调用上限，但排名预处理及模型转移成本没有齐备，不能推断在等端到端费用下胜过重抽。
- **D/E。** D 完成两套冻结权重的 16 条 CPU 生成，16/16 EOS。旧端点上按规模分流没有显示相对 E1C 的质量恢复，未启动训练。E 新测在线 Beam、Pareto Beam 和独立采样。两组 Pareto 与 Beam 结果相同。已见 P115 池 Pareto/D4/Oracle 的合格 E3 仍为 **430/439/440**。

新增计算在 compute-1 CPU，GPU **0 GPU·h**。可见性检查后没有持卡或启动任何 CUDA 作业。P96 各新试验的请求进程 CPU 时间约 **2,039 秒**，该值不含冷启动、台账与其他 CPU 回放，见资源账本。未改 MatterGPT 权重、C2、P96、冻结历史，也未打开 P146 Final。当前代码只执行了本目录范围内的 CPU 原型及实验。

## 索引

- [P363 范围与限制](P363_Coverage.md) · [证据台账](P370_Historical_Evidence_Ledger.csv) · [STOP 重判](P370_Historical_Stop_Reassessment.csv)
- [增量地图](P364_Incremental_Map.csv) · [重新审查方向](P370_Reopened_Directions.csv)
- [A 状态执行](P370_C2_Runtime_Results.csv) · [B 全部数值回执](P370_Ordered_FD_Results.csv) · [B11 开发工作数组](P366_FD_Tiling_Development.csv)
- [C 回退](P370_Backtracking_Results.csv) · [D 事件 Tokenizer](P370_Tokenizer_Results.csv) · [E 候选选择](P370_Pareto_Search_Results.csv) · [E 实机在线 Beam](P365_Online_Search_Smoke.csv) · [C/E 实际 P96 CIF](P365_Actual_Geometry_Pilots.csv)
- [配对结果](P370_Paired_Effects.csv) · [独立确认](P370_Independent_Confirmation.csv) · [逐结构等价](P367_FD_Strict_Equivalence.csv) · [计算账本](P370_Compute_Ledger.csv)
- [相关工作](P370_Literature_Novelty_Audit.md) · [论断证据](P370_Claim_Evidence_Matrix.md) · [五线排序](P370_Top5_Ranking.md) · [第二贡献排序](P370_Second_Contribution_Ranking.md)
- [论文建议](P370_Thesis_Recommendation.md) · [最终裁决](P370_GO_STOP_Decision.md) · [备选登记](P370_Next_20_Directions_Registry.csv)
- [执行合同](manifests/protocol.md) · [用户原文](manifests/user_protocol.md) · [SHA256SUMS](SHA256SUMS)
