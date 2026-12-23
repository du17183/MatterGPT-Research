# 研究更新与复现范围

本次同步保留原公开档案里的 P115 及以前证据，补充可公开的后续实现、研究配置、结果和论文材料。实验决策按原始阶段保留。

## 主要实验

[P116 外部固定目标验证](../archive/project/experiments/P116_independent_target_generalization/reports/P116_GO_STOP_Decision.md)

- [P371–P375 历史与 MTP 复审](../archive/project/experiments/P371_P375_historical_mtp_reassessment/P375_GO_STOP_Decision.md)
- [P376–P380 M01 两步边缘监督](../archive/project/experiments/P376_P380_m01_two_step_marginal_supervision/P380_GO_STOP_Decision.md)
- [P381–P386 S01 异构调度](../archive/project/experiments/P381_P386_workload_aware_heterogeneous_scheduling/P386_GO_STOP_Decision.md)
- [P387–P395 B/C/D4 组合](../archive/project/experiments/P387_P395_algorithm_combination_discovery/P395_GO_STOP_Decision.md)
- [P396–P400 第二创新点验证](../archive/project/experiments/P396_P400_final_second_contribution_validation/P400_GO_STOP_Decision.md)
- [P401–P406 保序 FP64 独立确认](../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_README.md)

MTP、M01、S01 和多模块组合是各自条件下的历史探索。B3 的两套预算协议分别报告，D4 是质量过滤和 MaxMin 候选选择模块，D01 是共享的保序根路径工程实现。P116 是固定外部分层内的合理 CIF 和性质代理证据。P405 衡量冻结 CPU 后端的求解轨迹、最终几何和运行成本。

## 代码与资产合同

- MatterGPT 和 SLICES 使用固定上游版本，版本号及许可见 [上游索引](../manifests/UPSTREAMS.csv)。P96 重建后端和 D01/B 的实现留存于原实验路径。
- B3 实测 Python 3.10.12、NumPy 2.2.6、SciPy 1.15.3、ASE 3.29.0 和 NequIP 0.17.1，冻结 SLICES v4.0.2 与 P96，约束 CPU FP64，并在同 NUMA 的物理核运行单线程 worker。模型、运行时缓存、数据权利未闭合的权重和完整端点仍由原项目或上游提供。
- 可运行已有通用的 [P115 CPU replay](reproducibility.md)。B3 的局部预算验证可在相应依赖或标准库下检查；整套 P96 性能复跑需要恢复记录列出的冻结输入、运行库、CPU 势和主机合同。公开路径占位符需指向自己的本地资源。首选核对相对路径、原资产 SHA 和按文件记录的版本。
- 原始 SHA 文件用于原实验和资产；公共副本的校验以 [GitHub 增量 SHA256](../manifests/GitHub_Sync_SHA256SUMS) 为准。部署标识在公开副本中替换，源文件仍保留在原项目。正文指向未分发数据的路径依赖原实验；重复同内容的文件由 [公开增量清单](../manifests/GitHub_Sync_Manifest.csv) 指向唯一副本。
- P146 的封存数据和模型输出未分发。P371 的大型审计总表与其他权重/原始结构集保留本地，公开索引记录可核对的大小和原封存 SHA。原 Git 历史、许可证和 P115 Releases 保持原边界。

