# N18 最小编辑周期图纠错

| 规则 | 原请求 | 候选 native 验证次数 | 修通 native+C2+E2 | 有效 CIF | 三项代理齐全 | 通过三项代理窗 | 原池内新增合格 E3 |
|---|---|---|---|---|---|---|---|
| random_edit | 8 | 151 | 7 | 6 | 6 | 0 | 0 |
| bfs_radius1 | 8 | 338 | 7 | 5 | 5 | 0 | 0 |
| bounded_priority_radius1 | 8 | 135 | 7 | 5 | 5 | 0 | 0 |

- P115 主队列的本轮可编辑范围是 32/2,496（1.28%），8 条进入试点。所有队列的生成失败保留，非本试点的几何族、未完成句子和数值失败均未强行维修。三个 arm 的 21 个原生修通记录给出 20 个异步几何请求键。P96 回收收据状况为 {'UNIQUE_CIF': 16, 'TIMEOUT': 1, 'NUMERIC_FAILURE': 4}。
- 第一轮 16 worker 冷启动触发 P96 初始化 120 秒守卫。保留全部证据。以三条 CPU lane 补做尚无收据的同身份请求，复核并复用 4 个初轮完整收据，补做 16 个键，保持正式 P96 单任务超时和所有输入。CPU 主机、脚本在计时账和日志。
- 性质条件为 P0 形成能绝对误差≤0.35 eV/atom、ALIGNN 形成能≤0.35 eV/atom、ALIGNN 带隙≤0.50 eV 的已有口径诊断。按原生组成和指纹验证，使用冻结双向结构匹配检测该编辑是否新增同池 E3。所有性质复算只用于编辑结果。正式门要求同 CPU/GPU 总成本的独立重抽和普通 Infilling，均为 NOT_RUN。
- 一跳编辑最小性仅对已找到的解成立。编辑半径、类型与组成固定。实际新结构差异、是否达到生成质量，以及等预算优势仍各有独立证据要求。


[N18_Radius1_Replay.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P163_N17_N18_search_and_repair/N18_Radius1_Replay.csv)、[N18_Validator_Attempts.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P163_N17_N18_search_and_repair/N18_Validator_Attempts.csv)、[N18_Reevaluated_Endpoints.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P163_N17_N18_search_and_repair/N18_Reevaluated_Endpoints.csv)、[N18_E3_Fingerprint_Comparison.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P163_N17_N18_search_and_repair/N18_E3_Fingerprint_Comparison.csv)
