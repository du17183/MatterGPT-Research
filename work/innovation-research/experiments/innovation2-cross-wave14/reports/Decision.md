# 第十四轮　冻结模型的声明顺序似然

同起点声明置换只在预计首边覆盖增加并且备选声明的平均全词表对数似然增益低于旧开发冻结中位数时启用。信息来自正常提示预填，候选仍固定六条，B3 固定三个。原第 1、2、5 槽和各自随机带保留。固定共享快版保留原三候选／三槽。

| 新开发组 | 固定共享 CIF／s | 原六候选 CIF／s | 似然门控 CIF／s |
| --- | ---: | ---: | ---: |
| A | 20／11.028 | 21／11.517 | 21／12.226 |
| B | 20／11.331 | 20／11.272 | 21／12.164 |
| C | 17／11.631 | 17／11.772 | 22／12.537 |

合计交付 **58 → 64（+10.34%）**，合理数保持 69，联合属性命中唯一数 **36 → 40**。16 个组成启用置换，46 个实际改变声明的提议中 18 个占 B3 槽。零已完成提议被废弃。冷启动到 D4 由 34.560 秒增至 36.927 秒，合理唯一吞吐 **100.69 → 103.99 份/min（+3.27%）**。若维持已观测交付，要严格通过 5% 开发吞吐门槛，合计耗时必须小于 36.320 秒，当前差约 0.607 秒。相对固定共享快版合计吞吐约 +3.35%，收益集中于 C 组，不能用合计代表六个正式组。

**STOP，保留候选算法。** 正式六组未启用。第十五轮只变更曾独立验证过的等价启动，使用真正四臂在新组成隔离耗时成本。 [50项似然筛选](Search_50.md) · [4090完整结果](../raw/audit-dev.json) · [下一轮延迟敏感性](../../innovation2-cross-wave15/raw/screen.json)

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave14
export CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/screen_fit.py"
python3 -B "$exp/src/audit.py" dev
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
```
