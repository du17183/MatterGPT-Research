# 原子声明置换复验总表

## 旧 B 组的具体损失

JVASP-79050 的原第 5 条候选使三份交付彼此不同。原后三槽无条件置换后，第 5 条改为两个连通分量且绕行秩为 2，没有进入 B3；最终替入的第 4 条与原第 1 条为同一三维结构。原第 5 条与第 2 条直到第 25 个自由词元才分叉。保持物理起始原子不变后，该组成其余原子均同元素，自动保留原六候选。 [完整的 B 组收据](../../innovation2-cross-wave7/reports/Trigger_Decision.md)

## 新组成的 RTX 4090 对照

每轮分别封存 24 个开发组成、三个随机种子。各报告保留本轮固定共享快版的真实三候选／三 B3 槽数据。原六对照和置换试验均六候选／三 B3 槽。表中吞吐是冷启动至最后一次 D4，按总交付除以总耗时，与当轮原六对照比较。

| 轮次 | 方法 | 合理唯一 CIF | 交付变化 | 吞吐变化 | 合理／联合护栏 | 开发结论 |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 7 | 商图门控 · [第7轮证据](../../innovation2-cross-wave7/reports/Trigger_Decision.md) | 57 → 57 | +0.00% | -4.93% | 通过 | STOP |
| 8 | 双视图前缀 · [第8轮证据](../../innovation2-cross-wave8/reports/Decision.md) | 62 → 64 | +3.23% | -1.99% | 通过 | STOP |
| 9 | 首词元支持比例 · [第9轮证据](../../innovation2-cross-wave9/reports/Decision.md) | 59 → 59 | +0.00% | -5.04% | 通过 | STOP |
| 10 | 同批预填的首边覆盖 · [第10轮证据](../../innovation2-cross-wave10/reports/Decision.md) | 59 → 59 | +0.00% | -5.25% | 通过 | STOP |
| 11 | 第 5 槽保护与置换入槽 · [第11轮证据](../../innovation2-cross-wave11/reports/Decision.md) | 54 → 53 | -1.85% | +4.87% | 未通过 | STOP |
| 12 | 同一物理起点的声明置换 · [第12轮证据](../../innovation2-cross-wave12/reports/Decision.md) | 56 → 60 | +7.14% | +2.53% | 未通过 | STOP |
| 13 | 更严格的首边碰撞门控 · [第13轮证据](../../innovation2-cross-wave13/reports/Decision.md) | 57 → 58 | +1.75% | -2.48% | 通过 | STOP |
| 14 | 声明顺序的条件似然 · [第14轮证据](../../innovation2-cross-wave14/reports/Decision.md) | 58 → 64 | +10.34% | +3.27% | 通过 | STOP |
| 15 | 似然置换与等价启动 · [第15轮证据](../../innovation2-cross-wave15/reports/Decision.md) | 56 → 56 | +0.00% | -0.06% | 未通过 | STOP |
| 17 | 跨视图首动作校准 · [第17轮证据](../../innovation2-cross-wave17/reports/Decision.md) | 56 → 61 | +8.93% | +5.13% | 通过 | GO |
| 19 | 整段提示预填 · [第19轮证据](../../innovation2-cross-wave19/reports/Decision.md) | 63 → 66 | +4.76% | +0.43% | 通过 | STOP |

表内已归档 111 次预算合规的开发冷启动至 D4 运行，第七轮修正前的先导未计。完成的正式组总计 6。正式验收要求相对于固定共享快版六组逐组严格超过 10%。

[第十七轮正式六组](../../innovation2-cross-wave17/reports/Formal_Results.md) · [第十六轮胞元代表检查](../../innovation2-cross-wave16/reports/Decision.md) · [第十八轮位移校准上界](../../innovation2-cross-wave18/reports/Decision.md) · [第二十轮首边联合解码上界](../../innovation2-cross-wave20/reports/Decision.md)

C2、B3、E3、D4、原 checkpoint 和 R2 保持冻结。没有训练，R3 暂缓。各轮目录保存封存组成、规则、原始统计、运行脚本和 SHA256 校验。
