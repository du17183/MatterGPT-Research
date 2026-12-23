# SECOND_CONTRIBUTION_NOT_FOUND

20 个新增方向均完成最低先导。裁决是 11 STOP、4 INCONCLUSIVE、2 CONDITIONAL GO、3 ENGINEERING_ONLY。CONDITIONAL GO 仅允许将 J06、J14 作为后续工程/瓶颈补证，尚没有论文第二创新点。I07 补完真实 H20，另记成本。其它五个 P290 GPU 待测方向保留原判定。

1. 独立机制。J14 的周期端点下界可向量化，J06 的低成本 mask/概率执行可拆分，皆有经典技术前驱。J09 为 PolyGraph 机制重复。
2. 最强对照。J06 对无排序 Torch 的算子收益已实测。同序 Triton 对照在两次 SSH 握手失败之后完成。 J14 对冻结优化 scalar 可复现，原生应用完整路径证据未完成。
3. 实际收益。观察到算子加速和 CPU 恢复，未确认 P96、ALIGNN、D4 合并的有意义增量。
4. 主题一致。所有方向以冻结 C2 结构化生成系统为底，论文第一创新点不变。
5. 论文适配。工程附录和可靠性分析可撰写，第二独立算法需额外证据。
6. 独立确认。J06、J14 使用本批留出的归档 P259，首次外部端点和各类整系统确认均未运行。
7. 下一批。排除普通早退、短窗 KV 压缩、通用 Plan Buffer、仅替换随机流、标准 SIMD 和仅模拟队列。优先可测真瓶颈与结构正确性问题。

[20 项比较](P313_20_Directions_Comparison.csv) · [配对差](P313_Paired_Effects.csv) · [独立确认](P313_Independent_Confirmation.csv)。
