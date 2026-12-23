# 中段无训练解码的复验进度

暂停原子声明置换和首边校准后，新增中段解码系列。试验保持各组成六个候选、三个 B3 请求。原六候选主控实际也使用六个提议，固定共享快版按历史真实三提议配置单独保留。下表开发增量相对于同预算的原六候选。

| 轮次 | 实测机制 | 合理唯一 CIF | 原六／试验 CIF/min | 完整吞吐变化 | 开发 |
| --- | --- | ---: | ---: | ---: | --- |
| 21 | 整数绕行秩引导 · [记录](../../innovation2-cross-wave21/reports/Decision.md) | 52 → 52 | 90.31／83.51 | -7.53% | STOP |
| 23 | 相似分支的短时窗口 · [记录](../../innovation2-cross-wave23/reports/Decision.md) | 58 → 58 | 93.88／86.10 | -8.29% | STOP |
| 26 | 候选内部精确周期边重复纠正 · [记录](../../innovation2-cross-wave26/reports/Decision.md) | 55 → 55 | 86.12／86.61 | +0.57% | STOP |
| 27 | 非主模态概率保留 · [记录](../../innovation2-cross-wave27/reports/Decision.md) | 58 → 60 | 96.46／92.89 | -3.70% | STOP |
| 28 | Transformer 注意力历史掩码 · [记录](../../innovation2-cross-wave28/reports/Decision.md) | 58 → 60 | 97.46／97.79 | +0.33% | STOP |

合计 120 个开发组成、45 次 4090 冷启动至 D4 运行、0 个已完成正式组。CPU 先导和运行前退出的预检均不计。

## CPU 条件上界关闭的分支

- 同一规范胞元内的中段位移分离。[第 22 轮证据](../../innovation2-cross-wave22/reports/Decision.md)
- 未完成分支 KV 状态移植。[第 24 轮证据](../../innovation2-cross-wave24/reports/Decision.md)
- 即将发生的第二端点冲突。[第 25 轮证据](../../innovation2-cross-wave25/reports/Decision.md)
- 已完成同胞图的中段约束。[第 29 轮证据](../../innovation2-cross-wave29/reports/Decision.md)
- 单步注意力概率混合。[第 30 轮证据](../../innovation2-cross-wave30/reports/Decision.md)

开发数量与完整吞吐须同时相对同预算基线严格超过 5%，且合理数和联合属性护栏保持。正式仍为六组逐组严格超过固定共享 10%。C2、B3、E3、D4 和权重冻结。核验 R2，R3 继续暂缓。
