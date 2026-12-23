# 核心问题索引

| 原协议编号 | 结论或读数 |
| --- | --- |
| 1–4 | 域内无损和逐原词 C2 回放已通过；预测是共享轻量且条件化的三字段头，机制有别于统计 BPE。见 [架构](../P159_Architecture_and_Encoding_Report.md)、[C2](../P159_C2_Compatibility_Report.md) |
| 5–7 | RAW 非劣未确认、D4 距离非劣未确认、双代理联合命中非劣未确认。见 [质量报告](../P159_Quality_Noninferiority_Report.md) |
| 8–12 | 历史 H20 数值、设备显存和模型 GPU 批吞吐不可独立复验；CPU 配对实测主干、内部字段与 KV 字节。见 [CPU 分段](../P159E_model_inference_efficiency/P159E_Profiler_Analysis.md)、[批吞吐](../P159_Batch_Size_Comparison.csv) |
| 13–14 | H20 真实慢因尚无设备 profiler；CPU 同批微基准已分拆，历史名义 FLOPs 下降不能当作训练加速。见 [训练](../P159_Training_Profiler_Report.md) |
| 15–17 | CPU P96 是主路径；同机 CPU 实测合理唯一与合格唯一的吞吐变化列在 [端到端报告](../P159_CPU_Reconstruction_Bottleneck.md)。H20+CPU 的至少 10% 仍无实测 |
| 18–19 | 近等长的统计 BPE 和取消字段条件的公平训练消融尚缺终点；表示边界及 C2 合法支持能够分开核对。见 [消融](../P159_Algorithm_Ablation_Results.md) |
| 20–23 | 单训练 Seed 下算法贡献尚不充分，未过正式三 Seed 的门。见 [证据等级](../P159_Claim_Evidence_Matrix.md) 与 [P160 状态](../P159_Optional_P160_Confirmation_Protocol.md) |
