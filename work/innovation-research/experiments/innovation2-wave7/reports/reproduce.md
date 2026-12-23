# 复算本轮结果

以下命令从 `innovation2-wave7` 目录运行，按现有原始收据重建汇总。核验过程中会读入实际 CIF 进行 SHA256 比对。它们不会再次启动模型。先核验清单，再运行复算以避免覆盖原始汇总。

```bash
sha256sum -c SHA256SUMS
python3 -B src/assess_arithmetic.py .
python3 -B src/audit_staged.py .
python3 -B src/audit_grouped.py .
python3 -B src/audit_fenced.py .
python3 -B src/audit_first_delivery.py .
for i in 357 359 360 361; do
  python3 -B src/audit_runtime_policy.py . "$i"
done
```

RTX 4090 实际生成入口在 `src/adaptive_arithmetic.py` 和 `src/grouped_device.py`。各 `src/run_*.sh` 保留在线流水线的种子、运行次序、固定 CPU 核和 GPU 配置。重新生成原始收据时使用新的实验输出目录。独立数据通过 `src/audit_rosters.py` 比对恢复数据的测试集、训练集的约化组成和实验清单。调度 357 沿用生成质量试验的组成，压缩完整交付 361 沿用 CPU 调度试验 360 的组成。两者均使用新的随机流，组成此前未用于相应待测方法的训练或选择。

[主要裁决](decision.md) · [数据隔离校验](../raw/all-rosters-audit.json) · [50 项台账](../config/assessment.tsv) · [追加复验](../config/follow-on.tsv)
