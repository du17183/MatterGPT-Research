# 主张可用范围

| 主张 | 证据级别 | 文件 |
| --- | --- | --- |
| 冻结 I16 已经从单一前缀预测完整图统计 | 直接核查，旧模型和曲线逐位重演 | P247_I16_Reproduction 和 i16_replay_receipt |
| 原 I16 的预测位置由完整边数决定，且 ln_f 条件槽偏移一个位置 | 源码与截断验证直接核查 | P247_I16_Reproduction、原模型 model.py、原 invariant_pilot.py |
| 三类周期计数可按真实前缀严格累计 | 1,152 条逐行连接，96 组合和 480 分类变换 | P247 Invariant Definitions、Transforms |
| 隐状态对边数胜过置乱，但没有超过便宜的部分图基线 | 384 互异开发组成的配对推断 | P250_Composition_Control.csv |
| 该 PFGP 改善最终 CIF、性质、多样性或效率 | 未核查，P248–P250 未启动训练或新生成 | 各阶段 NOT_RUN |
| 周期图统计是该领域首次使用 | 未核查，原论文及 I16/P54 有相关先例 | P250_Literature_Novelty_Audit.md |
