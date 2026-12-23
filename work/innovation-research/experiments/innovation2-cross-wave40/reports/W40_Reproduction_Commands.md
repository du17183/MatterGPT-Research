# W40　复现命令和证据位置

从恢复工作区根目录执行。W40 是独立的本地 Git 分支 w40-ablation。GPU 开始前执行版本记录在 raw/experiment-commit.txt，最终分析版本另记录在 raw/final-commit.txt。config 目录包括实验前门槛、六个开发组、三套冷启动 Seed、配对臂次序与只封存未执行的正式组成。重跑使用已封存的名单。源冻结版本、环境和 R2 校验各有独立收据。

## CPU 与历史核对

```bash
root=work/innovation-research/experiments/innovation2-cross-wave40
cpu=slices-inverse-generation/.venv-rebuild/bin/python
python3 -B "$root/src/historical.py"
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -B "$root/src/cpu_validate.py"
python3 -B "$root/src/cpu_report.py"
```

## RTX 4090 开发消融

CPU Gate 通过后才运行完整消融。脚本检查同卡是否有别的研究计算进程，保留系统常驻桌面传输服务。复现实验使用 repeat01 前缀，已归档的 live 收据保持原样。复现如只需重新评分，使用下段 CPU 命令。

```bash
root=work/innovation-research/experiments/innovation2-cross-wave40
bash "$root/src/run_ablation.sh" repeat01
```

历史 B 组的额外生成重放只核验序列和三槽路由，与消融分开执行，不执行新的 B3，不进入开发估计。

```bash
root=work/innovation-research/experiments/innovation2-cross-wave40
bash "$root/src/replay_w37_generator.sh"
```

## 数据与报告复算

```bash
root=work/innovation-research/experiments/innovation2-cross-wave40
cpu=slices-inverse-generation/.venv-rebuild/bin/python
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -B "$root/src/analyze.py" live
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -B "$root/src/cross_e3.py"
python3 -B "$root/src/reports.py"
(cd "$root" && sha256sum --quiet -c W40_SHA256SUMS)
```

原始逐候选在 raw 下各臂的 generate/proposal-ledger。按组成的阶段时钟、选槽与交付收据在各臂的 pool 子目录。跨臂三维匹配只读取已有 CIF。CPU 初期负测试中的外部词表索引和 no-op 夹具错误已更正，保留早期迹线。完整 CPU 报告只计通过锁定准则的最终回放。
