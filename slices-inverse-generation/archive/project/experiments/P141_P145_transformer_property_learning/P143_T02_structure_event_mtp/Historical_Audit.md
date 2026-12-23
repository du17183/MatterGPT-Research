# 历史可比性核查

P53/P54 的关系预测着重当前片段的关系类别；P83 是固定距离 MTP；PRA 直接改变主端点读出；D407 是采样时惩罚。T02 将完整未来周期边用作训练标签，主头无结构新词表，训练后卸除辅助头。

| 历史阶段 | 任务 | 出处 | SHA256 |
| --- | --- | --- | --- |
| 19 | 合法集合辅助损失 | P19_legal_endpoint_loss/reports/P19_decision.md | cea964cddc2d9879bb742f2df45ad5b4541b8fe2a9a21ff85a8df950b9edbca8 |
| 29 | 等价视图、CFG | P29_serialization_cfg/reports/P29_decision.md | 2546a74429d4a116203e481bce4400dcad3d2595b220faac11ef99a3eef2c77c |
| 45 | MTP | P45_advanced_sequence_architecture/reports/P45_decision.md | a939aa5fe357ae6fff52f3c7c05e8a810297e8c00b253b79959562f23d45ca89 |
| 53 | 关系辅助 | P53_periodic_graph_relation_prediction/reports/P53_decision.md | 68a134a77e11ec1aa57988a4b7bbfecad42e2b07abf00e7d7accc38bb35a3461 |
| 54 | 增量关系 | P54_incremental_periodic_relation/reports/P54_decision.md | e450d52804f3e319deb7570a98e4cfdd015940bead2e369fc6604bf34d7359aa |
| 55 | K2 归因 | P55_constraint_triggered_mtp/reports/P55_decision.md | 9d189d1a4d0f555833f27a58ae11b41cfd5d32271c7eba33205f2d9d5e592d20 |
| 83 | 等算力 K2 | P83_k2_equal_budget_independent_validation/reports/P83_final_decision.md | 7f9bc3bbbb84b4ef69dc48418d6d980cd338ab53f8b99c32d2a31b15a133c523 |
| 88 | AdaMTP | P88_adamtp_structure_aware_mechanism/reports/P88_final_decision.md | c00a7a99ae93f8d11ccb47670c9eff45b62c6a7eec0a4948d60437fd3ea229de |
| 97 | PRA-K2 | P97_multitarget_pra_k2_validation/reports/P97_final_decision.md | 7705ea17fc08c68b320aaa179dd4e699e750cc933a834f808d7da1c2449d5a7c |
| 98 | PRA | P98_pra_algorithmic_novelty_audit/reports/P98_final_decision.md | 06dc8e6e667fd430d4ea22369209f265ffac36f0128fdb74b2ee2c64ef8d885e |
| 135 | D408/D409/D410 | P135_P140_d4_algorithm_enhancement/P135_GO_STOP_Decision.md | 09913a52ed5db9e0cb8aa2dfef99c750fd5516e910866bb1a3b13117ecbbb760 |

逐条判定、扫描关键字和范围见 [统一索引](../P141_data_and_condition_response/Historical_Experiment_Index.csv)。
