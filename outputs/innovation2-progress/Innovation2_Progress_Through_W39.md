# MatterGPT／SLICES 创新点 2 完整进度

更新至 2026-12-12，第 39 轮归档完成。

## 当前结论

**新创新点 2 尚未达到毕设验收条件。** 周期图感知协同解码与候选路由保留为研究主题。其中最接近开发门槛的近期实现是第 37 轮的**活分支周期图多边片段交叉**。它已在 RTX 4090 上证实减少候选池的规范化周期图重复，并增加真实 D4 交付。当前证据支持作为论文研究原型或探索章节，尚不能把它写成达到系统验收的创新点。旧 R2 发布版本保留原表述，B3 继续作为各臂统一的冻结重构内核，R3 暂缓。

**已执行到第 39 轮。** 第 37–39 轮重新按独立算法机制计数，每批 50 项。合计 150 项中，113 项止于文献与本地证据准入，32 项受训练前置条件限制，3 项仅做 CPU 回放，2 项在 CPU 筛查后完成 RTX 4090 冷启动到 D4 实测。两项实测共 48 个互不重叠的新组成、每项三个种子、18 次完整运行。第 31–36 轮的 300 项属于配置和规则筛查，五项得到独立实测，不能计作 300 个独立机制。更早跨领域研究地图的 50 项含历史关闭项和实现基线，也不与新 150 项合计为已复现数。 [第 37–39 轮汇总](../../work/innovation-research/experiments/innovation2-cross-wave37/reports/Waves_37_39_Overview.md) · [第 31–36 轮汇总](../../work/innovation-research/experiments/innovation2-cross-wave31/reports/Cross_Stage_Decode_Overview.md) · [早期跨领域 50 项](../../work/innovation-research/experiments/innovation2-cross-domain/reports/Algorithm_Map_50.md)

## 统一验收口径

| 项目 | 当前执行 |
|---|---|
| 候选预算 | 实验臂和等预算主对照每组成各生成六条，提交三个 B3 槽。固定共享快版按历史真实配置生成三条，仍提交三个 B3 槽。 |
| 主指标 | 冷启动至最后一个 D4 交付的合理唯一 CIF/min。原生通过、合理结构、联合属性命中和规范化图重复另行报告。 |
| 开发门槛 | 相对同预算原六候选，合理唯一 CIF **数量与完整吞吐均须严格超过 5%**，并通过质量护栏。 |
| 正式门槛 | 固定共享快版为主基线，预封存六组分别严格超过 **10%**，每组八个组成、最多 24 份交付。 |
| 冻结与写作 | C2、B3、E3、D4、原权重沿用冻结版本。近期轮次没有启动训练。Q08–Q10 的新训练方案未放行。R2 四个发布文件通过 SHA256，R3 继续暂缓。 |

## 主线进展

| 阶段 | 已取得的证据 | 当前处置 |
|---|---|---|
| N14-DEEP 与 GPU-RECON | N14 deep_D 在外部技术验证中相对 B3 的 P96 降时为 +11.42%，相对成熟 TRF Jacobian 臂为 −7.20%。GPU-RECON 的串行 P96 中 B3 Stage 2 只占 5.7%，理想移除此段也只给出完整串行重建约 1.061× 的上限；GPU 精修还存在轨迹分叉。 | 两项均裁决 RETAIN_B3。局部新算法结果作为边界证据，未放行替换现有重构内核。 [N14-DEEP](../../work/innovation-research/experiments/N14_deep_4090/Final_Second_Innovation_Decision.md) · [GPU-RECON](../../work/innovation-research/experiments/GPU_RECON_4090/Final_Second_Innovation_Decision.md) |
| I07 与第 236 项 GPU 推理 | I07 证明特定 KV 配置有局部资源收益，真实双池交付吞吐比 0.996。第 236 项两组解码为 2.87×、3.80×，120 条配对逐词元一致。72 组成固定调度复验的合并吞吐较共享版 +11.65%，较首池触发版 +46.58%，E 组较共享版 −13.67%。 | 可保留为等价 GPU 解码和原生检查并行的工程证据。固定调度双基线逐组门未通过。 [I07](../../work/innovation-research/experiments/innovation2-search50/reports/Innovation2_Status.md) · [第 236 项](../../work/innovation-research/experiments/innovation2-236-fixed/reports/fixed236.md) |
| 周期商图六选三 | 180 对历史候选中，57 对 E3 重复。原索引边键命中 19 对，规范化图键命中 50 对。32 个独立组成上，相对固定快版合并 +8.97%，四组分别 +9.15%、+8.27%、+1.20%、+20.69%。 | 相对早期两条慢基线通过对应门槛，固定快版才是当前正式主基线。继续保留图键与六候选机制为对照。 [独立试验](../../work/innovation-research/experiments/innovation2-periodic-quotient-routing/reports/periodic-quotient-routing.md) |
| Q01 固定池 Oracle | 64 个组成真实生成并提交 384 条，枚举 1,280 种三候选组合并逐项重算冻结 E3/D4。A3 **161→165**，上界仅 +2.48%。17/64 个组成事后最优仍凑不满三份。 | 停止 Q02–Q06 仅换候选选择的路线。该上界适用于已有的候选池。 [Oracle](../../work/innovation-research/experiments/innovation2-q01-oracle/reports/Q01_Oracle.md) |
| Q07 失败归因与采样 | 池内重复造成 23 个满额缺额，合理候选不足造成 4 个；另有 4 份是 A3 到固定池 Oracle 的选择差。周期边协同调权交付 +0%、吞吐 +0.39%。温度／Top-p 对照过开发，正式只有 1/6 组过门。 | STOP。候选池的主要缺口出在生成重复或等价周期图。 [Q07](../../work/innovation-research/experiments/innovation2-q07/reports/Q07_GO_STOP_Decision.md) |
| Q08／Q09 图条件 Transformer | 17 个低产出组成中，10 个在 Top-p 截断前已有单一图类概率下界超过 50%。Z1 合并了 51.62% 的三维不同结构对，只有 2/17 个目标观察到多个可生成合理结构的 Z1 模式。D20000 的 CIF、ID、属性与抽样带已核验，只有 1,847 行原训练序列精确恢复。历史 A/J 组在假设满额交付时仍分别需约 0.11/0.41 秒的时间节省。 | 关闭当前周期图条件化及等价类训练路线，训练未放行。重编码的 D20000 可以作为另行标注的新语料。 [Q08](../../work/innovation-research/experiments/innovation2-q08/reports/Q08_GO_STOP_Decision.md) · [Q09](../../work/innovation-research/experiments/innovation2-q09/reports/Q09_Final_GO_STOP_Decision.md) |
| Q10 属性可控生成 | 已测出固定组成下条件输入会影响模型分布，但历史端点的形成能、带隙主效应区间均跨零。固定组成的 2,835 对历史训练结构中，形成能差达到 0.10 eV/atom 的为 0。 | 属性条件训练停在数据、模型设计及独立物性评价准入。 [Q10](../../work/innovation-research/experiments/innovation2-q10/reports/Q10_GO_STOP_Decision.md) |
| 固定并发的争用上界 | 固定组成与请求，48 组成、六种并发组合、72 次冷进程。每组取实测最佳只从 75.03 升到 75.27 CIF/min，合并 +0.32%，0/6 组过门。 | 停止在线控制器开发。GFN-FF 和 B3 长尾保留为计时归因，不将所有墙钟波动归于资源争用。 [争用实验](../../work/innovation-research/experiments/innovation2-contention-ceiling/reports/Contention_Ceiling.md) |
| 跨领域筛选 | 16 类方向、50 个机制，3 项做 CPU 专项核验。失败引导纠错、Medusa 草稿树、跨组成检索编辑均缺足够端点或时钟空间。 | 保留可证伪假设和文献索引。 [跨领域筛选](../../work/innovation-research/experiments/innovation2-cross-domain/reports/Cross_Domain_Decision.md) |

## 跨机制逐轮研发

- **第 1–7 轮**覆盖联合周期图编辑、精确解码、数值图证书、输入重参数化、启动复用和原生检查切片。第 1 轮联合周期位移编辑已进入六组真实验收，只有 3/6 过正式门。等预算正式交付 128→130，合计吞吐 108.81→108.96 CIF/min。 [第 1 轮正式结果](../../work/innovation-research/experiments/innovation2-cross-wave1/reports/Formal_Decision.md) · [第 6 轮进展](../../work/innovation-research/experiments/innovation2-cross-wave6/reports/Research_Progress.md)
- **第 8–20 轮**重点考查原子声明置换、真实支持内的首边校准和等价启动。第 14 轮交付 58→64，吞吐只 +3.27%；第 17 轮未校准和首动作校准分别以 +8.26%、+5.13% 的开发吞吐通过开发，正式均只在 3/6 组过门。第 19 轮并行预填产生逐词元一致的 144 条结果，相对逐词元预填节省约 1.34 秒生成调用，实际完整墙钟波动。这些结果支持工程复用和失败解释，尚不足以作为系统创新点验收。 [第 14 轮](../../work/innovation-research/experiments/innovation2-cross-wave14/reports/Decision.md) · [第 17 轮](../../work/innovation-research/experiments/innovation2-cross-wave17/reports/Decision.md) · [第 19 轮](../../work/innovation-research/experiments/innovation2-cross-wave19/reports/Decision.md)
- **第 21–30 轮**筛查中段绕行秩、短窗口、KV 移植、精确重边、概率保留和注意力掩码。五个实测机制覆盖 120 个开发组成、45 次完整 RTX 4090 运行。第 27 轮交付 58→60，吞吐 96.46→92.89 CIF/min，整轮多用 2.677 秒，解码循环只多用 0.254 秒。两份新增结构所在组成均未决定各组最后 D4 时刻。主要耗时差在关键 B3 服务和随后评价等待，尚不能断言具体运行时成因。第 28 轮也交付 58→60，吞吐仅 +0.33%，质量护栏未过。 [第 21–30 轮实测表](../../work/innovation-research/experiments/innovation2-cross-wave29/reports/Middle_Decode_Overview.md) · [第 27 轮时间线](../../work/innovation-research/experiments/innovation2-cross-wave31/reports/W27_Throughput_Attribution.md)
- **第 31–36 轮**做动态编组、采样区间重排、跨阶段随机流排列与锚保护。五个实测方案另用 120 个开发组成、45 次完整运行。第 34 轮真实冻结概率审计显示中段策略最多触及旧缺额 4 份。第 35 轮把干预提前至第 8 个自由词元，旧数据乐观空间 17 份，GPU 上交付 57→57、重复候选 24→28，吞吐 −5.18%。第 36 轮保护锚分支后交付 63→63、重复 18→18、吞吐 −5.22%。真实路径或图键变化不能替代池内去重与 D4 的实测。 [第 31–36 轮总表](../../work/innovation-research/experiments/innovation2-cross-wave31/reports/Cross_Stage_Decode_Overview.md)

## 第 37–39 轮实测与成熟度

| 轮次 | 核心算法与筛查 | 合理唯一 CIF | 相对原六候选吞吐 | 相对固定共享快版吞吐 |
|---|---|---:|---:|---:|
| 37 | 交换未结束分支的四条周期边。使用 C2 检查片段兼容性和图覆盖，再重建这一槽的 KV。 | **55→57（+3.64%）** | **+3.63%** | **+13.25%** |
| 38 | 图状态残差引导、整段似然比交换。冻结模型 CPU 分别只有 2 份和 0 份乐观增量。 | 无新实测 | — | — |
| 39 | 按可见图重复触发活槽迁移到第二份冻结权重。旧 Q01 乐观增量 12 份。 | **58→58** | **−5.83%** | **−0.48%** |

**第 37 轮当前近期首选。** 规范化周期图重复 **16→9**，26 条生成轨迹改变，12 条实际进入 B3。两份新增来自 A 组 JVASP-117693（0→1）和 C 组 JVASP-56634（2→3）。联合属性命中仍为 32 份。B 组仍为 17 份，端到端吞吐下降 8.45%。合计实测 57 份、36.487 秒；以 55 份为基线，58 份才严格跨过数量门，且交付 58 份时合计耗时须低于约 36.64 秒。本轮没有达到双门，也未进行正式六组。 [原始统计与筛查](../../work/innovation-research/experiments/innovation2-cross-wave37/reports/Decision.md)

**第 38／39 轮形成独立反证。** 第 38 轮残差引导有 33 个组成实际变更首次选择，但仅 2 个触及旧缺额；似然比方案 72 次实际检验仅接受 2 次，也没有触及旧缺额。第 39 轮真实 GPU 实测改变了 33 条候选，14 条进入 B3；图重复 31→32，整体比等预算基线多用 2.082 秒。联合属性命中多 1 份，合理唯一交付仍持平。 [第 38 轮](../../work/innovation-research/experiments/innovation2-cross-wave38/reports/Decision.md) · [第 39 轮](../../work/innovation-research/experiments/innovation2-cross-wave39/reports/Decision.md)

## 还缺的证据

1. **开发双门。** 第 37 轮确实改变了周期图重复和最终交付，但只在 24 个开发组成上看到 2 份净增量，数量及吞吐都未过 5%。
2. **独立复现和机制消融。** 需要用未参与筛选的组成复验，区分片段交叉、兼容性过滤、KV 重算和原六候选路由的贡献。要证明增量来自有效新结构，并报告 B3 服务和 D4 等待随组成的变化。
3. **正式系统收益。** 开发放行之后，仍须六个独立组各自相对固定快版超过 10%。历史正式结果中，局部编辑和声明置换都是 3/6 级别。开发池合并均值不能替代这一步。
4. **论文表述。** 可归档无训练约束解码的原型、上下界、真实配对与失败反证。实际完成验收之前，不能将这些实验表述为已稳定替换现有 R2 方案或已构成形式化创新点。

[第 37 轮 50 项台账](../../work/innovation-research/experiments/innovation2-cross-wave37/reports/Mechanism_Screen.md) · [第 38 轮 50 项台账](../../work/innovation-research/experiments/innovation2-cross-wave38/reports/Mechanism_Screen.md) · [第 39 轮 50 项台账](../../work/innovation-research/experiments/innovation2-cross-wave39/reports/Mechanism_Screen.md) · [复现命令与原始数据](../../work/innovation-research/experiments/innovation2-cross-wave37/reports/Reproduction.md) · [R2 校验清单](../thesis-r2/RELEASE_SHA256SUMS)

## 第 1–39 轮档案索引

早期“50 项”报告中既有独立候选机制，也有配置扫描。第 37–39 轮开始按独立机制核算。索引按每轮主要结论文件呈现。

| 轮次 | 主档案 |
|---|---|
| 1 | [联合周期位移编辑　六组独立验收](../../work/innovation-research/experiments/innovation2-cross-wave1/reports/Formal_Decision.md) |
| 2 | [精确草稿的 CPU 轮次审计](../../work/innovation-research/experiments/innovation2-cross-wave2/reports/Draft_Evidence.md) |
| 3 | [低秩周期编辑与三维合并归因](../../work/innovation-research/experiments/innovation2-cross-wave3/reports/Geometry_Evidence.md) |
| 4 | [原子声明置换与约束保持生成](../../work/innovation-research/experiments/innovation2-cross-wave4/reports/Orbit_Evidence.md) |
| 5 | [冻结 checkpoint 的精确恢复审计](../../work/innovation-research/experiments/innovation2-cross-wave5/reports/Cold_Start_Evidence.md) |
| 6 | [原生校验依赖切片与联合冷启动](../../work/innovation-research/experiments/innovation2-cross-wave6/reports/Native_Slicing_Evidence.md) |
| 7 | [第七轮　B 组失效归因、因果触发与 4090 关口](../../work/innovation-research/experiments/innovation2-cross-wave7/reports/Trigger_Decision.md) |
| 8 | [第八轮　双视图前缀的 4090 实测](../../work/innovation-research/experiments/innovation2-cross-wave8/reports/Decision.md) |
| 9 | [第九轮　首词元门控的 4090 实测](../../work/innovation-research/experiments/innovation2-cross-wave9/reports/Decision.md) |
| 10 | [第十轮　单次并行预填的 4090 实测](../../work/innovation-research/experiments/innovation2-cross-wave10/reports/Decision.md) |
| 11 | [第十一轮　保护原第 5 槽的 4090 实测](../../work/innovation-research/experiments/innovation2-cross-wave11/reports/Decision.md) |
| 12 | [第十二轮　同一物理起点的声明置换](../../work/innovation-research/experiments/innovation2-cross-wave12/reports/Decision.md) |
| 13 | [第十三轮　更严格的首边碰撞门控](../../work/innovation-research/experiments/innovation2-cross-wave13/reports/Decision.md) |
| 14 | [第十四轮　冻结模型的声明顺序似然](../../work/innovation-research/experiments/innovation2-cross-wave14/reports/Decision.md) |
| 15 | [第十五轮　似然置换与等价启动独立复验](../../work/innovation-research/experiments/innovation2-cross-wave15/reports/Decision.md) |
| 16 | [第十六轮　周期商图表示等价性](../../work/innovation-research/experiments/innovation2-cross-wave16/reports/Decision.md) |
| 17 | [第十七轮　跨视图首动作概率校准与正式六组](../../work/innovation-research/experiments/innovation2-cross-wave17/reports/Decision.md) |
| 18 | [第十八轮　首边平移量校准](../../work/innovation-research/experiments/innovation2-cross-wave18/reports/Decision.md) |
| 19 | [第十九轮　MatterGPT 整段提示并行预填](../../work/innovation-research/experiments/innovation2-cross-wave19/reports/Decision.md) |
| 20 | [第二十轮　首边联合解码上界](../../work/innovation-research/experiments/innovation2-cross-wave20/reports/Decision.md) |
| 21 | [第 21 轮　中段绕行秩引导](../../work/innovation-research/experiments/innovation2-cross-wave21/reports/Decision.md) |
| 22 | [第 22 轮　中段等价类内的单步碰撞分离](../../work/innovation-research/experiments/innovation2-cross-wave22/reports/Decision.md) |
| 23 | [第 23 轮　中段相似分支的短时采样窗口](../../work/innovation-research/experiments/innovation2-cross-wave23/reports/Decision.md) |
| 24 | [第 24 轮　未完成分支的 KV 状态移植](../../work/innovation-research/experiments/innovation2-cross-wave24/reports/Decision.md) |
| 25 | [第 25 轮　即将选中的第二端点冲突](../../work/innovation-research/experiments/innovation2-cross-wave25/reports/Decision.md) |
| 26 | [第 26 轮　候选自身的重复周期边](../../work/innovation-research/experiments/innovation2-cross-wave26/reports/Decision.md) |
| 27 | [第 27 轮　中段非主模态概率保留](../../work/innovation-research/experiments/innovation2-cross-wave27/reports/Decision.md) |
| 28 | [第 28 轮　Transformer 的中段注意力历史掩码](../../work/innovation-research/experiments/innovation2-cross-wave28/reports/Decision.md) |
| 29 | [第 29 轮　用已结束同胞结构引导仍在生成的候选](../../work/innovation-research/experiments/innovation2-cross-wave29/reports/Decision.md) |
| 30 | [第 30 轮　单次中段注意力混合的同一随机带界](../../work/innovation-research/experiments/innovation2-cross-wave30/reports/Decision.md) |
| 31 | [第 31 轮　按周期图相似度分组的多阶段随机流耦合](../../work/innovation-research/experiments/innovation2-cross-wave31/reports/Decision.md) |
| 32 | [第 32 轮　按周期图状态调整采样区间顺序](../../work/innovation-research/experiments/innovation2-cross-wave32/reports/Decision.md) |
| 33 | [第 33 轮　跨边内三个阶段的随机流联合排列](../../work/innovation-research/experiments/innovation2-cross-wave33/reports/Decision.md) |
| 34 | [第 34 轮　用原始冻结概率筛查首次分叉](../../work/innovation-research/experiments/innovation2-cross-wave34/reports/First_Departure.md) |
| 35 | [第 35 轮　首个窗口提前到第 8 个自由词元后的多阶段协同](../../work/innovation-research/experiments/innovation2-cross-wave35/reports/Decision.md) |
| 36 | [第 36 轮　保护周期图锚分支的多阶段协同](../../work/innovation-research/experiments/innovation2-cross-wave36/reports/Decision.md) |
| 37 | [第 37 轮筛查和开发验收](../../work/innovation-research/experiments/innovation2-cross-wave37/reports/Decision.md) |
| 38 | [第 38 轮开发筛查](../../work/innovation-research/experiments/innovation2-cross-wave38/reports/Decision.md) |
| 39 | [第 39 轮筛查与 RTX 4090 验证](../../work/innovation-research/experiments/innovation2-cross-wave39/reports/Decision.md) |
