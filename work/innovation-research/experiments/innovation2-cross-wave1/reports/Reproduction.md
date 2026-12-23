# 周期编辑与 4090 验证复现

从 MatterGPT 根工作区运行。CPU 阶段只为新编辑投入原数量的三个 B3 槽，余下从原封存记录读取。CPU 评估使用普通进程入口，单独报告质量。已完成的在线运行通过同一共享快版入口，使用 RTX 4090、原工作进程和两套对照。

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave1
export CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=slices-inverse-generation/.venv-gpu/bin/python
"$py" -B "$exp/src/edit.py"
"$py" -B "$exp/src/edit_joint.py"
for arm in voltage untyped typed baseline joint_voltage; do
  bash "$exp/src/run_endpoints.sh" "$arm"
done
python3 -B "$exp/src/audit.py" cpu
```

开发组、复验、独立组的顺序保存在实验配置中。运行脚本对已存在完整收据的臂直接返回。全新复验请在另一目录保留新输出，避免覆盖封存记录。RTX 4090 的 Linux 设备访问必须可用。

```bash
bash "$exp/src/run_live.sh" dev-a fixed
bash "$exp/src/run_live.sh" dev-a six
bash "$exp/src/run_live.sh" dev-a edit
python3 -B "$exp/src/audit.py" dev
python3 -B "$exp/src/audit.py" dev livefast
python3 -B "$exp/src/audit.py" formal livefast
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
```

[开发协议](../config/live-protocol.md) · [提速复验和正式顺序](../config/performance-repeat.md) · [组成与种子封存](../config/live-seal.json)
