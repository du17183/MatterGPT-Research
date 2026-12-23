# P141 · 数据身份、单位与风险

| 来源 | 本轮角色 | 记录 | 约化组成组 |
| --- | --- | --- | --- |
| A | Validation | 2368 | 2161 |
| A | Train | 19508 | 17678 |
| A | Calibration | 2448 | 2220 |
| B | Validation | 2384 | 2168 |
| B | Train | 19625 | 17747 |
| B | Calibration | 2458 | 2227 |
| C | Train | 366 | 118 |
| C | Validation | 72 | 24 |
| C | Calibration | 35 | 12 |
| T01 | Train | 314 | 136 |
| T01 | Validation | 12 | 9 |
| T01 | Calibration | 28 | 16 |

P26-A 的 2,379 条中 2,379 条双属性有限且 CIF 内容 SHA 核验通过。逐 DFT task 与修正方法严格闭合为 0 条。主 A 采用 P81 单一认证 CDVAE-MP20 发布快照，逐原始 CIF SHA、material_id 和两属性字段比对。排除保护组成 198 条以及原有 source reject 146 条。不同标签口径保存在诊断表，未合并成同一训练属性量。B 逐结构用冻结 C2 重放到 EOS，由训练 corpus 的 canonical 真实序列构成。

C 第一版将 P26 历史监督留出组成也排除出 C，4,160 池无准入。保留原始空审计。经 [前置来源补充](../manifests/C_source_scope_addendum.md)，历史 MLE 代理候选按新组成角色划分并与本轮 P116 诊断、Discovery 和 Final 全部隔离。同池 E3 去重，优先选择一个来源池/组成，检查完整 C2 suffix、同 seed、同条件。冲突候选对 7,556，模糊 4,946，Pareto 4,643，进一步要求 P0 形成能方向支持和误差差。最终没有独立于 ALIGNN 的带隙评价器，因此只报告带隙代理。

Cohort B 即旧 P116 外部可准入、旧正式队列未生成的来源快照。Final 160 个不同组成，封存 SHA `dde19d5db91869621e65c806717d5724cb0d01f08fab7507c5ae7d8499fd8c3b`，无属性预测、未用于参数选择。用户不可见的外部预训练资产未提供完整成员清单，相关泛化断言限定为本轮训练组成与已审计的历史角色。

[来源 SHA](../manifests/corpus_source_sha.csv) · [组隔离](../manifests/disjointness_proof.json) · [P26-A 审计](../data/A_P26_snapshot_identity_audit.csv) · [C 候选审核](../data/C_preference_audit_v2.csv)。
