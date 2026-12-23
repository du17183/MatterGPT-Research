# 第九轮　首词元门控的 4090 实测

原声明预填后读取首个 C2 合法动作的 Top-p 支持比例。小于 0.50 才替换后三个声明，否则保留原六候选。置换只重复提示预填，六个最终提议共享各自原来的随机带。没有另外生成自由词元。固定共享快版保留实际三提议／三 B3 槽，原六与试验臂均为六提议／三 B3 槽。

| 新开发组 | 固定共享 CIF／s | 原六候选 CIF／s | 首词元门控 CIF／s |
| --- | ---: | ---: | ---: |
| A | 17／10.273 | 20／10.754 | 20／11.882 |
| B | 18／11.585 | 20／12.138 | 20／12.797 |
| C | 18／11.318 | 19／11.800 | 19／11.856 |

合并 24 个新组成，原六候选和门控均交付 59 份，冷启动至末次 D4 合计由 34.693 秒增至 36.534 秒，吞吐 **−5.04%**。合理总数均为 70，两项属性同时命中的唯一交付均为 30。三个组成触发，共置换九槽，九条均未进入 B3。没有废弃已经完成的提议。旧组成回放的增益未能迁移。

**STOP。** 正式六组封存。下一轮将原视图和备选视图放在同一次预填中，计算元素对／自环的预期覆盖增量，复用初始 KV。 [CPU 的 50 项筛查](Search_50.md) · [4090 原始审计](../raw/audit-dev.json) · [第十轮锁定规则](../../innovation2-cross-wave10/config/rule.json)

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave9
export CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=slices-inverse-generation/.venv-gpu/bin/python
"$py" -B "$exp/src/prefill_screen.py"
"$py" -B "$exp/src/select_rule.py"
python3 -B "$exp/src/audit.py" dev
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
```
