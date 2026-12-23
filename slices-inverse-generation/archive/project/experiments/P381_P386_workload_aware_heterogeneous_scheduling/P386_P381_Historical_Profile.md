# P381 历史工作量口径

已复核 P337、P342、P347、P352、P357、P362、P370、P375、P312、P173 的实际路径。跨版本计时仅作历史境况说明。模型只使用 P370 固定 B6 事实表，共 70 个历史请求，按约化组成组分隔，训练 41、验证 9、测试 8、开发运行面板 12。B3 历史排序的同请求耗时在本轮调度前已存在，专门用于强基线。源表共 20/20 文件定位与 SHA。P370 开发面板只有六行 B6 可用，其他未配对任务无效应时间，不填补。

| 变量 | 阶段 | 成对 n | Spearman ρ | 可观测性 |
|---|---|---:|---:|---|
| n | wall | 70 | 0.371 | available_before |
| m | target | 56 | 0.830 | available_before |
| angle_proxy | target | 56 | 0.658 | available_before |
| n | refine | 56 | 0.741 | available_before |
| opt_iter | solve | 53 | 0.874 | diagnostic_after |
| history_wall | wall | 70 | 0.726 | available_before |

A–D 四象限实际请求数 {'B': 18, 'A': 21, 'C': 14, 'D': 17}，分界为原子数中位 12.0 和原始墙钟中位 3.262s。E 的 angle_proxy 来自图度数的潜在二邻域配对，不是 GFN-FF 实际构建的角键数。真实构建角数没有一致逐请求记录。F 周期边数为已有记录。G 的迭代来自求解器完成返值，只能作为历史诊断或下一阶段已完成信息。H 保存原失败状态并计入任务总耗时。

| 评估层 | 模型 | n | MAE s | RMSE s | P95 绝对误差 s | 低估比例 |
|---|---|---:|---:|---:|---:|---:|
| test | B0 | 8 | 3.054 | 3.801 | 6.363 | 12.50% |
| test | B1 | 8 | 1.988 | 2.908 | 5.422 | 50.00% |
| test | B2 | 8 | 1.867 | 2.781 | 5.223 | 50.00% |
| test | B3 | 8 | 0.880 | 1.919 | 3.816 | 62.50% |
| test | B4 | 8 | 1.240 | 1.627 | 3.007 | 25.00% |
| test | B5 | 8 | 1.207 | 1.521 | 2.733 | 25.00% |
| test | B6 | 8 | 0.686 | 0.701 | 0.832 | 37.50% |
| benchmark | B0 | 12 | 3.362 | 4.209 | 7.178 | 50.00% |
| benchmark | B1 | 12 | 3.559 | 4.306 | 7.484 | 58.33% |
| benchmark | B2 | 12 | 3.531 | 4.233 | 7.145 | 58.33% |
| benchmark | B3 | 12 | 1.919 | 2.805 | 5.391 | 58.33% |
| benchmark | B4 | 12 | 1.816 | 2.519 | 4.951 | 58.33% |
| benchmark | B5 | 12 | 3.155 | 4.306 | 8.608 | 58.33% |
| benchmark | B6 | 8 | 0.730 | 0.832 | 1.325 | 25.00% |

B6 的测试和基准预测只在已经有 GFN 观测的请求上计算，其他模型含快速失败。不能直接把较低 MAE 归因于普适可预测性。NequIP 实际 force 调用时间、调用数和 CIF 解析按已观测保留，历史资产未同尺度记录图邻居边规模或逐阶段 RSS，留空。优化变量维度下界 (3(n-1)+1) 为源码推算，实际维度随晶格类型改变，不能与原 profile 的已实测维度混读。分阶段 B5 以单独阶段回执训练，剩余 wall 显式归未归因费用而非某一个已测阶段。P80 低估余量仅用于统计信用，实际硬内存用 Worker 上限加 RSS 观察。

P312 J20 仅归档回放，容量 8 的时间变化为 0。P375 的 S01 有 12 个真实 CPU 服务时长，但生产者与信用安排为模拟，不能证明加速。本轮 P383 的新数字只来自实时子进程。

[原始路径字段](P381_workload_cost_model/historical_sources.csv) · [实际逐结构](P386_Stage_Cost_Profile.csv) · [误差分层](P381_workload_cost_model/P381_Prediction_Error.csv) · [全字段相关](P381_workload_cost_model/P381_Workload_Feature_Analysis.csv)


## 另有原生细粒度计时的队列

以下结果使用实际导出角键数或 P352 的实际维度字段。P357 的阶段计时和模型调用只在其自身队列关联，保持与 P370 训练/测试预测分开，未将这些字段倒灌给 S01 在线初始特征。

| 特征 | 实际响应 | n | Spearman | 来源 |
|---|---|---:|---:|---|
| actual_exported_angles | native_init_parameters_s | 45 | 0.082 | P357 own GFN cohort |
| actual_exported_angles | gfn_build_s | 45 | 0.096 | P357 own GFN cohort |
| actual_exported_angles | target_assemble_exclusive_s | 45 | 0.680 | P357 own GFN cohort |
| n | mean_sampled_model_forward_s | 45 | 0.811 | P357 geometry samples, collapsed by case |
| m | mean_sampled_model_forward_s | 45 | 0.505 | P357 geometry samples, collapsed by case |
| actual_optimizer_d | P370 optim wall | 4 | 0.800 | Exact-case P352 historical dimension to P370 dev |

NequIP 被记录的首次、中间、末次观测按结构合并后求相关。晶体原子数和周期商图边数均不等于 NequIP 半径邻居数，后者在这些行未直接记录。P342 独立比较本身标记 NOT_RUN，公开结果没有相应时间列。

## 结构规模分层复核

交付复核发现初版的 n≤8 导出条件同时纳入 n>8，现已用相同逐行预测按互斥规模重算。核对每项两个规模层的样本数之和等于合计层，保留初版表供追溯。合计层、预测系数、验证集的全体 P80 信用和真实派工读入的名册沿用原文件。[更正的误差分层](P381_workload_cost_model/P381_Prediction_Error.csv) · [更正前](P381_workload_cost_model/P381_Prediction_Error_pre_size_audit.csv)
