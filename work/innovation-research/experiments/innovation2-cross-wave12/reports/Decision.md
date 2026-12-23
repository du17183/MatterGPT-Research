# 第十二轮　同一物理起点的声明置换

锁定原第 1 个物理原子，用冻结模型读取同一物理起点下不同声明的首个自由动作。原第 1、2、5 槽不变。第 3、4、6 槽仅在首边类别期望覆盖严格增大时使用相应声明。过程一次预填，保持同槽原随机带，没有丢弃已生成候选。旧 JVASP-79050 在固定起点后其余声明相同，生成侧自动退回原六方案。原六对照和试验各六提议／三 B3 槽，固定共享按真实三提议／三槽。

| 新开发组 | 固定共享 CIF／s | 原六候选 CIF／s | 同起点置换 CIF／s |
| --- | ---: | ---: | ---: |
| A | 16／10.318 | 18／10.620 | 21／11.417 |
| B | 15／11.033 | 15／11.058 | 16／11.463 |
| C | 21／11.439 | 23／12.075 | 23／12.390 |

相对原六候选，交付 **56 → 60（+7.14%）**，完整吞吐 **99.55 → 102.07 份/min（+2.53%）**。合理数 **64 → 63**，联合属性命中的唯一交付 **40 → 38**。54 条置换提议中 21 条实际进入 B3。若维持 60 份交付，三组合计完整时间需要严格小于 34.441 秒才到同预算吞吐门槛，本轮为 35.270 秒，相差约 0.829 秒。A 组新获 3 份。B 组新获 1 份。C 组一增一减。第十三轮单独查验这些组成的质量与排队收据。

**STOP。** 数量通过，吞吐和质量护栏未通过，正式六组仍封存。 [50项CPU筛查](Search_50.md) · [RTX 4090逐组原始审计](../raw/audit-dev.json) · [逐组成收益与耗时归因](../../innovation2-cross-wave13/raw/screen.json)

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave12
export CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/screen.py"
python3 -B "$exp/src/audit.py" dev
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
```
