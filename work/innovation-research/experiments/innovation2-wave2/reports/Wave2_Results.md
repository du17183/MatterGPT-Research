# 051–100 的复现与筛选结果

50 项均已有相应在线实验、真实训练、结构先导、公开基准或轨迹回放记录。局部机制、公开基准和原论文全链路复现的不同范围在每行保留。101、102 是这一轮之后新增的验证。

| 编号 | 候选 | 完成内容 | 结果 |
|---|---|---|---|
| 51 | 常驻重建的严格复现 | 真实复现 | 归档队列 32/32 完全配对，重建至 D4 63.98→34.56s。历史常驻 P96 强基线 [证据](../raw/051-replay-warm/runtime.json) · [文献](https://www.usenix.org/conference/osdi18/presentation/moritz) |
| 52 | 边完成边预测的结构流水线 | 完整在线 | 同代理常驻的池屏障基线 3 轮增益 14.8%、6.6%、12.7%。按预设门槛未放行 [证据](../raw/052-live-3-proxy-stream/runtime.json) · [文献](https://arxiv.org/abs/2203.12533) |
| 53 | 代理持久化的独立消融 | 完整在线 | 相对原冷代理，常驻代理三个块均有收益。通用常驻机制有直接历史前例 [证据](../raw/052-live-3-proxy-pool/runtime.json) · [文献](https://www.usenix.org/conference/osdi18/presentation/moritz) |
| 54 | 代理回执与候选池的有序合并 | 故障先导 | 真实的每池双代理输出反转顺序后归并全等。损坏 CIF 哈希均被拒 [证据](../raw/054-061-062-099-receipts/054_join_identity.csv) · [文献](https://arxiv.org/abs/1905.02158) |
| 55 | 基于进程存活画像的周期重启 | 真实测量 | 记录连续常驻进程 RSS 和负载，实际按阈值重启未运行 [证据](../raw/055-060-observed/055_resident_max_RSS.csv) · [文献](https://www.usenix.org/conference/atc20/presentation/shahrad) |
| 56 | 按目标族选择局部状态的重建分配 | 真实轨迹回放 | 亲和排序在实测服务时长回放中没有独立提速 [证据](../raw/056-057-063-064-schedule/schedule_modes.csv) · [文献](https://www.usenix.org/conference/osdi18/presentation/moritz) |
| 57 | 异构核上保守的关键路径优先 | 真实轨迹回放 | 留一现场块的代价预测关键路径派工，与 FIFO 配对回放 [证据](../raw/056-057-063-064-schedule/schedule_modes.csv) · [文献](https://disco.ethz.ch/courses/fs14/seminar/paper/Jochen/4.pdf) |
| 58 | 候选状态集的可增量恢复 | 真实故障恢复 | 真实 D4 执行两池后中断，恢复仅补跑另两池，选择与原结果一致 [证据](../raw/058-recovery/finished.json) · [文献](https://onlinelibrary.wiley.com/doi/10.1002/cpe.3505) |
| 59 | CPU 工作队列的受控重试预算 | 真实轨迹回放 | 使用两组真实服务时间复现空闲才重试的策略，p85 条件在本队列没有触发。原生进程竞速未执行 [证据](../raw/059-hedging/059_paired_hedge_replay.csv) · [文献](https://research.google/pubs/the-tail-at-scale/) |
| 60 | 审计计算按用途分层交付 | 真实测量 | 真任务的重复核验中位约 7.45 ms，移出该审计未运行 [证据](../raw/055-060-observed/060_per_job_audit_times.csv) · [文献](https://onlinelibrary.wiley.com/doi/10.1002/cpe.3505) |
| 61 | 精确代理结果的内容寻址 | 真实轨迹回放 | 根据模型/CIF/结构哈希核查 344 个已评分项，同路径出现 32 次可复用命中 [证据](../raw/054-061-062-099-receipts/061_cache_hit_audit.csv) · [文献](https://www.usenix.org/conference/osdi18/presentation/moritz) |
| 62 | 计算与文件装载的成本归因 | 真实测量 | P96 外层减内部时长中位约 2.95s→0.022s，细分开销待单独识别 [证据](../raw/054-061-062-099-receipts/062_stage_wall.csv) · [文献](https://arxiv.org/abs/2010.11105) |
| 63 | 多池小批的拓扑感知优先级 | 真实轨迹回放 | 完成 3 个真实块的关键路径和估计排序回放，未证实优于 FIFO [证据](../raw/056-057-063-064-schedule/schedule_modes.csv) · [文献](https://arxiv.org/abs/2203.12533) |
| 64 | 代理采样和重建的可抢占核预算 | 真实轨迹回放 | 借用评价空闲核作反事实测量，额外核时单列 [证据](../raw/056-057-063-064-schedule/schedule_modes.csv) · [文献](https://arxiv.org/abs/1905.02158) |
| 65 | 用带宽规约审计 Stage 2 稀疏填充 | 真实线性化先导 | 真实 P96 Jacobian 正规矩阵实测 RCM 带宽与稀疏分解 [证据](../raw/065-074-sparse-lab/065-067_sparse_order.csv) · [文献](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.reverse_cuthill_mckee.html) |
| 66 | AMD 作为稀疏重建求解基线 | 真实线性化先导 | 同一残差样本复现 MMD 和 COLAMD 公开强对照 [证据](../raw/065-074-sparse-lab/065-067_sparse_order.csv) · [文献](https://people.engr.tamu.edu/davis/publications_files/An_Approximate_Minimum_Degree_Ordering_Algorithm.pdf) |
| 67 | 对称正规矩阵的稀疏符号复用 | 真实线性化先导 | 相同稀疏模式下核验不同对角阻尼的符号排列不变。独立符号分解复用未接入 [证据](../raw/065-074-sparse-lab/065-067_sparse_order.csv) · [文献](https://github.com/DrTimothyAldenDavis/SuiteSparse) |
| 68 | 有界信赖域中的迭代 LSMR 对照 | 真实线性化先导 | 稀疏 LSMR 与稠密最小二乘配对 [证据](../raw/065-074-sparse-lab/068-074_lsmr.csv) · [文献](https://arxiv.org/abs/1006.0758) |
| 69 | 构型的周期度量条件估计 | 真实线性化先导 | 六实例的一范数条件估计/显式值比为约 0.96–1.00 [证据](../raw/065-074-sparse-lab/069_condition.csv) · [文献](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.onenormest.html) |
| 70 | 用周期邻域偏差分层选择精度 | 真实几何先导 | 96 个真快照与半径/精度配对的 ASE 和 pymatgen 邻居边多集一致 [证据](../raw/070-neighbor-compare/070_neighbor_edges.csv) · [文献](https://nvidia.github.io/nvalchemi-toolkit-ops/main/docs/userguide/about/performance.html) |
| 71 | 用低秩修改重用符号邻域 | 受控线性化先导 | 真快照单列阻尼变化上实际 Woodbury 修正匹配完整分解 [证据](../raw/065-074-sparse-lab/071_rank_one.csv) · [文献](https://github.com/DrTimothyAldenDavis/SuiteSparse) |
| 72 | 统一力/应力阈值下的无惯性预收敛 | 真实几何先导 | 运行 8 条冻结势能优化轨迹。割线尺度没有显著收敛收益，结构匹配 2/4 [证据](../raw/072-secant/072_secant_geometry.csv) · [文献](https://ase-lib.org/ase/optimize.html) |
| 73 | 多级搜索中的浮点区间预拒绝 | 受控线性化先导 | 192 个受控盒全部通过抽样一致性，共 111 个线性代理盒可被下界拒绝 [证据](../raw/073-interval-box/073_linearized_box.csv) · [文献](https://www.cs.cmu.edu/~quake/robust.html) |
| 74 | 隐式稀疏尺度因子的坐标分裂 | 真实线性化先导 | 真实 J 比较原生、对角尺度与隐式 LinearOperator LSMR  [证据](../raw/065-074-sparse-lab/068-074_lsmr.csv) · [文献](https://arxiv.org/abs/1006.0758) |
| 75 | 一次性调度正确的形成能符号空间 | 公开基准先导 | 对实际 WBM 真值实施同时置信风险门，化学组内相关性下只作诊断。冻结 C2 未接入 [证据](../raw/075-089-wbm-final/075_simultaneous_risk_gate.csv) · [文献](https://arxiv.org/abs/2208.02814) |
| 76 | 全局上下文独立的单状态递推 | 真实训练先导 | 衰减 retention 原型和同参数 attention 对照，实际训练及 native 生成 [证据](../raw/076-080-098-architectures-v3/076-080-098_architecture_metrics.csv) · [文献](https://arxiv.org/abs/2307.08621) |
| 77 | 局部注意力加门控循环 | 真实训练先导 | 局部+门控递推原型实做，独立有效 CIF 未全流程评价 [证据](../raw/076-080-098-architectures-v3/076-080-098_architecture_metrics.csv) · [文献](https://arxiv.org/abs/2402.19427) |
| 78 | 面向周期跨胞词的门控线性层 | 真实训练先导 | 门控线性注意机制同预算实做，完整作者架构未声称复现 [证据](../raw/076-080-098-architectures-v3/076-080-098_architecture_metrics.csv) · [文献](https://proceedings.mlr.press/v235/yang24ab) |
| 79 | 差分注意力对冲形成能无关前缀 | 真实训练先导 | 差分子头真训练与真实生成，native 7/8 对基线 8/8 [证据](../raw/076-080-098-architectures-v3/076-080-098_architecture_metrics.csv) · [文献](https://www.microsoft.com/en-us/research/publication/differential-transformer/) |
| 80 | 卷积局部边语法头 | 真实训练先导 | 卷积头较低 NLL，native 6/8 对基线 8/8 [证据](../raw/076-080-098-architectures-v3/076-080-098_architecture_metrics.csv) · [文献](https://arxiv.org/abs/2005.08100) |
| 81 | 动态控制任务预算的罕见事件分裂 | 公开基准先导 | 在公开 DFT 标签上做已知分层的条件采样，减少查询估计方差。未进行 C2 祖先在线分裂 [证据](../raw/081-094-offline-pilots/081-082_offline_rare_event.csv) · [文献](https://inria.hal.science/inria-00070307) |
| 82 | 两阶段生成预算的重要性重加权 | 公开基准先导 | 同 256 次真值读取做带完全支持的重要性混合，方差由 6.70e-05 降至 5.29e-05 [证据](../raw/081-094-offline-pilots/081-082_offline_rare_event.csv) · [文献](https://www.computer.org/csdl/proceedings-article/wsc/2006/04117599/12OmNB9KHu7) |
| 83 | 对形成能目标的后验校准 | 公开基准复现 | WBM 五轮依次发布真值，计算 ACI 覆盖与区间，未进行实时生成目标更新 [证据](../raw/075-089-wbm-final/083_online_coverage.csv) · [文献](https://www.jmlr.org/beta/papers/v25/22-1218.html) |
| 84 | 分解相同族和异族的可靠性比较 | 公开基准复现 | 公开 DFT 标签按元素集合划分五万条持出真值，真实计算家族差异 [证据](../raw/084-089-wbm/084-085-087_calibration.csv) · [文献](https://www.nature.com/articles/s41586-023-06735-9) |
| 85 | 按化学家族的风险校准 | 公开基准复现 | 比较整体和按元素数分组的 conformal 覆盖 [证据](../raw/084-089-wbm/084-085-087_calibration.csv) · [文献](https://arxiv.org/abs/2106.00170) |
| 86 | 代理合格后保留多样性上界 | 真实结构复现 | 冻池穷举验证 farthest-first 半径和 D4 的同空间结果 [证据](../raw/086-088-geometry-database/086_kcenter.csv) · [文献](https://www.sciencedirect.com/science/article/pii/0304397585902245) |
| 87 | 未覆盖相系的选择性停止 | 公开基准复现 | 真实 DFT 标签的选择性拒答校验，缺对项目生成结构的可信映射 [证据](../raw/084-089-wbm/084-085-087_calibration.csv) · [文献](https://arxiv.org/abs/2208.02814) |
| 88 | 对比时间序列参考库的穷举新颖性 | 公开基准复现 | 两个公开快照 256963 条共同 ID 原型字段一致，项目训练库未映射 [证据](../raw/086-088-geometry-database/088_snapshot_columns.csv) · [文献](https://github.com/google-deepmind/materials_discovery) |
| 89 | 相图决定阈值的代理可迁移性 | 公开基准复现 | 同 ID 的两个已出版 hull 字段阈值一致性 [证据](../raw/084-089-wbm/089_hull_column_agreement.csv) · [文献](https://www.nature.com/articles/s42256-025-01055-1) |
| 90 | 模拟起点选择的风险报告 | 真实结构复评 | 24 个确实完成计算的松弛分支重新与本机相同组成参考比较，未使用新 DFT 端点 [证据](../raw/090-092-novelty/090_post_relax_reference.csv) · [文献](https://www.nature.com/articles/s41586-025-08628-5) |
| 91 | 分批组合的最远点索引 | 真实轨迹回放 | 跨真实候选池按内容 SHA 核验可重用的明确匹配，未做上线加速 [证据](../raw/090-092-novelty/091_cross_pool_identity.csv) · [文献](https://www.sciencedirect.com/science/article/pii/0304397585902245) |
| 92 | 周期拓扑距离的去冗余压缩 | 真实结构先导 | 80 个平移阳性对照中，PDD 与 PDD 加接触图同为 80 次，完整顺序为119次。组合无额外节省 [证据](../raw/090-092-novelty/092_joint_ranking.csv) · [文献](https://proceedings.neurips.cc/paper_files/paper/2022/hash/9c256fa1965318b7fcb9ed104c265540-Abstract-Conference.html) |
| 93 | 校准候选的组内偏好损失 | 公开基准先导 | WBM同组成双对齐的 Bradley–Terry 近邻复现，1846 持出对，未运行官方 PLaID++ [证据](../raw/081-094-offline-pilots/093-094_proxy_pair_rank.csv) · [文献](https://github.com/andaero/PLaID) |
| 94 | 只给边界样本偏好权重 | 公开基准先导 | 同组实际 DFT 能量加权回归，排序准确率 69.6% 对普通 71.2%。未作用于真实生成器 [证据](../raw/081-094-offline-pilots/093-094_proxy_pair_rank.csv) · [文献](https://arxiv.org/abs/1910.00177) |
| 95 | 检测短截取课程序列长度偏置 | 真实训练先导 | 同样的训练批次只改顺序，短到长 1.6998 NLL 对乱序 1.5859，native 7/8 对 8/8 [证据](../raw/095-097-extensions/095-097_extensions.csv) · [文献](https://arxiv.org/abs/2307.08621) |
| 96 | 基于结构化拒答的概率差分 | 真实训练先导 | 用冻结教师同时监督形成能与晶系差分。晶系响应 MSE 0.3416→0.3300，native 8/8→7/8 [证据](../raw/096-response-kd/096_response_kd.csv) · [文献](https://www.microsoft.com/en-us/research/publication/differential-transformer/) |
| 97 | 条件分离的低秩输出更新 | 真实训练先导 | 同一冻结小模型共享和分开低秩各训练 2048 参数，NLL 差不足 .0004，双方 native 8/8 [证据](../raw/095-097-extensions/095-097_extensions.csv) · [文献](https://proceedings.mlr.press/v235/yang24ab) |
| 98 | 用长度加权约束序列损失 | 真实训练先导 | 同模型每 token 与每序列加权对照，生成 native 数相同 [证据](../raw/076-080-098-architectures-v3/076-080-098_architecture_metrics.csv) · [文献](https://arxiv.org/abs/2005.08100) |
| 99 | 以停止时点记录固定期限产出 | 真实轨迹回放 | 依据真实 D4 时间归档截止计数。未实际提前停止 [证据](../raw/054-061-062-099-receipts/099_deadline_replay.csv) · [文献](https://arxiv.org/abs/2010.11105) |
| 100 | 多臂选优的按组成盲化复测 | 审计已执行 | 冻结配对序列、质量与门槛，失败块完整保留 [证据](../reports/pipeline_audit.json) · [文献](https://arxiv.org/abs/2106.00170) |
| 101 | 候选级派工与常驻筛选 | 完整在线达门 | 三个固定资源在线块相对同流式调度的冷 D4 提升 38.9%、43.6%、44.7%。整链路证据通过 [证据](../reports/pipeline_audit.json) |
| 102 | 两侧 D4 都常驻的派工消融 | 完整在线辅助消融 | 两侧都常驻 D4，逐条代理相对按池两轮分别提升 19.8%、19.9%，48 条严格配对 [证据](../reports/pipeline_audit.json) |
