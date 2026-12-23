# MatterGPT / SLICES 硕士毕设完整进度
2026 年 12 月 18 日　｜　《材料逆向生成研究》　｜　截至多属性联合偏好学习 CPU 复验

**C2 的核心算法证据已建立，D4 和 I11 分别具备应用方法与系统执行的实测证据。尚无新增方法同时证明独立算法贡献和可重复的实际收益。** 最新联合替换模型停止。R2 继续保留，R3 暂缓。

## 01　已确认成果与论文定位

|模块|已经核实的证据|论文可主张的范围|
|---|---|---|
|[C2 约束解码](../rebuild_report/P116_Reproduction_Status.md)|P116 有 128 个外部目标、3 份冻结权重。每臂 3,072 条，合理 CIF 由 2,130 提高到 2,765，增加 635 份。合理率 69.34% → 90.01%，差值 +20.67 个百分点，配对 95% 区间 [+16.93, +24.61]。|核心算法。三个权重分别提高 23.63、16.21、22.17 个百分点。仅在已审计的目标范围内主张泛化。|
|[D4 质量过滤与 MaxMin](../../work/innovation-research/experiments/innovation2-batch16/Batch16_GO_STOP_Decision.md)|P116 在同一 C2 八条池中，D4 对 D2 的结构指纹均距 0.09677 → 0.14767，+52.60%。合理唯一 1,072 → 1,129 / 1,152，+4.95 个百分点。|多解交付应用方法。四项代理护栏通过，联合属性命中 1,065 → 1,063，不能主张所有属性都提高。|
|[B3 保序 FP64 批量差分](../rebuild_report/P406_Reproduction_Status.md)|P406 的 58 个持出组成，原生和严格预算完整重构分别降时 7.05%、5.14%。实际进入求解的 51 条在各协议下轨迹与 CIF 各 51/51 一致。|数值可复现性和计算预算控制。后续更强对照的净增量见第 03 节。原 B3 继续冻结。|
|[I11 跨阶段执行优化](../../work/innovation-research/experiments/innovation2-i11-factorial/report/Formal.md)|相对固定共享快版，48 个组成、两轮不同种子，均 6/6 组超过 10%。对原六候选为 11/12 个配对块超过 10%。|系统性能结果成立。W49-A 对更强同条件基线的合并增量为 +2.60%，独立自动优化器证据不足。|
|[E3 三维去重与物理边界](../../work/innovation-research/experiments/innovation2-batch16/raw/references/P117_Physical_Quality_Analysis.md)|E3 用于判定结构唯一性。P117 仅 6/12 对双收敛，不能凭距离或代理命中证明热力学更稳定。|保留原三维评价。图键不同、合理结构不同、真实属性更优是三项不同命题。|

**比较口径**　 历史 D4 在已重构的八条中选三条。近期生成与路由方法固定六条提议、三个 B3 槽。三条均已重构时 D4 没有第四条可替换。当前正式系统基线仍按原配置生成三条，同预算对照另用原六候选。正式验收看冷启动到最后一个 D4 的合理唯一 CIF/min，六组各自严格超过 10%，保留质量护栏。

## 02　最近一轮　多属性联合偏好学习

[研究决定](../../work/innovation-research/experiments/innovation2-joint-preference/Decision.md) · [查重与数据口径](../../work/innovation-research/experiments/innovation2-joint-preference/Method.md) · [全部动作](../../work/innovation-research/experiments/innovation2-joint-preference/results/all_576.csv) · [26 次正例的排名](../../work/innovation-research/experiments/innovation2-joint-preference/results/positive_26.csv) · [误换明细](../../work/innovation-research/experiments/innovation2-joint-preference/results/wrong_switches.csv)

**结论为 STOP。** 研究问题是固定另外两条，在重构前能否预判换入一条候选所带来的实际净收益。主计数为通过合理性检验、形成能和带隙代理均命中并经 E3 去重的结构。Q01 的 64 个组成共 192 槽，A5 合理唯一为 160，其中双命中唯一为 104。第 04 节的 161 是另一种路由 A3 的合理唯一数，未要求双属性命中。

|环节|复核结果|
|---|---|
|数据一致性|JARVIS 的 917 对同组成三维异构记录中，110 对同时通过可查计算设置和能量参考检查，涉及 211 个结构、103 个配方。其中 29 对同晶系，在这 29 对中有 0 对同时达到形成能差 0.10 eV/atom、带隙差 0.50 eV。MP 另有 4,434 对通过能量差核对，方法信息不足，只作诊断。|
|真实监督|Q01 的 64 池，加上 Q07 开发的 24 个组成每个三个生成臂，共 136 池、816 条历史提议、2,720 个已评价组合。两项代理权重身份一致。Q01 八块轮流留出，去除训练侧相同元素组合。|
|可改善空间|576 个单换中 26 个安全有益、150 个有害、400 个中性。26 个有益动作只分布在 10 个组成。每池最多换一次的事后最优为 114，另要求各池 B3 服务秒不增为 112。不能把 26 个动作相加。|
|识别|原生、合格拓扑和图键数不下降的动作剩 444 个，仍含全部 26 个正例。模型给 92 个打正分，5 个正确，7 个有害，80 个中性。精确率 5.43%，召回率 19.23%。|
|落地|每池仅执行正分第一名，29 次中 1 次增益、3 次损失、25 次中性。另 35 池保持 A5。三种子净变化 −1、+1、−2。事后完美拒绝错误第一名最多 106，达不到开发参考值 110。|

|同一批历史池|新增 / 丢失|合理唯一|形成能 / 带隙命中|双命中唯一|相对 A5 的 B3 服务秒|
|---|---:|---:|---:|---:|---:|
|原 A5|0 / 0|160|160 / 141|104|0|
|分别预测再相乘|3 / 1|162|161 / 145|106|+1.40|
|普通单候选双命中预测|3 / 0|162|163 / 144|107|−0.47|
|直接预测集合价值|5 / 3|158|165 / 141|106|−0.64|
|公开库双属性回归|7 / 1|162|164 / 140|110|+1.71|
|联合替换模型|1 / 3|158|161 / 140|102|+3.02|
|移除保留候选的上下文|3 / 1|161|164 / 142|106|−0.55|

三次误换中，JVASP-80161 损失来自三维重复，JVASP-121245 同时损失属性和唯一性，JVASP-16917 损失带隙命中。每个组成各扣一份，净变化 −2，10,000 次组成配对重抽样 95% 区间 [−6, +2]。上述耗时为历史 B3 服务秒之和，不能用于声称端到端提速。

**公开库回归保留为强基线。** 三种子净增 +4、+5、+6，汇总得分相对 A5 多 6 份，+5.77%。带隙命中少 1，总服务时间增加。相对普通单候选预测仅多 3 份，区间 [−3, +9]。在相同配方和计算设置内打乱结构与双标签的对应后，256 次重拟合平均仍多 4.04 份，18 次达到或超过 6 份。尚无法把全部收益归因于同组成结构偏好。未使用预留的 48 组成结果开展本轮独立确认。

[各方法与种子](../../work/innovation-research/experiments/innovation2-joint-preference/results/comparison.csv) · [逐组成](../../work/innovation-research/experiments/innovation2-joint-preference/results/by_target.csv) · [误差区间](../../work/innovation-research/experiments/innovation2-joint-preference/results/uncertainty.json) · [标签打乱](../../work/innovation-research/experiments/innovation2-joint-preference/results/placebo.json) · [完整复验记录](../Joint_Preference_Refit.log)

## 03　局部提速、系统达标和算法增量

|对照|结果|决定|
|---|---|---|
|[W43 历史审计](../../work/innovation-research/experiments/innovation2-historical-audit-wave43/reports/W43_Final_Recommendation.md) · [W44 强基线](../../work/innovation-research/experiments/innovation2-b3-baselines-wave44/reports/W44_GO_STOP_Decision.md)|同一批梯度计算相对有序 SciPy workers 局部降时 46.34%，完整重构受对象初始化与回收影响。|不直接认定为第二算法。|
|[W45 复用](../../work/innovation-research/experiments/innovation2-b3-reuse-wave45/reports/W45_Decision.md) · [W46 独立确认](../../work/innovation-research/experiments/innovation2-b3-confirmation-wave46/reports/W46_Decision.md)|84 个新组成、四实现、两协议、三轮，共 2,016 次完整重构。相对 workers 原生降时 6.16%，严格预算降时 4.44%，核秒分别减少 19.43%、18.04%。各协议与相应对照轨迹及 CIF 252/252 一致。|预设的两协议同时降时至少 5% 未通过。1,008 次严格预算执行零超支。|
|[W47 机制消融](../../work/innovation-research/experiments/innovation2-b3-ablation-wave47/reports/W47_Decision.md)|仅反转归约顺序，参考轨迹一致从 84/84 降到 0/84。向量化后增加度量共享反慢 2.09%。|保序具有数值价值。对象复用与算法净增益分开报告。|
|[I11 救援](../../work/innovation-research/experiments/innovation2-i11-rescue/report/Decision.md) · [三因素消融](../../work/innovation-research/experiments/innovation2-i11-factorial/report/Decision.md)|D4 共享预加载、P0 目标专用计算、依赖裁剪。两轮对原固定版合并 +26.55%，对原六候选 +16.77%。固定版共 195 份，各六候选臂均 217 份。|额外 22 份来自池和路由变化。同预算执行优化主要减少耗时。|
|[W48](../../work/innovation-research/experiments/innovation2-wave48/report/W48E_Review_and_Decision.md) · [W49-A](../../work/innovation-research/experiments/innovation2-wave49/report/W49A_Decision.md)|W48 对强组合 +3.14%。W49-A 固定共享条件后，154.59 → 158.61 份/分，+2.60%。12 面板中 7 个两次均快，5 个两次均慢。|保留系统贡献。负载敏感，自动发现策略独立收益未证实。|

以下为两轮 I11 的完整分组增益。第二轮反向执行，未挑最快一遍。[原始组表](../../work/innovation-research/experiments/innovation2-i11-factorial/report/Formal.md)

|对照|A|B|C|D|E|F|
|---|---:|---:|---:|---:|---:|---:|
|第一轮对固定版|+21.00%|+33.84%|+38.48%|+15.83%|+22.92%|+20.63%|
|第二轮对固定版|+23.04%|+38.92%|+20.81%|+42.89%|+34.66%|+20.77%|
|第一轮对原六候选|+11.82%|+12.36%|+18.05%|+13.47%|+28.98%|+18.72%|
|第二轮对原六候选|+8.54%|+14.87%|+11.86%|+14.75%|+31.13%|+11.78%|

## 04　从解码到局部编辑的路线复盘

|阶段|最有区分力的证据|结论|
|---|---|---|
|[N14-DEEP](../../work/innovation-research/experiments/N14_deep_4090/Final_Second_Innovation_Decision.md) 与 [GPU-RECON](../../work/innovation-research/experiments/GPU_RECON_4090/Final_Second_Innovation_Decision.md)|自适应 Jacobian 外部对照相对 B3 降时 11.42%，相对更强 trf_jac 反慢 7.20%。另一次串行 CPU 剖析中 Stage 2 占 5.7%，即使免费，整段也仅约 1.061 倍。|保留 B3。不能跨不同实验累加省时。|
|[第 236 项](../../work/innovation-research/experiments/innovation2-236-fixed/reports/fixed236.md) · [资源争用](../../work/innovation-research/experiments/innovation2-contention-ceiling/reports/Contention_Ceiling.md)|固化语法表、原生校验并行、GPU 解码与固定派发，72 个新组成未逐组过双基线。另一轮 48 个组成、72 次冷启动，事后逐组选最快并发度相对最佳固定配置仅 +0.32%。|局部生成更快不足以证明全链路收益。未写在线控制器。|
|[周期图路由](../../work/innovation-research/experiments/innovation2-routing-confirm/reports/results.md)|48 个新组成关闭前缀分层，合并吞吐 +38.61%，仅 3/6 组超过 10%。C 组 +95.65%，其余五组合并 +8.69%。|未过逐组门槛。不再优化按需补采样。|
|[Q01 路由上界](../../work/innovation-research/experiments/innovation2-q01-oracle/reports/Q01_Oracle.md)|64 个组成、384 个开发重构、1,280 个三元组实评。A3 合理唯一为 161/192，事后最优 165/192，余量 2.48%。17 个组成事后仍无法满额。|关闭 Q02–Q06。这个界只适用于该候选池的数量目标。|
|[Q07 生成归因](../../work/innovation-research/experiments/innovation2-q07/reports/Q07_GO_STOP_Decision.md) · [定向分叉](../../work/innovation-research/experiments/innovation2-risk-targeted-fork/reports/Risk_Targeted_Fork_Upper_Bound.md)|27 个缺额中，重复占 23，合理候选不足占 4。G3 协同调边交付 +0%。G1 普通采样开发交付 +5.26%、吞吐 +6.76%，持出吞吐 +4.37%，仅 1/6 组过线。定向分叉的纯生成估计上界 +4.85% 和 +4.88%。|重复可观测。缺额预警没有转化为可靠干预。|
|[Q08](../../work/innovation-research/experiments/innovation2-q08/reports/Q08_GO_STOP_Decision.md) · [Q09](../../work/innovation-research/experiments/innovation2-q09/reports/Q09_Final_GO_STOP_Decision.md)|核实 D20000 的原 CIF 和属性。1,847 行原序列精确恢复，其余 18,153 行重编码可用，逐 Token 一致性未知。Z1 把 303/587 对三维不同结构分到同一模式。17 个未满额组成中仅 2 个见到多个可行模式，生成前同时预测出两个不同有效模式的为 0。|模式条件化训练未放行。|
|[Q10 属性条件](../../work/innovation-research/experiments/innovation2-q10/reports/Q10_GO_STOP_Decision.md)|2,835 对历史同组成训练结构中，形成能差达到 0.10 eV/atom 的为 0。64 个目标中，同时有双窗标签和至少三种图键的仅 1 个。|能观察到条件响应，缺少同组成、同口径、有属性差异的监督。|
|[早期探索至 W39](Innovation2_Progress_Through_W39.md)|W31–36 的 300 项是配置与规则筛查，5 项进入独立实测。W37–39 的 150 个机制中，113 项文献及本地准入停止，32 项缺训练条件，3 项仅 CPU，2 项完成 4090 全程实测。|各阶段计数不可相加为独立复现总数。旧报告中的 W37 前景由 W40 更新。|
|[W40 多边片段交叉](../../work/innovation-research/experiments/innovation2-cross-wave40/reports/W40D_GO_STOP_Decision.md)|合理唯一 334 → 363，+8.68%。吞吐 95.38 → 98.67，+3.45%。合理 CIF 413 → 412。|数量有真实信号，吞吐及质量未同时达标。|
|[W41 学习编辑](../../work/innovation-research/experiments/innovation2-graph-edit-wave41/reports/W41_GO_STOP_Decision.md) · [W42 预训练重生成](../../work/innovation-research/experiments/innovation2-pretrained-edit-wave42/reports/W42_GO_STOP_Decision.md)|W41 交付 119 → 122，+2.52%，吞吐 +3.18%。W42 预留编辑槽后交付 113 → 119，但合理 CIF 143 → 142，第二种子退化。|关闭局部编辑。恢复原边准确率不能替代新结构产出。|

## 05　Batch01–16　原型进度与完整算法验证

[220 项可查明细](../Innovation2_Progress.html) · [逐项结果、源码路径、原论文 CSV](../Innovation2_Progress.csv) · [Batch09 勘误](../../work/innovation-research/experiments/innovation2-batch09/Correction.md)

Batch01–11 每批 20 项，共 220 个有源码的编号。按原台账计数，使用历史进度字段，不将筛查、诊断或作废记录计为有效端到端复验。各批点开可查具体的放行和停止条件。

|批次|主题|各项进度|
|---|---|---|
|[Batch01](../../work/innovation-research/experiments/innovation2-batch01/Batch01_GO_STOP_Decision.md)|注意力和读出、损失、前缀风险、缓存写入|提前停止 × 14，开发停止 × 3，初筛停止 × 3|
|[Batch02](../../work/innovation-research/experiments/innovation2-batch02/Batch02_GO_STOP_Decision.md)|通道输运、几何读出、风险预测、阶段间复用|初筛停止 × 17，开发停止 × 3|
|[Batch03](../../work/innovation-research/experiments/innovation2-batch03/Batch03_GO_STOP_Decision.md)|张量分解、聚焦损失、能量专用计算、排序消除|初筛停止 × 18，正式 4/6 × 1，开发停止 × 1|
|[Batch04](../../work/innovation-research/experiments/innovation2-batch04/Batch04_GO_STOP_Decision.md)|差分与稀疏注意力、软对齐、依赖裁剪|初筛停止 × 18，系统优化 × 1，开发停止 × 1|
|[Batch05](../../work/innovation-research/experiments/innovation2-batch05/Batch05_GO_STOP_Decision.md)|跨头与双轴融合、梯度冲突、CUDA 图与 KV 缓存|初筛停止 × 18，开发停止 × 2|
|[Batch06](../../work/innovation-research/experiments/innovation2-batch06/Batch06_GO_STOP_Decision.md)|深度注意力、双塔交换、历史记忆、边状态|初筛停止 × 16，仅诊断 × 3，开发停止 × 1|
|[Batch07](../../work/innovation-research/experiments/innovation2-batch07/Batch07_GO_STOP_Decision.md)|主干参数适配、层间蒸馏、跨塔寻址、前缀游走|初筛停止 × 9，未入选开发 × 7，开发停止 × 3，仅诊断 × 1|
|[Batch08](../../work/innovation-research/experiments/innovation2-batch08/Batch08_GO_STOP_Decision.md)|注意力和 FFN、位置编码、共享潜变量、周期状态|初筛停止 × 16，仅诊断 × 2，开发停止 × 2|
|[Batch09](../../work/innovation-research/experiments/innovation2-batch09/Batch09_GO_STOP_Decision.md)|Q/K/V 分解、生成进度监督、跨层回归、连接关系|初筛停止 × 15，开发停止 × 3，未入选开发 × 1，诊断作废 × 1|
|[Batch10](../../work/innovation-research/experiments/innovation2-batch10/Batch10_GO_STOP_Decision.md)|残差与共享通道、序列对比、多层算子、因果状态|初筛停止 × 15，开发停止 × 2，仅诊断 × 2，未入选开发 × 1|
|[Batch11](../../work/innovation-research/experiments/innovation2-batch11/Batch11_GO_STOP_Decision.md)|六分支内部差异化、路径约束、跨塔读写、角色回读|初筛停止 × 15，开发停止 × 2，仅诊断 × 2，未入选开发 × 1|

合计初筛停止 160、开发停止 23、提前停止 14、仅诊断 10、未入选开发 10。另三项分别为 Batch03-I11 正式 4/6、Batch04-I11 保留系统优化、Batch09-I18 原诊断作废。

[跨批复核](../../work/innovation-research/experiments/innovation2-batch11/Research_Decision.md)显示，Batch06–11 同底座交付 447/576。129 个缺额中 114 个来自合理但重复的结构。Batch07-I04 相对同底座 66 → 68，普通 MLE 为 67，目标 71。吞吐 +2.33%，带隙命中 64 → 60。Batch01–11 中能核验至少两条配对随机带、且基线每条都有缺额的 187 个方法与组成组合里，所有配对带均增产的为 0。这个统计只针对已记录的动作和条件。

|专题|具体工作与结论|
|---|---|
|[Batch12 等价类边缘似然](../../work/innovation-research/experiments/innovation2-batch12/Batch12_GO_STOP_Decision.md)|与 P62/P63/P252 的既有目标重复。四组状态的全参数梯度最大绝对差均为零。P252 等预算下平均 MLE 与边缘似然均为 93/96。未另做 1k/4k 从零训练。|
|[Batch13 周期语义验证](../../work/innovation-research/experiments/innovation2-batch13/Batch13_GO_STOP_Decision.md)|20,000 个来源各三条表示。隔离 771 个风险来源后保留 19,229 个。告警不等于非法晶体。新预算判据未在旧输入上额外识别失败，不能独立于 C2 立项。|
|[Batch14 周期多重图离散流](../../work/innovation-research/experiments/innovation2-batch14/Batch14_GO_STOP_Decision.md)|真实训练后交付 PM-DFM 140、强扩散 139、标准 DFM 138、MatterGPT 135，容量 144。相对 139 要提升 5% 需 146，不可达。联合采样消融两种子分别 −1、+4。|
|[Batch15 非饱和独立复验](../../work/innovation-research/experiments/innovation2-batch15/Batch15_GO_STOP_Decision.md)|48 个新组成、两种子，每臂 288 槽。MatterGPT 249、标准 DFM 244、PM-DFM 243、引导扩散 242。相对最强受控方法至少需 257，仍差 14。大面板有空间，联合机制未体现稳定增量。关闭 PM-DFM。|
|[Batch16 质量约束集合选择](../../work/innovation-research/experiments/innovation2-batch16/Batch16_GO_STOP_Decision.md)|复算 77,952 个三元组。保护逐池质量及平均 P0 后 P115/P116 事后均距余量 1.72%/3.61%。成熟精确 Max-Sum 可利用空间。新增类别保护消融在 1,392 个池中未改变任何一次选择。保留原 D4。|

## 06　Batch16 之后的独立方向

|方向|最关键的反证或限制|
|---|---|
|[跨组成结构恢复](../../work/innovation-research/experiments/innovation2-generalization-audit/Decision.md) · [风险迁移](../../work/innovation-research/experiments/innovation2-transfer-risk/Decision.md)|小参考库方法在 MP20 的 256 个验证组成中多命中 14 个，迁至 JARVIS 512 个元素组合时少 31 个。另与保留空槽补充策略比较，新增 13、丢失 48，预先可见信号未能稳定排除高风险切换。这里衡量已知结构恢复。|
|[E3 提前排除](../../work/innovation-research/experiments/innovation2-e3-certificate/Decision.md) · [标准 HNF 强基线](../../work/innovation-research/experiments/innovation2-hnf-audit/Decision.md)|通用原胞预检有提速。标准方法也使用相同 C++、缓存和延迟构造后，D 在独立 Batch15 及外部 5,319 条记录分别慢 2.05%、0.41%，也未证成复杂度优势。|
|[晶胞形变恢复](../../work/innovation-research/experiments/innovation2-recovery-strain/Decision.md) · [求解轨迹校正](../../work/innovation-research/experiments/innovation2-trace-geometry/Decision.md)|W46 固定分数坐标校正新增 1、破坏 9。W45/W46 两批中只有加入求解轨迹才能挽救的独占目标均为 0。|
|[带隙搜索和指派](../../work/innovation-research/experiments/innovation2-window-search/Decision.md) · [交换收益训练](../../work/innovation-research/experiments/innovation2-decision-learning/Decision.md) · [跨精度预测](../../work/innovation-research/experiments/innovation2-multifidelity/Decision.md)|存量材料检索任务。保留静态指派与固定残差迁移。交替环训练没有改变最终整批指派。自适应混合与固定方法 40 批逐批持平，各命中 82，目标 87。|
|[同组成带隙差分](../../work/innovation-research/experiments/innovation2-polymorph-gap/Decision.md)|107 对分组验证准确率 53.32%，普通图回归 58.76%。跨库 18/23 对 16/23，但双侧带隙都为正时为 4/8 对 5/8。按此结果转入双属性交付检验，见第 02 节。|

**多轮重复出现的限制。** 第一，三维重复占了主要缺额，但识别易重复的池并不保证能找到成功替代物。第二，局部算子节约、模型似然和图键数的改善都可能在完整流程消失。第三，同一组成下经同一口径验证的结构与属性差异太少，模型可能主要学到配方倾向。已有假设在哪一步失效都有记录，不能据此推断所有可能的生成方法均无效。

## 07　机器与论文交付

|项目|状态|
|---|---|
|[新机验收](../rebuild_report/Final_Rebuild_Decision.md) · [运行指南](../rebuild_report/NEW_MACHINE_QUICKSTART.md)|冻结标签 new-server-rebuild-20261210-v2，提交 2d6997998dbd9abfc72d74a716874d48c7a516f9。PUBLIC_CPU_REBUILD_GO。代码、CPU/GPU 环境、小规模链路均 READY。三份权重完成 CPU 生成，4090 完成 10 条请求。8→3 流程有 8 份合理 CIF、6 个唯一结构、选出 3 个。|
|[原始结果复算](../rebuild_report/P410_Reproduction_Status.md) · [剩余限制](../rebuild_report/Remaining_Blockers.md)|已复算 P116、P406、P410 和重建 12 张图、15 张表。原正式全量队列在新机从头重跑仍为 NOT_RUN。跨机单例结构匹配通过但 CIF 字节不同，完整作者 Alex-20 包仍缺认证副本。|
|P410 固定资源服务重放|A0 → A3 合理唯一 70.50 → 52.92 份/分，152 秒预算 176 → 138 份。与后续 I11 真实冷启动、另一固定基线和样本协议分开列示。不能写成整套冻结系统在所有协议下均提速。|
|[R2 PDF](../thesis-r2/thesis_revision2.pdf) · [Word](../thesis-r2/thesis_revision2.docx) · [LaTeX](../thesis-r2/thesis_revision2_latex.zip) · [完整包](../thesis-r2/thesis_revision2_complete.zip)|原稿与证据矩阵已恢复，新机可重编译 81 页。R2 未改动，R3 暂缓。新实验不自动并入 R2 的主张。|

## 08　目前可以怎样组织毕设

**若允许一个核心算法与一个应用方法。** 已有较完整的实证链。C2 说明受限生成如何提高可重构性，D4 说明在质量约束下如何选择同组成的多个解。B3 和 I11 分别支撑数值一致性与系统执行。明确写出 D4 的成熟算法来源、I11 的强基线消融以及 P410 负结果。能否按此认定由学位要求和导师决定。

**若必须有两项独立原创算法。** 第二项仍缺关键证据。至少需要明确区别于成熟方法的机制，在公平强对照下由消融证明增量，再用未参与筛选的组成、多种子验证真实质量、预算和最终交付。原系统门槛不变，新研究的独立正式标准仍待确认。

**当前建议。** 暂停沿旧方法增加模块或调整接受阈值。若继续属性偏好问题，先找同配方、同计算设置、确有结构和双属性变化的新增标签，验证能否在未见组成上超过普通回归和组内打乱对照。达到这一前提才能判断是否值得花费独立验证预算。本次只整理与核对历史证据，未开启新训练、GPU 实验、B3 队列或新批次。
