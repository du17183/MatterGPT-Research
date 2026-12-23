# 学习式刷新控制的闭环评价

40 个开发组成完成热求解，其中 12 个开发组成另行执行完整 P96，冷网络加载、安全判断与 B3 回退均入账。三个种子热服务总时间取中位。各模型按同组成配对。

| 模型 | 40 组 Stage 2 秒 | 推理秒 | 完整 P96 配对 | 相对解析 TRF 降时 |
| --- | --- | --- | --- | --- |
| Logistic | 1.2349 | 0.1820 | 12 | -41.88% |
| ExtraTrees | 8.7441 | 7.3238 | — | — |
| MLP | 1.3241 | 0.2058 | 12 | -16.41% |
| GRU | 1.4962 | 0.3704 | 12 | -31.97% |
| Transformer | 1.5479 | 0.4248 | 12 | -21.09% |

固定周期对照 deep_p8 的热 Stage 2 为 1.0036 秒，B+C 规则为 1.0270 秒，全量解析为 0.8930 秒。单决策 CPU/GPU 中位数为 MLP 189/408 µs、GRU 457/686 µs、Transformer 564/1007 µs。设备时长包含数据拷贝及回收。Transformer 在真实闭环比 MLP 和 GRU 慢，所测学习控制器未超过最强成熟参考，停止晋级。模型中间分类或后悔指标不能替代完整求解成本和质量。

[热闭环逐组成](development/Controller_Closed_Loop_Per_Composition.csv) · [实际入口](development/full_learning/Paired_Results.csv) · [单次设备推理](models/inference_devices.csv)
