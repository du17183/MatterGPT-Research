# W43 · B3 算法与历史证据复核

**结论**　B3 有可独立阐述的数值算法贡献。对于冻结的 P96 Stage 2，它在受边界约束的有限差分中批量处理扰动，复现指定串行实现的点内 FP64 算术和求解轨迹，并用真实物理目标求值数提供严格预算规则。证据支持一章面向晶体重建的数值方法。现代并行有限差分的等资源实测、跨版本/跨机器的位级范围、严格预算的常规外部负载收益仍有缺口。

## 实际算法及贡献归因

设当前变量为 x∈ℝᵈ。按原 SciPy 有界单边差分生成实际可表示的坐标 x′ᵢ，以 ⅆᵢ=x′ᵢ−xᵢ 作为分母。基点只求一次，扰动点按坐标生成并批量物化几何。每行形成同一格度量、边向量、Gram 项和距离项，沿用原截止与夹紧条件。P352 的 C reducer 在每个扰动行内依原次序累计 Gram 与排斥项，保留标量幂和项表达式。构建配置关闭快速数学、内建幂替换和 FMA 合约。求值后把结果按原坐标编号回填，用 (f(x+ⅆᵢeᵢ)−f(x))/ⅆᵢ 恢复梯度。D01 树路径共享、目标函数、L-BFGS-B、边界和公差是共同基座。[差分与求解包装](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/objective_budget.py) · [批处理实现](../../../archive/project/experiments/P348_P352_structure_aware_differentiation/src/derivatives.py) · [C reducer](../../../archive/project/experiments/P348_P352_structure_aware_differentiation/src/batch_reduce.c) · [编译旗标](../../../archive/project/experiments/P348_P352_structure_aware_differentiation/src/build.sh)

两个次序各有作用。扰动行可重排，通过坐标回填恢复梯度索引。单个目标的幂实现和归约次序会影响末位，有限差分可按 1/|ⅆᵢ| 放大误差。冻结 P401 见证中 NumPy 项实现的目标差达到约 1.46×10⁻¹¹，历史步长约 10⁻⁸，放大到约 1.46×10⁻³ 的梯度分量差。W43 从 P402 原事件工件复算，572 个局部配置中，限定保序方案的 506 个配置目标与梯度均逐位一致。反转同一 C 标量项的归约顺序，独立完整求解的逐位轨迹一致数从 51 降到 0。普通 NumPy 对照本来就用顺序累加，因而现有结果不能单独把它的全部差异归因于归约。P402 的过程测试和反向 C 对照共同区分两种机制。[P401 算术见证](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P401_source_mechanism_audit/P401_NumPy_Divergence_Analysis.md) · [W43 事件复算](../raw/p402-p403-mechanism.json)

**原生停止协议**将联合 f/g 的账本转换为真实标量求值数，保留 SciPy 在原生迭代边界对 maxfun 的判断。**严格预算协议**在新 FG 开始前一次预留 d+1 条物理求值。命中缓存不新扣物理次数，实际派发按目标行计量，预算不足拒绝整次 FG，终止时保留上一接受迭代，尚无接受迭代时可保留首个完整 FG，首梯度都未获准时回报失败。异常按已执行或保守上界结算，持久日志可以恢复预算账本。冻结归档未验证恢复 SciPy 内部工作区或跨进程继续同一优化轨迹。[预算控制器](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P403_physical_evaluation_budget/P403_Budget_Controller.py) · [故障分类与修正](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/manifests/p403_cache_correction.md)

P403 的 10 份运行记录 逐事件重放。d=36 时，原生两臂均 **15,022** 次，严格 15,000 上限下均 **14,985** 次，严格 100 下均 **74** 次，严格 37 下均 **37** 次。旧联合回调反例曾把实际 15,318 次目标求值显示为 414 次外层调用并改变停止轨迹。这里的独立贡献是**目标求值计量与完整梯度提交语义**。58 个持出组成中，严格 B0 与 B3 都没有拒绝 FG，不能从主集的速度对照证明预算控制额外加速或改善结构。Native 和 Hard 相互之间也不是同一停止协议。[P400 反例](../../../archive/project/experiments/P396_P400_final_second_contribution_validation/P400_Maxfun_Counterexample_Analysis.md) · [P403 预算日志复算](../raw/p402-p403-mechanism.json)

## 计算量和边界

对一次未命中缓存的完整前向差分，串行和 B3 都需要一次基点和 d 次实际扰动求值。批宽 b 时对扰动批内核的调用为 ⌈d/b⌉，原始 B3 取 b=d。设边数 e、站点数 n、选取的 Gram 项数 m、待检查站点对数 p。按源码的稠密 Gram 物化，单批主要工作数组量级为 O(b(d+e²+m+n+p))，另有静态图数据和库工作区。点内固定顺序归约每行最多扫描 m+p 项，输出梯度的编号回填共 O(d)。几何批处理减少重复 Python 调用和数组操作开销，不改变前向差分的评价次数阶数。分块可换取较低的数组峰值，P404 的 m512 在持出上未获独立降时证据，不能由此声称进程常驻内存降低。[批化源码](../../../archive/project/experiments/P348_P352_structure_aware_differentiation/src/derivatives.py) · [反序对照源码](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/reverse_reduce.c) · [P404](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P404_adaptive_batch_memory/P404_GO_STOP_Decision.md)

## P405/P406 冻结独立样本重算

读取 58 个互异的约分组成，核对与 24 个 P402/P404 开发组成零重叠。核对 **696 份**两套协议六臂收据的原始输入 SHA、图证书、状态、优化器摘要及实际 CIF 字节。58 条全部用于 P96 单请求计时，工作进程初始化另计，7 条为参数化族，两套协议均有 51 条进入 Stage 2 和写出 CIF。置信区间由 20,000 次组成配对重采样给出，主效应为总秒数之比。

| 停止协议 | D01 串行总秒 | B3 总秒 | 降时及 95% CI | B3 轨迹／CIF |
|---|---:|---:|---|---|
| Native | 178.304 | 165.738 | 7.05% [3.30%, 10.33%] | 51/51、51/51 |
| Hard | 170.936 | 162.156 | 5.14% [0.58%, 9.67%] | 51/51、51/51 |

B3 两套协议与串行分别均为 **67,146** 个物理目标求值。Native P50 从 **2.042 秒到 2.096 秒**，P95 从 **10.160 秒到 8.665 秒**，收益集中在较重请求。历史环境为 Python 3.10.12、GCC 11.4、NumPy 2.2.6、SciPy 1.15.3，主臂单请求 OpenBLAS 单线程，六个外层可用核。轨迹等价核对的是冻结求解事件、梯度和点序列摘要、终态与物理次数。独立集未逐点保留完整浮点向量。CIF 从文件读取字节直接比较。W43 使用恢复原件复算，从未重新运行 P96。[696 条审计明细](../raw/p406-all-arms.csv) · [组成持出与统计](../raw/p406-full-audit.json) · [P405 原报告](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P405_strong_baseline_confirmation/P405_GO_STOP_Decision.md)

| 历史等目标对照 | Native／Hard 相对串行降时 | 轨迹与 CIF |
|---|---:|---|
| B1 普通 NumPy 向量批 | 8.48%／6.82% | 各 23/51、24/51 |
| B2 同 C 标量项反向归约 | 8.80%／5.81% | 两套协议均 0/51、0/51 |
| B3 默认保序全批 | 7.05%／5.14% | 两套协议均 51/51、51/51 |
| B4 同语义的物化/控制改进 | 6.71%／6.87% | 两套协议均 51/51、51/51 |
| B5 m512 分块配置 | 7.60%／5.56% | 两套协议均 51/51、51/51 |

直接比较 B3 和 B1，W43 复算 Native 降时 **−1.56% [−5.46%, +2.24%]**，Hard **−1.81% [−4.82%, +1.07%]**。B3 速度点估计低于普通 NumPy。硬证据是相对串行的加速与同结果，相对普通向量化保持求解语义。B4/B5 没有可靠的独立增益门结果。

## P410 完整系统边界

以 32 个目标、三份 checkpoint、每种解码 768 个提议，重核 **1,525** 个合法重构配对。进入 Stage 2 的 **1,180/1,180** 个轨迹摘要和 **1,180/1,180** 份 CIF 字节一致。保持解码不变，B3 的历史实测重构服务降时 C0 **7.04% [4.53%, 9.44%]**，C2 **10.93% [7.67%, 13.71%]**。

| 比较 | 资源重放 CIF/min | 变化 | 152 秒内完成 |
|---|---|---:|---:|
| C0 + D01 → C0 + B3 | 70.50 → 75.68 | +7.34% | 176 → 188 |
| C2 + D01 → C2 + B3 | 46.94 → 52.92 | +12.74% | 119 → 138 |
| C0 + D01 → C2 + B3 | 70.50 → 52.92 | −24.93% | 176 → 138 |

P410 的重构服务时钟来自实际 CPU，整链用固定 10 个重构工作者、1 条模拟 GPU 服务队列、历史生成和代理费用进行静态完成重放，线上端到端字段为空。A0→A3 同时更换解码与重构，两种候选工作负载不同。最终交付由 226 提升至 263，完成全部候选的时间增加，因此单位时间下降。表内 B3 条件效应与系统整组变化各自保留。历史 #236/W 系列真实冷启动多处固定使用 B3，不能凭那些时钟识别 D01→B3 的线上边际作用。[原始服务重放复算](../raw/p410-replay.json) · [原线上字段与计时口径](../../../archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/P410_final_thesis_experiments/P410_End_to_End_Runtime.csv)

## 对独立性、可复现性和归因的追加核验

**数据范围。** 58 组来自历史 P116 的 C2 请求，按 [P401 遴选脚本](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/prepare.py) 排除旧试验、按组成去重再分开发和持出。它们相对 B3 开发持出，不主张相对生成模型训练、P116 或所有历史搜索都未见。P400 的 30 个持出与这 58 个约分组成不相交。P410 的 32 个正式目标分别与 P400 持出、P406 持出和 P406 开发重合 7、13、8 个。按目标 ID 去除并集，余下 4 个目标。C0 的 96 对 P96 服务时间 **290.306→266.861 秒**，C2 的 92 对 **330.461→300.592 秒**，相对降时 8.08% 和 9.04%。这是事后敏感性分析，4 个目标不足以支持一次新的独立验收。不能将 P410 的 1,525 个配对作为 1,525 个独立组成，也不能把不同协议和同目标重复运行当成多份独立样本。[按目标明细](../raw/p410-by-target.csv) · [独立复算](../raw/b3-lineage.json) · [原始重叠表](../../../archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/P407_evidence_audit_and_protocol/P407_Data_Overlap_Audit.csv)

**局部降时和总降时。** 同一批收据中，Stage 2 的计时 Native 为 19.766→4.753 秒，Hard 为 18.077→4.306 秒，分别下降 75.95% 和 76.18%。完整 P96 分别只有 38/58 和 33/58 条变快。扣去该段后，其余计时合计反向增加约 2.446 和 4.991 秒，成因未识别。进程 CPU 时间分别下降 7.09% 和 5.09%。这些时间包含历史记录开销，不能把差额全归因于某个几何步骤。Stage 2 的配对统计仅用有求解的 51 例。P409 的同机 12 样本各臂三次重复，先取每个样本的时间中位数再按总和计算，复得 P96 降时 **7.82% [1.10%, 13.57%]**。这类重测提供稳定性证据，不增加独立样本量。[阶段复算](../raw/b3-lineage.json) · [原 P409 计时范围](../../../archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/P409_performance_robustness/P409_Performance_Boundary.md)

**两项机制的证据不对称。** 同一确定性驱动从相同初值、边界和内部状态出发，若每轮交回完全相同的目标和梯度、停止判据及计数，下一次请求和终止决策即可逐步一致。B3 保证批行与坐标一一对应，点内的算术一致性还依赖 BLAS、编译和输入布局。P402、P405 的对照支持这个条件命题。严格预算则依赖“已计费行数（含在途）＋未派发预留不超过上限”及“完整且有限才交付”两个不变量。P409 的 100、3,000、15,000、20,000 上限分别对应 74、2,997、14,985、15,318 次真实求值，均为 **同一个** 36 维样本，D01 与保序臂在同上限下求解摘要和 CIF 一致。账本适用于每次 Stage 2 调用，不能解释为系统的三个 B3 槽或整机时限。预算属于可独立验证的正确性机制，主集零次触发拒绝，缺少独立的常态提速或质量收益。

**跨机范围。** 已有新机复建记录的同机样例中，两个输入各两套停止协议均通过。跨机封存单例在 Stage 2 前的坐标和边界已有差异，最终结构匹配，归一化 RMS 约 1.34×10⁻⁵，字节不同。当前可写同平台参考等价，不能写跨平台逐位不变。[复建原记录](../../../../../outputs/rebuild_report/P96_Smoke_Results.md)

## 历史谱系和可用原件

| 归档 | 本轮查到的证据 | 对 B3 的约束 |
|---|---|---|
| P348–352、P363–370 | 原始有序 C 归约和几何批。P370 的 B6 相对 D01 在 64 请求降时 7.51%，49/49 CIF 一致，B11 工作数组压缩未确认全程收益。[P370 结论](../../../archive/project/experiments/P363_P370_historical_reassessment/P370_GO_STOP_Decision.md) | 当时仅有工程确认。前身与 B3 共享内核，不能重复计作创新。 |
| P396–400 | 从公开逐请求表复算 30 组成，Native 降时 12.01%，Hard 10.27%，另一轻记录对照 14.04%。[逐请求原表](../../../archive/project/experiments/P396_P400_final_second_contribution_validation/P400_B_Independent_Results.csv) | 表级复算，旧 maxfun 反例是补做计量和停止验证的动因。独立于 P406，禁止挑大值代替 P406。 |
| P401–406、P407–410 | 按恢复目录原 SHA 清单校验 4,769 和 14,568 份文件，含 1,170 和 4,284 份运行收据。P402、P403、P405、P408、P409 核心数字另从记录复核。[P406](../../../archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_final_algorithm_and_thesis/P406_GO_STOP_Decision.md) | 数值方法在原范围 GO，整链 CONDITIONAL_GO，真实线上边际效应 UNKNOWN。 |
| P411–415、P416–437 | 自适应 D4 早停与成本排序未通过质量门。B16 在 12 组成对常规广播的 Native/Hard 完整降时 −1.41%/+0.06%，区间跨零。[P415](../../../archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/P415_final_contribution_decision/P415_GO_STOP_Decision.md) · [P437](../../../archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/P437_final_decision/P437_GO_STOP_Decision.md) | 均保留原 B3，未启动这些扩展的独立确认。 |
| P438–442 | 原 SHA 清单 1,483 份文件校验通过。P440 四核下 B3 跨晶体中位吞吐 34.85，对同晶体异步 9.91、动态 12.27 CIF/min。P442 判 INCONCLUSIVE。[P440](../../../archive/project/experiments/P438_P442_b3_execution_optimization/P440_parallel_perturbation_execution/P440_GO_STOP_Decision.md) · [P442](../../../archive/project/experiments/P438_P442_b3_execution_optimization/P442_GO_STOP_Decision.md) | 已研究核分配，特定内部并行方案未胜出。未见新版 SciPy workers 原生接口的受控对照。不能把它当作已经测过的同一算法。 |

W43 记录上述八个项目目录的 768 份源码、配置与报表指纹。在可取得原 SHA 清单的三套完整恢复目录中核对共 20,820 个文件。其余目录依据可用源码、表和裁决审计，缺少的完整原始事件流未宣称已逐项复核。清单一致只说明档案完整，主结论另外从实际可读的收据和 CIF 重算。[文件与校验范围](../raw/b3-file-audit.json) · [核验脚本](../src/check_lineage.py)
