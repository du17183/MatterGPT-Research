# P268–P290 第二创新点专项探索

**最终裁决 SECOND_CONTRIBUTION_NOT_FOUND。** 20 项完成了 CPU 或历史证据先导，或记录了明确的 GPU 阻断。7 STOP、6 INCONCLUSIVE、6 BUDGET_LIMITED、1 DATA_BLOCKED，全轮 GPU·h 为 0。C2 第一创新点，D4 系统模块。

- P268 定位了 288 条真实请求与 41,385 个状态。历史 B2 推理 −19.3%，完整合理唯一吞吐 +3.86%。
- I04 使用真实冻结模型补做 12 次 CPU 请求。witness 3/4 合理、0/4 联合代理命中; random_edit 2/4 合理、0/4 联合代理命中; full_resample 4/4 合理、1/4 联合代理命中。完整重抽成本不同。初次重建因 task 元数据缺失失败，记录保留；仅补字段后完成同一批 tokens 的重建。
- I14 CPU 约束段下降 29.51%，未达 30% 门槛。I16 等 6000 token 时相对 UCB 仅 +0.52 pp，95% CI [−0.87, +2.34] pp。
- I18 留出优于随机，固定四维交叉模板同样有效。确认性留出和同留出上的敏感性分列，未发现真实新增缺陷。
- 资源状态。北京时间 10:08 复核两台主机的 16 张 H20 均有占用。本轮 sm_90 离线编译、真实 CPU 轨迹、CIF 与代理记录可复查。P146 Final 160 保持封存。

| 交付 | 文件 |
| --- | --- |
| 决策和论文 | [决策](P290_GO_STOP_Decision.md) · [排名](P290_Second_Contribution_Ranking.md) · [论文建议](P290_Thesis_Recommendation.md) · [声明矩阵](P290_Claim_Evidence_Matrix.md) |
| 20 项结果 | [总表](P290_20_Directions_Comparison.csv) · [报告](P290_20_Directions_Results.md) · [生成](P290_Generation_Results.csv) · [运行](P290_GPU_Runtime_Results.csv) · [可靠性](P290_Reliability_Results.csv) |
| 协议和强基线 | [冻结 P268 系统](P290_System_Baseline.md) · [算法](P290_Algorithm_Definitions.md) · [相关工作](P290_Literature_Novelty_Audit.md) · [预注册](../manifests/prereg.md) |
| 独立确认 | [优先核查](../P289_strong_baseline_confirmation/P289_Top5_Comparison.csv) · [配对区间](P290_Paired_Effects.csv) · [P289 摘要](P290_Independent_Confirmation.csv) · [P289 全报告](../P289_strong_baseline_confirmation/P289_GO_STOP_Decision.md) |
| 资源和复核 | [成本](P290_Compute_Cost_Summary.md) · [SHA256SUMS](SHA256SUMS) · [哈希复核报告](P290_Integrity_Check.json) |
| 后续未执行 | [候选登记](P290_Next_20_Directions_Registry.csv) |

原始轨迹、CPU 计时、间接文献核对和 H20 物理执行各有证据边界。预注册合同及附件哈希在 manifests/，代码及统计在 src/，命令和资源在 logs/。
