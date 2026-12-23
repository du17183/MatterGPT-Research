# P206–P210 下游分布感知组成生成

**P206 数据、P207 CPU 训练、P208 真实生成均已完成。DDCG 暂不放行。** P209 和正式 P210 留为 NOT_RUN。GPU 0.02455 小时。

- [数据与分组覆盖](reports/P206_Data_Coverage.md) · [逐请求清单](reports/P210_Dataset_Manifest.csv)
- [模型与训练](reports/P207_Model_Architecture.md) · [概率与消融](reports/P207_GO_STOP_Decision.md)
- [真实生成和多样性](reports/P208_Independent_Mechanism_Analysis.md) · [同计费预算](reports/P208_Equal_Budget_Comparison.csv)
- [裁决](reports/P210_GO_STOP_Decision.md) · [查新](reports/P210_Literature_Novelty_Audit.md) · [资源](reports/P210_Compute_Cost_Summary.md)
- [资产校验](SHA256SUMS)

模型权重与逐 Seed 的训练和选择记录位于 `models/history` 和 `models/union`。所有补样、共享拓扑、组合概率、失败和 CIF 送达路径位于本目录 `data`。冻结历史和 P146 Final 保持原状。

追加验收覆盖 1,024 个逻辑臂记录、245 个共享真实拓扑请求、所有候选索引和已存 CIF 哈希。P208 同计费预算为组件成本重放，固定候选预算结果来自真实生成。 [身份核验](data/verification210.json)
