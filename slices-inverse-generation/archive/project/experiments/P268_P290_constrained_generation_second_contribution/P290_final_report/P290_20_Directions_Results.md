# 20 项结果

C2 为冻结的生成机制，D4 为系统选择模块。这里的 I18 指边界差分测试，历史 P256–P260 的 I18 指 Best-of-K 教师训练。

生成臂使用相同冻结模型或已锁定历史池。I04 实际尝试了新端点，其他方向的短尾和重放结果按实际单位报告。I07–I12 完成 CPU 重放或离线编译，正式 GPU 对照 BUDGET_LIMITED。STOP 限于所测机制或预注册路线。


| 编号 | 方法与结果 | 观察 | 不确定度 | 裁决 | 证据边界 |
| --- | --- | --- | --- | --- | --- |
| I01 | [有限预算未来可达性](../P269_I01_future_reachability/pilot.csv) | 48 条真实正例前缀、8 个负边界、7 个小域 oracle。有限尾状态结论与 BFS 一致。 | 未报告 | INCONCLUSIVE | 无新增端点。仅有有限尾求解，未证全窗搜索成本或正向产出。 |
| I02 | [完成概率引导](../P270_I02_completion_probability/pilot.csv) | 12 个真实两步尾；局部 C2 与 MC8 对精确有限尾的平均 TV 分别 0.1747、0.3794。 | 未报告 | STOP | 固定 MC8 增量劣于局部 C2。更长尾的通用方法仍需新假设。 |
| I03 | [约束偏差校正](../P270_I02_completion_probability/pilot.csv) | 两步普通重要采样 64 粒子 TV 0.1087，ESS 54.18/64。 | 未报告 | INCONCLUSIVE | 有概率诊断，机制接近已有 SMC。缺等预算的新生成质量。 |
| I04 | [反例驱动回退](../P272_I04_counterexample_backtracking/pilot.csv) | witness 3/4 合理、0/4 联合代理命中; random_edit 2/4 合理、0/4 联合代理命中; full_resample 4/4 合理、1/4 联合代理命中。真实冻结 CPU 前向共 544 次。 | 四目标先导；未作确认性 CI | STOP | 末尾单编辑先导未压过完整重抽，三臂成本不同，强对照增量未建立。 |
| I05 | [草稿引导](../P273_I05_draft_conditioned_generation/pilot.csv) | 12 条真实图事件重排检查。保留多重边和周期自镜像语义，留出草稿模型训练和真实对照。 | 未报告 | INCONCLUSIVE | 真实重排证据限接口。未验证草稿接受率、端到端收益。 |
| I06 | [状态自适应解码](../P270_I02_completion_probability/pilot.csv) | 固定真实尾可行质量：贪心 0.9167，top-p 0.9262，熵策略 0.9262。 | 未报告 | STOP | 预设熵规则未超过普通 top-p。无证据扩到正式 Cohort。 |
| I07 | [稀疏合法输出头](../P275_I07_sparse_lm_head/pilot.csv) | 1212 个 CPU 样本轮；dense 12.09 μs，合法行 gather 7.65 μs，logit 最大差 4.77e-06。 | CPU 微基准描述；H20 未测 | BUDGET_LIMITED | H20 稀疏基准、普通 GPU gather、端到端计时不可用。183 词小输出下预期贡献有限。 |
| I08 | [GPU 约束状态转移](../P276_I08_gpu_state_transition/host_shadow.csv) | 3905 真状态 host 编码检查全通过；共享 CPU/CUDA 转移离线编译了 sm_90。 | 未报告 | BUDGET_LIMITED | H20 状态一致性、吞吐、同步开销未测。原生终止仍外部。 |
| I09 | [Mask 分层压缩](../P277_I09_mask_compression/pilot.csv) | 41385 个 mask 逐位可恢复；183 B byte mask→24 B bitset；image 相位类别码 1 B。 | 固定编码长度，不需区间 | BUDGET_LIMITED | 压缩率已测，传输和解包延迟无实机证据。 |
| I10 | [约束与前向异步重叠](../P278_I10_async_constraint_overlap/pilot.csv) | 2296 个真实位置；排序前四合法候选覆盖实际选择 41.46%。 | 未报告 | BUDGET_LIMITED | CPU 状态重放；未记录真实 logits top-k 或 CUDA 重叠时间。 |
| I11 | [CPU/GPU 自适应位置](../P279_I11_cpu_gpu_adaptive_execution/pilot.csv) | CPU 相位计时已记录。GPU launch、传输、同步和交叉点均待测，冻结默认全 CPU。 | 未报告 | BUDGET_LIMITED | 只读 GPU 检查未发现可独占卡。 |
| I12 | [C2 感知连续批处理](../P280_I12_constraint_aware_batching/historical_batch_replay.csv) | 重放 720 条旧真实计时；历史 B3 比 B2 约慢 5–6%。 | 新对照未测 | BUDGET_LIMITED | 新调度未独立 GPU 运行；历史 B3 负例保留。 |
| I13 | [约束成本预测与队列](../P281_I13_constraint_cost_scheduler/pilot.csv) | 92 条 Discovery 请求；CPU 成本预测 MAE 0.277057→0.172411 ms。 | 预测误差按目标配对区间见总表 | INCONCLUSIVE | 已观测前缀可预测 CPU 成本；真实队列的 P95、吞吐、显存和等预算对照缺失。 |
| I14 | [跨请求 C2 转移复用](../P282_I14_state_transition_cache/pilot.csv) | 同轨迹同容量配对；CPU 约束中位 42.168→29.723 ms，下降 29.51%。 | 目标级 CPU 配对另列 | INCONCLUSIVE | 未达到 CPU 30% 放行线；全阶段收益未测，既有状态规约工作高度重叠。 |
| I15 | [资源感知准入](../P283_I15_admission_control/pilot.csv) | 92 条 CPU 服务记录及模拟到达，延迟 P95（ms）：balanced_memory 2.593、fifo_memory 2.533、fifo_slots 1.841。 | 未报告 | STOP | 预声明准入机制未赢 FIFO 槽。显存为代理，未对生产排队作结论。 |
| I16 | [动态 Token 预算](../P284_I16_dynamic_budget/pilot.csv) | 每臂固定 6000 token；预算反馈相对配额 +4.25 pp，相对普通 UCB +0.52 pp。 | 配额 [−1.22, 11.89] pp；UCB [−0.87, 2.34] pp | INCONCLUSIVE | UCB 基线差值不足，区间跨零，未开留出。记录了 P96 成本，资源并未完全匹配。 |
| I17 | [周期图形式验证](../P285_I17_formal_verification/pilot.csv) | 41,385 真实前缀与 87 小域状态差分无不一致。 | 描述性覆盖；状态有相关性 | STOP | 检查覆盖可作为验证附录。未提供端到端证明或额外发现。 |
| I18 | [结构边界差分 Fuzz](../P286_I18_differential_fuzzing/pilot.csv) | 留出首 16 次较随机多发现 1.25 类注入故障；较交叉模板为 0.00。 | 随机 [0.50, 2.125]；交叉模板 [−0.375, 0.375] 类 | STOP | 强固定模板能复现优势；192 次覆盖及真实生产故障未超过强基线。 |
| I19 | [携带证明的 C2 转移](../P287_I19_proof_carrying_decoding/pilot.csv) | 809 份 47 B 证书，2,427 次注入均拒绝；生成 7.93、验证 46.40、完整解析 34.92 μs（各自中位）。 | 耗时描述；未报告 CI | STOP | 完整集合见证与前缀绑定可行，验证本身已慢于完整解析。 |
| I20 | [风险控制逐级验证](../P288_I20_hierarchical_validation/pilot.csv) | Discovery 便宜规则拒绝 6 个候选；6 个本可合格。12 目标下即使 0 次假拒，单侧上限仍为 22.09%。 | 单侧精确上界；表含实测情况 | DATA_BLOCKED | 安全门为 10%；现有校准目标不足，观察到的代价也阻止提前拒绝。 |
