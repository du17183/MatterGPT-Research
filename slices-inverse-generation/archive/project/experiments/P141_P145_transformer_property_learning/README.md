# P141–P145 · MatterGPT 属性条件学习

2026-12-02 完成。T01、T02、T03 均 STOP。15 个真实训练臂加 2 个冻结对照，在同 12 个目标上各生成 96 条，合计 1,632 条 Pilot 请求。另完成 576 条原生双属性条件诊断和单属性当前系统的对照请求。GPU 实际为 compute-2 GPU0，0.13482 GPU·h，项目 CUDA 上下文已释放。

| 方向 | 主要配对结果 | 裁决 |
| --- | --- | --- |
| T01 连续属性排序 | 未筛联合命中相对普通条件对比 +4.17pp，95% CI [−2.08, 11.46]。D4 后相对当前系统 −8.33pp | STOP |
| T02 结构事件 MTP | 未筛合格唯一率相对 K2 +3.12pp，95% CI [−8.33, 14.58]。D4 后相对当前系统持平 | STOP |
| T03 连续属性加权偏好 | 未筛联合命中相对标准 DPO +1.04pp，95% CI [−4.17, 8.33]。D4 后相对当前系统 −11.11pp | STOP |

单训练 Seed、12 目标只支持筛选。Final 的 160 个新确认目标保持封存。代理属性与物理结论分开，新增 DFT 为 0。冻结 A1/C2 与既有模型保留；原生 D4 继续作为质量约束的系统模块。

- [总结果](P145_All_3_Directions_Results.md) · [最终裁决和 12 问](P145_GO_STOP_Decision.md)
- [真实双条件响应](P141_data_and_condition_response/P141_Condition_Response_Results.md) · [数据身份](P141_data_and_condition_response/P141_Data_Audit.md)
- [全部 arm 指标](data/gpu_discovery/all_arm_summary.csv) · [分组配对统计](data/gpu_discovery/all_paired_metrics.csv)
- [训练和推理成本](P145_Compute_Cost_Summary.md) · [最终核验](manifests/delivery_receipt.json)
- [T01](P142_T01_counterfactual_property_ranking/GO_STOP_Decision.md) · [T02](P143_T02_structure_event_mtp/GO_STOP_Decision.md) · [T03](P144_T03_property_preference_optimization/GO_STOP_Decision.md)

保留工程恢复记录。首次 P141 条件诊断将局部变量错传给晶系输入，修复重跑已核对首位置 logits 和输入身份。C 的第一轮来源保护太宽，空结果封存，后续来源补充在训练前锁定。历史索引转义错误和次级偏好比较列名冲突均仅在报告阶段修复，未重跑模型。输入与输出的可审计 SHA 见清单。
