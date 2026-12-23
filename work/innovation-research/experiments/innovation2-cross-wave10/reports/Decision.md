# 第十轮　单次并行预填的 4090 实测

比较原声明和置换声明的元素对及自环类别预期覆盖。同一个 CUDA batch 一次预填后决定是否使用后三槽的变体。落选时从原声明状态复制提示 KV 和 logits，原槽随机带保留。所有动作都在首个自由词元前完成。无额外自由词元、无重复预填、无已完成提议废弃。试验臂和原六候选仍是六提议／三 B3 槽。固定快版沿用历史真实三提议／三槽。

| 新开发组 | 固定共享 CIF／s | 原六候选 CIF／s | 同批预填 CIF／s |
| --- | ---: | ---: | ---: |
| A | 18／11.035 | 20／11.344 | 20／12.107 |
| B | 17／10.052 | 18／10.596 | 18／11.206 |
| C | 17／12.541 | 21／11.999 | 21／12.509 |

24 个新组成合计仍交付 59 份，完整耗时由 33.939 秒增至 35.821 秒，吞吐 **−5.25%**。合理数均为 70 和两属性同时命中唯一数均为 34。10 个组成激活 30 个置换槽，29 个通过原生检查，25 个连通且绕行秩为 3，其中只有 4 个进入 B3。生成层的新视图和下游槽位实际耦合较弱。固定共享快版合计 52 份、92.78 份/min，试验臂为 98.82 份/min。该合计比较仅作背景，独立新策略未越过同预算开发门槛。

**STOP。** 正式六组未启动。后续受保护的置换入槽实验直接检验合格生成候选能否带来新的有效交付。 [50项筛查](Search_50.md) · [逐组审计](../raw/audit-dev.json) · [跨轮候选入槽损失](../raw/admission-attribution.json)

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave10
export CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/screen.py"
python3 -B "$exp/src/audit.py" dev
python3 -B "$exp/src/admission_attribution.py"
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
```
