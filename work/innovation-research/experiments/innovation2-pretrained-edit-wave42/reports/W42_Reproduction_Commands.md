# W42 复现与归档

从恢复工作区根目录运行。新实验使用独立分支 w42-pretrained-edit。W40 与 W41 的旧数据和 STOP 原样保留。共有三套冻结 MatterGPT 权重。A2 由原 W41 路径加载编辑 checkpoint。R2 哈希独立校验。

~~~bash
w=work/innovation-research/experiments/innovation2-pretrained-edit-wave42
cpu=slices-inverse-generation/.venv-rebuild/bin/python
(cd "$w" && sha256sum --quiet -c W42_SHA256SUMS)
sha256sum --quiet -c "$w/config/frozen-components.sha256"
sha256sum --quiet -c "$w/config/w41-checkpoint.sha256"
(cd outputs/thesis-r2 && sha256sum --quiet -c RELEASE_SHA256SUMS)
~~~

复验建议从同级独立副本执行，保留封存配置并避免覆写原始证据。新副本只使用嵌套路径，依赖同一个恢复工作区和两份原运行环境。执行 GPU 之前确认 4090 没有其他研究计算，CPU 门必须 PASS。脚本使用原 GPU 解码、共享 B3 管线和 CPU 核配置。不要重新挑选组成或种子。

~~~bash
replay=work/innovation-research/experiments/innovation2-pretrained-edit-wave42-replay
mkdir -p "$replay/raw" "$replay/reports"
cp -a "$w/src" "$w/config" "$replay/"
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -Bu "$replay/src/audit.py"
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp OPENBLAS_NUM_THREADS=1 "$cpu" -Bu "$replay/src/validate.py"
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -Bu "$replay/src/validate_fallback.py"
bash "$replay/src/run_development.sh" repeat01
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp OPENBLAS_NUM_THREADS=1 "$cpu" -Bu "$replay/src/evaluate.py" repeat01
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -Bu "$replay/src/report.py"
~~~

封存源码位于 src。每个冷进程的解码记录、KV 复用收据、失败候选、选槽、B3/E3/D4 及墙钟均保存于 raw。逐组成表包括 240 条按实验臂、组成和种子记录的结果。SHA256 包含实验根目录内的常规源、配置、报告和原始文件，冻结外部链接另登记。无需重新训练任何 checkpoint。
