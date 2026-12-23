# 多阶段协同解码的复现

所有命令从工作区根目录运行。开发组使用封存的 roster 和 seed 文件。新计时采用独立目录，原运行证据保留。GPU 实验需从能访问 RTX 4090 的终端串行运行。三种子按照预先固定的交错顺序运行三个实验臂。

```bash
root=work/innovation-research/experiments
for wave in 31 32 33 35 36; do
  bash "$root/innovation2-cross-wave$wave/src/run_dev.sh" repeat01
done
```

以上运行将生成各轮的 raw/audit-dev-repeat01.json。重新运行的结构和预算可按账本核验。用时包含进程启动、GPU 生成、原生检查、B3、P0/ALIGNN 和 D4 的流水线重叠以及排队波动。

```bash
root=work/innovation-research/experiments
python3 -B "$root/innovation2-cross-wave31/src/attribute_w27.py"
for wave in 31 32 33; do
  slices-inverse-generation/.venv-rebuild/bin/python -B "$root/innovation2-cross-wave$wave/src/screen.py"
done
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp slices-inverse-generation/.venv-rebuild/bin/python -B "$root/innovation2-cross-wave34/src/first_departure.py"
for wave in 35 36; do
  env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp slices-inverse-generation/.venv-rebuild/bin/python -B "$root/innovation2-cross-wave$wave/src/screen.py"
done
```

开发报告按 CIF 数量求和除以分组墙钟秒数求和得到合并吞吐。正式六组仍分别判定。开发数量与吞吐门槛使用等预算原六候选；固定共享快版使用已冻结的历史配置，也是正式门槛使用的基线。每个实验臂的候选数、三个 B3 请求、原生结果、交付结果和候选随机种子保存在各轮 raw 目录。初次失败进程的故障日志位于第 32 轮技术重试目录。

[第 31 轮原始统计](../raw/audit-dev.json) · [第 32 轮原始统计](../../innovation2-cross-wave32/raw/audit-dev.json) · [第 33 轮原始统计](../../innovation2-cross-wave33/raw/audit-dev.json) · [第 35 轮原始统计](../../innovation2-cross-wave35/raw/audit-dev.json) · [第 36 轮原始统计](../../innovation2-cross-wave36/raw/audit-dev.json)
