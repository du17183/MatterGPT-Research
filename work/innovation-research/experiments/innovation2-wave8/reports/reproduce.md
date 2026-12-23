# 从原始结果核验本轮对照

以下命令在本实验目录运行。审计使用真实生成池、P96 优化收据、CIF 字节散列、代理预测和 D4 结果。不同时间参数单独保存，不参与输出等价判断。

```bash
sha256sum -c SHA256SUMS
python3 -B src/audit.py . 362
python3 -B src/audit.py . 364 --candidate tree --blocks d e f
python3 -B src/audit.py . smoke378 --candidate split --controls shared split-sync --blocks pilot --pools 4
python3 -B src/audit.py . 378 --candidate split --blocks g h i
python3 -B src/audit.py . 378rep --candidate split --blocks j k
```

实时生成及交付由同一 `src/run_panel.sh` 调度。独立板次使用配置中已有的原顺序和种子。运行时用新的结果编号，避免覆盖已有收据。预测模型从冻结包真实装载，原生校验子进程也在每次计时起点内真实启动。配置中的 C2 静态表根据冻结源码生成，不依赖候选数据。

[候选状态](../config/assessment.tsv) · [组成与数据散列](../raw/roster-seals.json) · [共享启动与调度](method.md) · [设备解码分流](device.md)
