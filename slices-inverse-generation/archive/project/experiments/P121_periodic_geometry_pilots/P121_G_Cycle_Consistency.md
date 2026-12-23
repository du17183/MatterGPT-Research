# P121-G 独立硬边重提取与周期图回环

**STOP_AS_SOLE_LOSS。** CPU 墙钟 83.627 秒，GPU 0。

## 算法与对照

用固定 EconNN（tol=.2、cutoff=10 Å）从真实 CIF 和旧 Stage 2 重提边，再对带元素周期图用精确 E2。候选软边项用 \(\mathrm{mean}\ \mathrm{softplus}((d-3Å)/0.25Å)\)，对 log-晶格尺度做一步梯度；另作原晶胞 0.4 倍压力对照。独立于软目标计算最短 PBC 距和体积，避免以同一个损失充当物理护栏。该软项没有对非边或空间尺度施加约束，测试用于查出失效模式。

## 先定判据

硬 E2 与独立几何均需守住；不因为软回环损失下降而放行正式训练。

## 数据与结果

软损失下降同时缩短最近接触 64 例。下表的 E2 是重提独立图与原图的证书结果。

| 来源 | 精确 E2 统计 |
| --- | --- |
| reference | {'EQUAL': 64} |
| soft_step | {'EQUAL': 64} |
| stress_shrink | {'EQUAL': 64} |
| native_Stage2 | {'DIFFERENT': 23, 'EQUAL': 41} |

[逐晶体回环证据](data/G_cycles.csv) · [机器记录](data/G_decision.json) · [Pilot 合同](manifests/pilot_contract.md)。
