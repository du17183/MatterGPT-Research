# P96 几何重建与 B3 验收

**READY。** 官方入口对封存 P406 请求和本机 seed 9301 的新 C2 SLICES 各运行四臂，合计写出 8 个通过几何验收的真实 CIF。

| 输入 | 合同 | D01 与 B3 的物理评价次数 | 目标、梯度和求解轨迹 | CIF 字节 | 结构匹配 |
| --- | --- | ---: | --- | --- | --- |
| P406 封存请求 | Native | 247 / 247 | 一致 | 一致 | 通过 |
| P406 封存请求 | Hard | 247 / 247 | 一致 | 一致 | 通过 |
| 本机 C2，HoGeIr | Native | 285 / 285 | 一致 | 一致 | 通过 |
| 本机 C2，HoGeIr | Hard | 285 / 285 | 一致 | 一致 | 通过 |

P96 执行策略 4 原生校验、Stage 1 拓扑嵌入、GFN-FF 目标构建、Stage 2 有界 L-BFGS-B、NequIP 精修和几何验收。四个同机配对均报告 `CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH`。

在新旧机器复跑同一 P406 封存请求时，原生周期图证书一致。最早可定位差异出现在 Stage 2 开始前的初始坐标及变量边界，随后目标与轨迹哈希出现差异。输出 CIF 在旧机与新机之间的字节不同，以 pymatgen StructureMatcher 匹配为同一结构，归一化 RMS 约 **1.34×10⁻⁵**。新机单例耗时存于各自收据。

[封存请求](evidence/p96-archive-parity.json) · [跨机结构差异](evidence/p96-cross-machine-geometry.json) · [新生成结构](evidence/p96-fresh-c2-metrics.json)
