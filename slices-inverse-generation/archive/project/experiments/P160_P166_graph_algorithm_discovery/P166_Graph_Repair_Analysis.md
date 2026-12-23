# N18 最小编辑周期图纠错

## 适用问题与历史边界

修复已经生成但原生验证不通过的固定组成候选，给出等预算合格图产出可能性。

P153 N02 对有效结构主动局部编辑。本轮从原生 INVALID_STRUCTURE 起步，先要求 E2 真变化和冻结 C2 复验，再由 P96 与两套属性代理重新评价。 [GO_STOP_Decision.md](../P147_P153_next_generation_algorithm_discovery/N02_periodic_graph_editing/GO_STOP_Decision.md)、[README.md](../P96_component_aware_backend_repair/README.md)

## 数学模型

在固定节点元素与允许的编辑邻域内，最小化单位编辑代价。条件为 C2 回放通过、原生验证通过以及 E2 比较明确 DIFFERENT。相同几何和属性仍需重新计算。

## 算法与正确性

半径 1 比较哈希固定顺序的随机编辑、顺序 BFS、按节点覆盖/轴活动/边数排序。每例 128 次 native 验证上限。选中 E2 UNKNOWN 和 C2 回放失败均拒绝。

在搜索域内找到真实一跳修改且原图不合法，则该修复具有最少一跳编辑次数。该结论不涉及所有可能标签、所有端点组合、半径 2 或最优属性。更改边后无法继承旧 CIF 或性质标签。

## 协议

2,496 条主队列中选择 32 个原生失败的一部分，哈希固定挑 8 个。保持三种编辑规则同预算，复用原生 P96/属性代理软件环境，最后检查每条失败和成功。

## CPU 与历史结果

| 规则 | 原请求 | 候选 native 验证次数 | 修通 native+C2+E2 | 有效 CIF | 三项代理齐全 | 通过三项代理窗 | 原池内新增合格 E3 |
|---|---|---|---|---|---|---|---|
| random_edit | 8 | 151 | 7 | 6 | 6 | 0 | 0 |
| bfs_radius1 | 8 | 338 | 7 | 5 | 5 | 0 | 0 |
| bounded_priority_radius1 | 8 | 135 | 7 | 5 | 5 | 0 | 0 |

- P115 主队列的本轮可编辑范围是 32/2,496（1.28%），8 条进入试点。所有队列的生成失败保留，非本试点的几何族、未完成句子和数值失败均未强行维修。三个 arm 的 21 个原生修通记录给出 20 个异步几何请求键。P96 回收收据状况为 {'UNIQUE_CIF': 16, 'TIMEOUT': 1, 'NUMERIC_FAILURE': 4}。
- 第一轮 16 worker 冷启动触发 P96 初始化 120 秒守卫。保留全部证据。以三条 CPU lane 补做尚无收据的同身份请求，复核并复用 4 个初轮完整收据，补做 16 个键，保持正式 P96 单任务超时和所有输入。CPU 主机、脚本在计时账和日志。
- 性质条件为 P0 形成能绝对误差≤0.35 eV/atom、ALIGNN 形成能≤0.35 eV/atom、ALIGNN 带隙≤0.50 eV 的已有口径诊断。按原生组成和指纹验证，使用冻结双向结构匹配检测该编辑是否新增同池 E3。所有性质复算只用于编辑结果。正式门要求同 CPU/GPU 总成本的独立重抽和普通 Infilling，均为 NOT_RUN。
- 一跳编辑最小性仅对已找到的解成立。编辑半径、类型与组成固定。实际新结构差异、是否达到生成质量，以及等预算优势仍各有独立证据要求。


[N18_Radius1_Replay.csv](P163_N17_N18_search_and_repair/N18_Radius1_Replay.csv)、[N18_Validator_Attempts.csv](P163_N17_N18_search_and_repair/N18_Validator_Attempts.csv)、[N18_Reevaluated_Endpoints.csv](P163_N17_N18_search_and_repair/N18_Reevaluated_Endpoints.csv)、[N18_E3_Fingerprint_Comparison.csv](P163_N17_N18_search_and_repair/N18_E3_Fingerprint_Comparison.csv)

## 裁决

INCONCLUSIVE。局部编辑能修通图验证。最终需要相对同时间重抽/Infilling 的合格唯一结构收益，目前这个条件没有独立证据。
