# 结论与证据边界

| 可写结论 | 证据 | 需要限定 |
|---|---|---|
| P96 的三个实际瓶颈是 L-BFGS-B、GFN-FF、OAM-S | [84 个真实样本逐阶段](../P314_p96_source_and_runtime_audit/P314_Stage_Timing.csv) | 选样主动覆盖慢和失败，比例限于样本与代码运行环境 |
| 保序根路径共享降低完整重建耗时并复现 CIF | [36 对确认](P337_Independent_Confirmation.csv) | 快组 CI 跨 0，P6 子程序对比速度 CI 跨 0 |
| 路径重排可改变优化分支 | [N/R/M 收据](confirmation/summary.json) | CIF 身份差异本身不能判定物理质量差异 |
| 原生 PBC GFN-FF 不能直接替换冻结有限目标 | [6 组实际入口](../manifests/direct_periodic.csv) | 局部匹配键数与目标偏差，未推进端点 |
| CIF 和诊断是可复现性合同 | [质量表](P337_Quality_Guardrails.csv) | 没有新增电子结构实验，不能写成 DFT 质量证据 |
| 本批未发现独立第二点 | [裁决](P337_GO_STOP_Decision.md) | 结论限于所测机制和护栏，保留实现阻断和未明确项 |
