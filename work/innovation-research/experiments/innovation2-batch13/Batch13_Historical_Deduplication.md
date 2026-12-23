# Batch13　历史算法查重

2026-12-14　|　只读审计　|　保留原实验结论

**最接近的先例是 P102 的 ICD。** 它已在完整边到达后维护带位移并查集，按分量保存整数绕行，再用 Hermite 和 Smith 标准形判断提升分量。P102 把它与 C2 做过机制比较，并明确停止作为独立创新点推进。仅把批量标准形换成小基更新，不能重新主张发现了这个验证问题。

## 查重范围

[检索脚本](src/search.py) 先校验 Batch12 已索引的 14,726 个路径与内容，再补早期归档、P15 和 Batch12 等资料。此次索引 23,106 份文件，包含 156 个 P 目录、早期档案和 93 个本地研究目录。覆盖可见的 Q01、Q07–10、W01–49 和 Batch01–12。Q02–06 只有停止决策，未找到独立执行结果。检索源码、Markdown、TSV、Shell 及指定名称的协议、登记和结果表，详细文件和关键词命中数见 [文件清单](data/history_files.csv)。[行号索引](data/history_hits.csv) 每文件每主题保留前六个片段，计数不限六个。单独复核 [15,800 个直接队列](data/pool_scope.csv)。

不遍历第三方环境、二进制权重或任意嵌套的大日志。名称、引用、提案、真正执行的实验分别判读。例如字符串 isdisjoint 会误中 DSU 搜索，C3 也可能是实验臂名。以下优先采用可核实的函数、配对结果与历史裁决。未定位同一实现只说明本地证据边界。

## 按机制核对

以下 P 路径相对 `../../archive/project/experiments`，W、Q 和 Batch 相对上一级 experiments。P15 另在 `../../archive/project/p15_20261122`。

| 先例与证据位置 | 真正计算的量与限制 | 本轮处理 |
|---|---|---|
| P10 `voltage_graph.py`，P53 `graph53.py`，P54 `probe54.py` | 整数像、选规、关系表示、HNF 与前缀关系预测。P54 在第 4/6/8/10 条边上比较度数及已见节点对等强控制 | 既有关系表征，P54 STOP。预测关系不提供完整可行性证明 |
| P15 `constraints.py`，P16 `P16_constraint_implementation_audit.md`，P30 `mask30.py` | C1 只管可跟踪覆盖与 EOS，N1/N2 分解声明上限和闭合预算。C2 约束头、元素、端点、标签及覆盖，C3 在可 EOS 边界再调用原生布尔值 | 不把原生内部状态视为 C3 已拒绝。C3 保留原 RETAIN_C2_POLICY |
| P71–73，P75 | P73 证明到首 EOS 的覆盖下界，1,500 个 C2 请求中有 34 个窗口耗尽和 145 个原生已通过的断连例。P75 有 EOS 留位修订 | 覆盖、合法 EOS 和提升连通分开。没有把旧窗口补丁装入 C2 |
| P74 `matrix74.py::subgroups`，P75，P96 `matrix_solver.py::forest_system` 和 `reconstruction_backend.py` | 保留多重边列，逐分量对基本环平移做 Smith 分解。断连商图在信息不足时返回参数族，几何入口还会检查原生求基返回值。P96 记录 199 个断连族 | A 已有实现。B3 回执与复算分量、提升分量逐项核对，提前复制入口不等于缩短优化器 |
| [P102 原裁决](../../archive/project/experiments/P102_periodic_graph_identifiability_transformer/reports/P102_final_decision.md)，`src/periodic_graph_analysis.py` | VoltageForest 使用路径压缩、势差、按大小合并，按分量保留生成元。groups_for 先 HNF 后 SNF，chronological 逐边看连通性与向量秩。计算报告已讨论小 HNF 基。物理几何唯一性另需独立观测 | A/B 的直接先例，ICD 已 STOP。本轮导入旧函数交叉核验 |
| P124 `gauge124.py`，P175 `gain179.py` | 对基变换、换代表、自镜像和多重边计算绕行子格，P175 同时报合并和分量内不变量。chart 对有界平移求差分约束 | 不能把合并秩或单一标准形当图同构，更不能代替三维结构匹配 |
| P161 `constraints166.py`，P166 N12/N13 | 固定二节点小字母表上的完成计数与预算回溯，37 个任务上缓存和 sound_rank 都为 224 次访问，秩剪枝为零。P115/P116 真实原生 rank 新证据均零 | 旧有完成界和回溯，未定位相同的整数商群最少生成元预算实现 |
| [P164 N19](../../archive/project/experiments/P160_P166_graph_algorithm_discovery/P166_Incremental_Reconstruction_Analysis.md)，`systems166.py::Forest` | 增量维护位移和独立绕行向量，删边回算。1,702 次查询全部一致，局部增量 0.0803 s，全重算 0.3549 s，只算终点 0.0472 s | B 已做。只保留线性无关行会遗漏格指数变化，不能以局部 4.42 倍推整线 |
| [P168 F01–04](../../archive/project/experiments/P167_P173_computer_science_repositioning/P173_Formal_Methods_Review.md)，`formal173.py` | F01 保留 Bézout 系数并检查双包含，160 个真图、96 合成、320 次篡改。构造加核验比直接 HNF 慢 64.1%。F02 轴支持，F03/F04 状态商与掩码编译 | C 已做且 STOP。复用 verify 提交证据，不再训练或扩展证书网络 |
| P180–184 `gfs184.py`，P185–194 | 连续追加的差分约束矩阵、负环见证、有界选规、多边事件及节点覆盖。差分约束可满足性与整数格生成是不同命题 | 不混淆增量矩阵闭包与动态 SNF。保留各自结论 |
| P247–250，P268–290 | I16 前缀到未来图辅助预测，P247 设部分图强对照。P268 的历史索引引用 F01 等 | 预测、引用不计新证明或独立复现 |
| Q01、Q07，`innovation2-routing-ablation/src/pool_selection.py` | structure 用遍历积分和叉积算分量与秩，choose 优先满足条件者，填不满时回退。Q07 已区分断连与连通低秩 | 比较已有特征可识别范围和实际进入 B3 的剩余量。Q01 的 161→165 只适用于原池 |
| Q08、Q09、Q10，W03 `relax_attribution.py`，W38-27、W39-17，W40–42 | 模式诊断、属性控制、编辑等价性、连通最大流筛查、可回滚并查集提案及片段/单边编辑。W03 对编辑前后矩阵用 HNF。W38/39 两项停在筛查 | 未把文献提案当运行结果。未重开已停的图编辑或候选路由 |
| Batch01–11 与 Batch12 `warnings_by_view.py` | 既有读出、主干等实验及路由台账。Batch12 用树势、独立向量与三阶子式最大公因数算合并秩/指数，采集原生日志 | 本轮分量化并按输入哈希核回执。P62、P63、P251–255 已覆盖的边缘似然保持 STOP |

## 仍需判断的边界

固定插边、回滚、任意删边是三种不同查询合同。未找到新主线上对任意删边维护完整 SNF 的可部署实现，但冻结生成只追加，强对照只需检查终点。没有实际删除工作量，不能用更复杂的数据结构制造贡献。剩余预算与商群生成元数的联立只保留为必要条件诊断。其[数学推导](Batch13_Integer_Lattice_Algorithm.md)和[实测增量](Batch13_Observed_Headroom.md)分列。
