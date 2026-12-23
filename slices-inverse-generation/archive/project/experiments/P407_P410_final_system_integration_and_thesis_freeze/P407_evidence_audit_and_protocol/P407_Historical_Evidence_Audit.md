# 历史证据与可复用性
P15/P30 验证 C2 状态机与组件，P111 验证同池 D4，P115 检验联合框架，P116 提供分层历史外部持出和完整配对生成。冻结参照 C0=2130/3072、C2=2765/3072，差值 20.67 pp [16.93, 24.61]。P400 和 P406 控制 Stage 2 原生/严格语义。P370 的 B6 是冻结候选的早期证据。
先验目标子集，正式 32 个目标来自 P116；与本轮 Pilot 不重合。 拟合或训练没有读取 P146 Final。测试冻结权重分别检查三份 SHA。P116 endpoint_records 链接索引没有列入旧总 SHA 表；逐条核对其生成身份，逐端点以登记的 CIF/结构哈希和代理预测身份交叉认证。
| 左侧 | 右侧 | 身份单位 | 共同 |
| --- | --- | --- | --- |
| P407 pilot | P408 formal | target | 0 |
| P116 original pilot | P408 formal | target | 0 |
| P116 original test | P408 formal | target | 32 |
| P370 reserved64 | P400 held-out | exact raw SLICES | 0 |
| P370 reserved64 | P406 held-out | exact raw SLICES | 0 |
| P370 reserved64 | P408 formal | exact raw SLICES | 0 |
| P400 held-out | P406 held-out | candidate | 0 |
| P400 held-out | P406 held-out | reduced composition | 0 |
| P400 held-out | P408 formal | candidate | 7 |
| P406 held-out | P408 formal | candidate | 13 |
| P400 held-out | P408 formal | target | 7 |
| P406 held-out | P408 formal | target | 13 |
原始率、选择率、上限语义和时间来源分开。样本不可跨研究简单合并。
