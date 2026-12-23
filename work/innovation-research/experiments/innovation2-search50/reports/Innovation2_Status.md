# MatterGPT/SLICES 第二创新点筛选

I07 是目前获得保留组验证的首选候选，方向为多条件晶体续写的双流 Transformer 分支缓存共享。现有论文第二创新点继续采用 B3。50 项候选逐一登记。原型、复评、数据受限和仍待实现的部分均在同一总表记录。

## I07 的实测结果

时间用每个组成内配对比值的中位数，再取组成间中位数。区间由组成级 bootstrap 给出。固定预留与弹性预留均使用同一原始 C2 逻辑和相同随机带。初期误开梯度记录的计时从下面的报告口径移除，原始记录存档。完整生成含缓存分配、合法约束、采样和原生解析，P96 与 D4 另行核验。

| 工作负载 | 物理 KV 上限 | 对照 | 配对一致 | 墙钟倍率及 95% 区间 | KV 占用中位减少 |
|---|---:|---|---:|---:|---:|
| 后段续写，固定预留 | 320 MiB | 共享预填、独占 KV | 528/528 | 1.456× [1.061, 1.729] | -0.6% |
| 后段续写，固定预留 | 512 MiB | 共享预填、独占 KV | 528/528 | 1.017× [1.010, 1.028] | 23.4% |
| 后段续写，48-token 弹性预留 | 160 MiB | 相同弹性预留、独占 KV | 880/880 | 1.348× [0.990, 1.744] | 43.6% |
| 后段续写，48-token 弹性预留 | 320 MiB | 相同弹性预留、独占 KV | 880/880 | 0.996× [0.991, 1.010] | 52.4% |
| 后段续写，48-token 弹性预留 | 512 MiB | 相同弹性预留、独占 KV | 880/880 | 1.002× [0.991, 1.007] | 52.4% |
| 组成起步，固定预留 | 512 MiB | 共享预填、独占 KV | 528/528 | 0.986× [0.961, 1.001] | 3.6% |

固定 320 MiB 对照因需要拆批，实际峰值字节已受上限约束。向量组共享的字节收益以同批容量的 512 MiB 试验和相同 48-token 弹性预留的试验为准。160 MiB 属于压力扩展，计时区间跨越 1。所有结果来自一张 RTX 4090 和一个冻结教师权重，11 个组成为本轮开发组之外的本地保留组。

真实 P96 配对后，12/12 终止类别一致，10 对 CIF SHA 一致，2 对返回同类参数化结构族。此处采用抽样复核，指标分母为实际进入该审计的请求。

## 在线交付

- 独占缓存、生成完成后重建完成 2 个实际池，合理唯一 CIF 合计 28，D4 选中唯一结构 6，完整墙钟 69.39 s。
- 共享缓存、限一池后压完成 2 个实际池，合理唯一 CIF 合计 28，D4 选中唯一结构 6，完整墙钟 69.64 s。

两臂共有 32 条生成结果配对一致。合理唯一 CIF/min 比值为 0.996。该对照同时变化了缓存和流水调度，范围为两个组成各一次。固定资源下正式 10% 合理唯一 CIF/min 门槛尚未独立确认。

## 其他候选

I13 的学生在三个种子上都改善了对教师形成能条件差分的拟合，参数为 10.95M 对 51.37M。合计生成 132 条，条件差分臂 native 117/132，教师 131/132。计算时间随组成、终止长度和模型而变。该结果支持继续研究模型压缩，生成质量没有通过替换门槛。

I16 的周期秩修补在一个开发组成上覆盖 9 个失败，两种策略均恢复 native。P96 抽查各 4 条，秩导向交付 4 份 CIF，随机修补交付 3 份。已有 P370 也用周期图失败证据组织修补。单组成和异常目标值限制了独立创新结论。

I21 用公开的 Materials Project 能量快照复算 19 个参考相图。19 个相图有完整端元，已发表同组成条目的凸包值最大复算差约 1.04e-10 eV/atom。本轮生成结构经统一口径检验的能量条目为 0。 [Matbench Discovery 数据](https://www.nature.com/articles/s42256-025-01055-1)

材料新颖性按 2,383 项可验证的本地 CIF 参考子集衡量。105 条请求中有 91 条可比较的结构末态；每个开发组成的确切同组成参考只有 1 项。91 个有效端点在松弛前后均未匹配本子库。基于完整已知库的新颖性判定尚未建立。

## 50 项逐项证据

| 编号 | 方向 | 状态 | 本轮证据 |
|---|---|---|---|
| 01 | 条件正交分支预填 | 真实生成 | 按属性流/晶系流各自合并，配对结果一致，长前缀预填约 2×，短提示近持平 [证据](../raw/001-005-rtx4090/metrics.csv) · [文献](https://arxiv.org/abs/2402.05099) |
| 02 | 逐步复用等价分支状态 | 真实生成 | 生成中按精确状态共享，真实全程收益小 [证据](../raw/001-005-rtx4090/metrics.csv) · [文献](https://arxiv.org/abs/2312.07104) |
| 03 | 条件前缀长度自适应派工 | 真实生成 | 长度和重复比例按预设阈值派工，范围内最好约 6% 墙钟收益 [证据](../raw/001-005-rtx4090/metrics.csv) · [文献](https://www.usenix.org/conference/osdi22/presentation/yu) |
| 04 | 条件流融合层的相加分解 | 真实生成 | 拆开融合矩阵按分支计算，未见独立的大幅提升 [证据](../raw/001-005-rtx4090/metrics.csv) · [文献](https://proceedings.mlsys.org/paper_files/paper/2023/hash/c4be71ab8d24cdfb45e3d06dbfca2780-Abstract-mlsys2023.html) |
| 05 | 首层条件键的注意力拆分 | 真实生成 | 首层单条件键和词键做稳定合并，独立加速不足 [证据](../raw/001-005-rtx4090/metrics.csv) · [文献](https://arxiv.org/abs/2402.05099) |
| 06 | 有限预算分支缓存重访 | 真实生成 | 缓存复用节约重访预填，探针不支持通用显著加速 [证据](../raw/006-resident/metrics.csv) · [文献](https://arxiv.org/abs/2311.04934) |
| 07 | 分支共享前缀与私有后缀 | 保留验证 | 两个流各存共享前缀，后缀按请求隔离。严格配对下，弹性对照 320 MiB 的 KV 占用中位数减少 52.4%，墙钟持平 [证据](../raw/007-reserve-elastic-inference/metrics.csv) · [文献](https://arxiv.org/abs/2309.06180) |
| 08 | 跨条件的同前缀C2合法集共用 | 真实生成 | 合法集合按已核验前缀共享，序列一致。单组成试验收益不足 [证据](../raw/007-008-split-kv-v2/metrics.csv) · [文献](https://arxiv.org/abs/2411.15100) |
| 09 | 生成状态的数值脆弱性定位 | 机制先导 | 60 条真实冻结前缀验证低精度采样边界。没有整轨迹混合精度加速证据 [证据](../raw/009-011-numerics-v2/precision_certificates.csv) · [文献](https://arxiv.org/abs/2210.17323) |
| 10 | CDF选择的充分条件验证 | 机制先导 | 基于观测误差界的 TopK/TopP/CDF 充分条件，覆盖适用的实测区间，无全模型误差证书 [证据](../raw/009-011-numerics-v2/precision_certificates.csv) · [文献](https://www.cs.cmu.edu/~quake/robust.html) |
| 11 | 定点随机带反事实配对 | 机制先导 | 共随机数的配对前缀上，实测单步词集合事件的方差 [证据](../raw/009-011-numerics-v2/common_random.csv) · [文献](https://www.cs.columbia.edu/~hgs/teaching/ais/1997/StatisticalMethodsForSimulation.pdf) |
| 12 | 双路教师压缩为单流学生 | 真实训练和生成 | 10.95M 单流学生实训。与冻结 51.37M 教师比较对数似然、生成和 native 检查 [证据](../raw/012-013-student-2000/student_metrics.csv) · [文献](https://proceedings.neurips.cc/paper/2020/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf) |
| 13 | 双流分阶段敏感度蒸馏 | 真实训练和生成 | 三种训练种子均改善形成能差分响应，但 native 数较教师少。独立晶系差分监督没有运行 [证据](../raw/012-013-reserve-4835052/student_metrics.csv) · [文献](https://arxiv.org/abs/1909.10351) |
| 14 | 双流动态深度的风险校准 | 机制先导 | 后截一/二层仅 72/84 和 69/84 采样一致。未训练动态停止风险模型 [证据](../raw/014-017-probes/014_depth.csv) · [文献](https://arxiv.org/abs/2207.07061) |
| 15 | 连续强制词的真实预填合块 | 机制先导 | 105 条真实轨迹的 8481 个采样位置单例合法集为零，连块合并的机会在此数据为零 [证据](../raw/014-017-probes/015_forced.csv) · [文献](https://arxiv.org/abs/2312.07104) |
| 16 | 物理失败的周期图证据定位 | 真实重建先导 | 同一组成的 9 个 native 失败均可恢复。4 对实际进入 P96，唯一 CIF 4/4 对 3/4，规模和合理性需另验 [证据](../raw/016-p96-repair) · [文献](https://arxiv.org/abs/2201.11227) |
| 17 | 周期事件判定的自适应重建 | 机制先导 | 整数周期秩用来优先尝试修改。未取代原 parser，无法证明等价性或全量省时 [证据](../raw/014-017-probes/016-017_physical_graph.csv) · [文献](https://arxiv.org/abs/2407.08103) |
| 18 | 动态长度成熟无填充解码 | 真实算子先导 | Torch BF16 无填充注意力在三组实测缓存片段上更快，逐步重打包后更慢。官方 FlashInfer 导入成功，内核缺 nvcc [证据](../raw/018-019-serving/018_torch_varlen_attention.csv) · [文献](https://arxiv.org/abs/2501.01005) |
| 19 | 单GPU编译条件分支路由 | 真实算子先导 | 3 组真实冻结前缀的固定位置解码结果逐位一致，捕获图单步 1.13–1.29×，无整轮 C2 加速结论 [证据](../raw/018-019-serving/019_cuda_graph_fixed_step.csv) · [文献](https://arxiv.org/abs/2411.15100) |
| 20 | 速率匹配的完整在线交付 | 真实流水线先导 | 两臂新生成 32 个配对请求，经 P96、P0、ALIGNN、D4 都交付 28 个池内合理唯一 CIF，吞吐 24.21→24.12 [证据](../raw/live-compact-bounded-corrected/runtime.json) · [文献](https://www.usenix.org/conference/osdi22/presentation/yu) |
| 21 | 冻结参考相图的标签接入 | 真实参考复算 | 154718 条已发布参考数据，独立复算 19 个组成参考凸包。候选统一口径能量 0 [证据](../raw/021-026-038-049-phase-proxy/021_external_fixed_reference_hull.csv) · [文献](https://docs.materialsproject.org/methodology/materials-methodology/thermodynamic-stability/phase-diagrams-pds) |
| 22 | 竞争相感知Transformer条件 | 标签先导 | 已构造真实竞争相输入表，暂无候选的同口径监督，模型改造未做 [证据](../raw/021-026-038-049-phase-proxy/022_competing_phases.csv) · [文献](https://www.nature.com/articles/s41586-025-08628-5) |
| 23 | 同组成竞争相配对偏好 | 数据受限 | 本轮可用的同口径生成候选 DFT 配对为零，未训练偏好模型 [证据](../raw/021-026-038-049-phase-proxy/scope.json) · [文献](https://arxiv.org/abs/2305.18290) |
| 24 | 双代理分歧的复核价值 | 代理复评 | 91 个同一对象的 P0 与 ALIGNN 预测，标出同池相对分歧，无独立标签复核收益 [证据](../raw/021-026-038-049-phase-proxy/024-025_proxy_disagreement.csv) · [文献](https://arxiv.org/abs/2308.14920) |
| 25 | 只复核近分解决策边界 | 代理复评 | 有同池靠近代理边界的测量，尚无可作判决的生成结构热力学标签 [证据](../raw/021-026-038-049-phase-proxy/024-025_proxy_disagreement.csv) · [文献](https://arxiv.org/abs/1910.12690) |
| 26 | 预算下双标签的多保真主动查询 | 代理复评 | 有等量候选代理复核排序，真实双标签主动查询未验证 [证据](../raw/021-026-038-049-phase-proxy/026-038-049_selection_replay.csv) · [文献](https://proceedings.mlr.press/v70/kandasamy17a.html) |
| 27 | 向稳定能谷的多起点比较 | 真实几何先导 | 4 个同势快照扰动重启，观察同族和收敛差异。无凸包结论 [证据](../raw/028-041-048-geometry/041-048_geometry.csv) · [文献](https://arxiv.org/abs/cond-mat/0402136) |
| 28 | 同力阈值后检低曲率 | 机制先导 | 对 BFGS 端点的 20 个独立随机方向做双步长差分，未替换求解器 [证据](../raw/028-041-048-geometry/028_directional_hvp.csv) · [文献](https://doi.org/10.1063/1.480097) |
| 29 | 离子环境键价预警 | 真实材料审计 | 实际端点做原子键价赋值，保留无法赋值分母，无独立异常标签 [证据](../raw/021-037-050-reference/029_bond_valence.csv) · [文献](https://doi.org/10.1107/S0108768190011041) |
| 30 | 同条件参考相失效诊断 | 真实参考复算 | 旧本地子集缺完整端元，公开新参考端元已补齐，候选能量口径仍无 [证据](../raw/021-037-050-reference/021-030_reference_coverage.csv) · [文献](https://docs.materialsproject.org/changes/database-versions) |
| 31 | 松弛前后新颖的转移图谱 | 真实材料审计 | 91 个端点对 2383 个已恢复 CIF 子库，没有前新后旧变化。严格限制参考覆盖 [证据](../raw/021-037-050-reference/031-037_novelty_transitions.csv) · [文献](https://www.nature.com/articles/s41586-025-08628-5) |
| 32 | 后弛豫新颖辅助Transformer | 数据受限 | 4 个开发组成观察到的 91 个可比标签为单类，未用常量标签训练辅助头 [证据](../raw/021-037-050-reference/scope.json) · [文献](https://aclanthology.org/2021.naacl-main.276/) |
| 33 | 两级结构新颖查重 | 真实材料先导 | 160 个超胞或小位移查询均保留双向匹配。PDD 排序减少准确匹配调用 238→167，计入距离计算后墙钟增加 [证据](../raw/033-pdd-full/033_pdd_ranking.csv) · [文献](https://proceedings.neurips.cc/paper_files/paper/2022/hash/9c256fa1965318b7fcb9ed104c265540-Abstract-Conference.html) |
| 34 | 周期网保留与新颖联合 | 真实材料先导 | 元素着色的周期电压图，枚举符号和轴置换并求各节点整数平移。16/16 表示变换匹配，12 个相邻真采样不匹配 [证据](../raw/034-periodic-match/034_periodic_match.csv) · [文献](https://doi.org/10.1107/S0108767303012017) |
| 35 | 局部配位相似性的连续评价 | 真实材料先导 | 原 DScribe 周期 SOAP/REMatch 在同一结构对实际计算 [证据](../raw/033-036-novelty-metrics-complete/034-036_metric_comparison.csv) · [文献](https://doi.org/10.1039/C6CP00415F) |
| 36 | 融合图最优传输的原型距离 | 真实材料先导 | 以元素和接触图路径定义 FGW 距离，以线性规划求解每步传输，实测 29 对，优化为局部解 [证据](../raw/033-036-novelty-metrics-complete/034-036_metric_comparison.csv) · [文献](https://proceedings.mlr.press/v97/titouan19a.html) |
| 37 | 严格时序快照的库外评估 | 数据受限 | 已有固定 SHA 子库和复核结果，双时点结构库与训练发行身份尚未认证 [证据](../raw/021-037-050-reference/scope.json) · [文献](https://github.com/google-deepmind/materials_discovery/blob/main/DATASET.md) |
| 38 | 稳定区间内的主动多样选择 | 代理复评 | 对现有 P96 末态用冻结 RDF 和角度指纹进行双代理窗口内的 MaxMin 选择，缺实际稳定窗口标签 [证据](../raw/038-039-selection/038-039_surface.csv) · [文献](https://arxiv.org/abs/2006.05078) |
| 39 | 原型分层的生成条件覆盖 | 机制先导 | 91 个结构末态按空间群重放覆盖，4 池都只见单一空间群。新原型规划生成未执行 [证据](../raw/038-039-selection/038-039_surface.csv) · [文献](https://arxiv.org/abs/2501.16051) |
| 40 | 原型扰动的真实成对验证 | 真实几何先导 | 实际端点受扰动后全按固定步预算精修，差异明显。新颖性仍受限于参考库 [证据](../raw/028-041-048-geometry/041-048_geometry.csv) · [文献](https://arxiv.org/abs/2605.14759) |
| 41 | 小晶胞GPMin原势对照 | 真实几何先导 | GPMin 0/4 同势收敛，首轮不可作为优化 [证据](../raw/028-041-048-geometry/041-048_geometry.csv) · [文献](https://arxiv.org/abs/1808.08588) |
| 42 | BFGSLineSearch切实对照 | 真实几何先导 | 线搜索收敛 2/4，但和 BFGS 原结构双向匹配 0/4 [证据](../raw/028-041-048-geometry/041-048_geometry.csv) · [文献](https://ase-lib.org/ase/optimize.html) |
| 43 | 条件数感知的晶胞尺度分离 | 真实几何先导 | ASE 晶胞变量缩放比较 1× 与 2×。自适应条件数派工未做 [证据](../raw/028-041-048-geometry/041-048_geometry.csv) · [文献](https://www.sciencedirect.com/science/article/pii/S0021999196956120) |
| 44 | Niggli等价胞规约后精修 | 真实几何先导 | Niggli 4/4 末态匹配，样本很小，热启动存在固定顺序影响 [证据](../raw/028-041-048-geometry/041-048_geometry.csv) · [文献](https://doi.org/10.1107/S010876730302186X) |
| 45 | 精修力汇聚的浮点可复现 | 机制先导 | 真实元素顺序反转下测得力差。原势固定精度干预未做 [证据](../raw/028-041-048-geometry/045_reordered_force.csv) · [文献](https://doi.org/10.1145/3389360) |
| 46 | 严格周期截断判定 | 机制先导 | 128 条原始邻居无需回退，36 条构造边界例触发有理数回退，全部与精确判决一致。生产势邻居路径未替换 [证据](../raw/046-cutoff-adaptive/046_cutoff_predicate.csv) · [文献](https://www.cs.cmu.edu/~quake/robust.html) |
| 47 | 轻势热启动与原势信赖域 | 真实几何先导 | 在 4 个实际起点用 S 提议、L 势能和应变检验，预热全部被应变拒绝。L 调用 41→43，无法作为加速 [证据](../raw/047-trust/047_multifidelity_trust.csv) · [文献](https://doi.org/10.1007/BF01197433) |
| 48 | 对称性约束的阶段释放 | 真实几何先导 | 原势、全程对称投影、短前段投影后释放，共 12 条真实优化轨迹 [证据](../raw/028-041-048-geometry/041-048_geometry.csv) · [文献](https://arxiv.org/abs/1808.01590) |
| 49 | 高价值候选的异构资源限额 | 代理复评 | 同预算复核计划在冻结输出上回放，尚无真实重资源复核的调度收益 [证据](../raw/021-026-038-049-phase-proxy/026-038-049_selection_replay.csv) · [文献](https://www.usenix.org/conference/osdi22/presentation/yu) |
| 50 | 生成与验证的新颖性误差归因 | 真实材料审计 | 105 条真实请求全部记账，91 条 CIF、9 原生失败、4 数值失败、1 参数化结构族 [证据](../raw/021-037-050-reference/050_terminal_ledger.csv) · [文献](https://pubs.rsc.org/en/content/articlehtml/2025/mh/d5mh00010f) |

## 复核入口

- [实验方案及数学定义](I07_Method.md)
- [50 项原始候选表](../config/candidates.tsv)
- [逐项状态表](../config/assessment.tsv)
- [按组成汇总的 GPU 对照](gpu_budget_summary.csv)
- [P96 配对重建](p96_summary.csv)
- [在线交付原始计数](live_evidence.json)
- [机器校验](verification.json)
