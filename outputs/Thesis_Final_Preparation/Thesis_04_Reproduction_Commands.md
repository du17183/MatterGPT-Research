# 04　复现命令

## 解压后离线复算

从解压目录运行。Python 3.12.3、NumPy 2.2.6、SciPy 1.16.3 与 pandas 环境已实测。核验与统计不调用 CUDA、训练或结构求解。清单不递归包含自身，外部压缩包另有独立摘要。

~~~bash
sha256sum --quiet -c Thesis_SHA256SUMS
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 -B src/verify.py
python3 -B raw/P115/scripts/replay_p115.py
~~~

本机可用的解释器为项目根下 work/innovation-research/experiments/innovation2-b3-baselines-wave44/env/E1/bin/python。复算会从原候选池执行选择、核对逐端点文件哈希与配对区间，复核主要降时、预算和系统结果。专项更完整的重放在临时副本中执行。

~~~bash
mkdir -p build
tmp=$(mktemp -d "$PWD/build/offline.XXXXXXXX")
tar -xzf raw/B3_Special_20261218.tar.gz -C "$tmp"
(cd "$tmp/B3_Special_20261218" && sha256sum --quiet -c B3_SHA256SUMS && PY="$(command -v python3)" bash src/offline.sh)
~~~

## 完整工作区的原始收据复算

以下从 outputs/Thesis_Final_Preparation 运行。恢复资产和原始权重按相对根定位。只向新建临时目录写出复算结果。模型和两套属性环境由 src/runtime.sh 列出。

~~~bash
source src/runtime.sh
Z=$(mktemp -d "$T/build/recheck.XXXXXXXX")
"$CP" "$X/.rebuild_local/replay_original_p116.py" "$U" "$Z/p116.json"
"$CP" "$X/.rebuild_local/replay_original_p406.py" "$V/.." "$Z/p406"
"$CP" "$X/.rebuild_local/replay_original_p410.py" "$V/.." "$Z/p410.json" --p116 "$U"
"$PY" -B src/verify.py
~~~

## 真实推理操作记录

本轮已执行以下链路。仅供未来另建空副本使用，不能在归档目录直接运行，原始计时文件的存在会触发复用。复算统计不需要这一步。完整推理仍依赖原项目恢复树、上游代码、权重、NequIP、ALIGNN 和硬件。归档不是模型运行环境的镜像。

~~~bash
source src/runtime.sh
sha256sum --quiet -c config/pre.sha256
"$GP" -Bu src/c2_replay.py cpu
"$GP" -Bu src/checktrace.py
"$CP" -Bu src/eval_local.py init
touch logs/cpu.ok
bash src/gpu.sh
bash src/eval.sh
"$CP" -Bu src/paired.py new
"$CP" -Bu src/cross.py
"$PY" src/logits.py
"$PY" src/report_stats.py
"$PY" src/master.py
~~~

在不同机器上先按 src/env.sh 设置根路径；工作区层级不同时显式校准 R。抽样由 src/fix.py 产生，config/jobs.json 与 config/test_requests.json 应相同。CPU 初始化须已有冻结 NequIP 缓存和预置环境，详见恢复指南。eval.sh 中原 P96 输出不可复写。首次属性导入中断后只补做 p0、alignn、metrics，见差异清单。完整副本另需将封存的 raw/P116、raw/context、raw/i11 和 config 数据放在同名目录。

## 排版与图表

图表脚本使用 Matplotlib、NumPy、pandas、Pillow 及 Noto CJK。运行会更新输出，仅在副本执行。R2 工具使用学校类文件和 TeX Live；B3 独立稿使用 XeLaTeX 及 BibTeX。导师材料的构建依赖本机 Office 工具链，见 src/report.py、src/doc.sh、src/deck.mjs 和 src/deck.sh。

~~~bash
source src/env.sh
"$PY" figure_sources/draw.py
bash src/chapter.sh
bash src/doc.sh
bash src/deck.sh
~~~

历史主机路径仅保留为证据。src/verify.py 按相对后缀重新定位 P96 文件。所有历史负结论和失败端点仍在分母。
