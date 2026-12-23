# 数据与标签合同测试

发布三份 SHA 对照、源行 CIF 与 material ID 对照、全 A 组成排除和全 P116 B 排除通过。128 个候选差分对及 32 个评价组成的最低准入通过，实测 309/113。原生图检查拒绝、E3 重复和其他错误保留在 Admission_Failures.csv。第一次 A 内直接断言的失败日志保留。按照获取策略的实际代码，A0–A6 只读取已获取 y，A7 显式 Oracle。

对最终入组的 374 个组成重新执行 569 次组内双向 E3 比较，全部 DISTINCT，未见 MATCH 或 ONE_DIRECTION。逐对路径见 Within_Group_Bidirectional_E3.csv。
