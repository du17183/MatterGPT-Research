# Q09 CPU 复现与证据校验

## 校验输入和输出

从 MatterGPT 工作根目录运行。固定源版本为 `new-server-rebuild-20261210-v2`。公开 MP‑20 训练 CSV 已取回并放在实验的 `data` 目录，SHA256 与 P81 原版本相同。三个审计使用恢复工作区中现有的历史 Q01/Q07/Q08 与冷启动原始收据。

```bash
q09=work/innovation-research/experiments/innovation2-q09
py=slices-inverse-generation/.venv-gpu/bin/python
(cd "$q09" && sha256sum -c reports/EVIDENCE_SHA256SUMS)
(cd "$q09" && sha256sum -c config/SOURCE_SHA256SUMS)
(cd outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
(cd slices-inverse-generation/local_runs/run-fetch-resumed/assets/weights && sha256sum -c SHA256SUMS)
```

## 计算

全部用 CPU。将 CUDA 可见列表置空。Python 环境名称沿用项目本机路径。可按本机核心布局改 `taskset`，保持运行参数和源码版本即可核对生成内容。重编码程序写入带 `candidate` 的行清单；词元审计程序仅在哈希命中时独立输出 `certified` 的行或抽样带。

```bash
export CUDA_VISIBLE_DEVICES= SLICES_DEVICE=cpu OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR=/tmp/q09-mpl
mkdir -p "$MPLCONFIGDIR"
Q09_CPU_WORKERS=14 taskset -c 0,2,4,6,8,10,12,14,16-23 \
  "$py" -B "$q09/src/recovery.py" > "$q09/raw/recovery.log" 2>&1
Q09_CPU_WORKERS=12 taskset -c 0,2,4,6,8,10,12,14,16-23 \
  "$py" -B "$q09/src/audit_tokens.py" > "$q09/raw/token_audit.log" 2>&1
"$py" -B "$q09/src/representation.py" > "$q09/raw/representation.log" 2>&1
"$py" -B "$q09/src/throughput.py" > "$q09/raw/throughput.log" 2>&1
```

认证文件、候选重编码行、逐图距离、逐组成预测、冷进程索引、历史时钟、训练哈希和质量审计均在对应 `data`、`raw` 目录中。`recovery.log` 和 `token_audit.log` 的本机库诊断文字可能随环境或并发变化，其他计算产物保留可重验的结构化值。报告中的训练行级缺证不由重新计算日志解决。

[恢复程序](../src/recovery.py) · [Token 审计](../src/audit_tokens.py) · [表示复核](../src/representation.py) · [吞吐复算](../src/throughput.py) · [证据校验清单](EVIDENCE_SHA256SUMS) · [历史输入校验清单](../config/SOURCE_SHA256SUMS)
