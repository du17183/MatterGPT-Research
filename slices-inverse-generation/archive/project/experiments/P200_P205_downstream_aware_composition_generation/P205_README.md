# P200–P205 下游成功率感知组成生成

**INCONCLUSIVE，DCSG 暂不进入论文第二创新点。** P200 原队列复放和 32 新目标交叉完成，P201 的两层属性响应与置乱完成。P202–P204 按最初门槛留为 NOT_RUN。训练 Seed 19501 保持冻结。本轮 GPU 0.08940 小时。

- [工程复放与新目标](P205_final_decision/P205_P197_Reproduction.md)
- [组成与拓扑交叉归因](P205_final_decision/P205_Source_of_Gain_Analysis.md) · [RAW/D2/D4 总表](P205_final_decision/P205_Composition_Topology_Factorial.csv)
- [自由组成条件响应](P205_final_decision/P205_Property_Response_Analysis.md) · [完整生成及评价](P205_final_decision/P205_Property_Hit_Results.csv)
- [最终判定](P205_final_decision/P205_GO_STOP_Decision.md) · [计算账本](P205_final_decision/P205_Compute_Cost_Summary.md)
- [查新](P205_final_decision/P205_Literature_Novelty_Audit.md) · [选做的正式验证设计](P205_final_decision/P205_Optional_Formal_Confirmation_Protocol.md)
- [全部组成概率和拓扑](data/) · [执行锁](data/prereg.md) · [验收证据](data/input_verification.json) · [SHA256 清单](SHA256SUMS)

每条组成和拓扑请求、CIF/代理输出和失败日志存放在 `data/p200_factorial` 与 `data/p201_response`。历史模型权重在原目录，`data/frozen_parent.json` 锁定资产身份。

验收包含 P197 复放的重建 seed 和条件核对、两个交叉源的拓扑输入一致性、全部提议概率向量归一、CIF 与结构哈希、全部请求分母及失败状态汇总。 [输入验收](data/input_verification.json) · [端点验收](data/endpoint_verification.json) · [失败状态](P205_final_decision/P205_Structural_Status_Counts.csv)
