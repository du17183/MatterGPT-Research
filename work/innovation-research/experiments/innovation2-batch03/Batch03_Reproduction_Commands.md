# 复核与复跑

在 Batch03 根目录执行。先核实代码，再看冻结证据。

```bash
git log --oneline
sha256sum -c Batch03_SHA256SUMS --quiet
for f in I*/SHA256SUMS; do (cd "$(dirname "$f")" && sha256sum -c SHA256SUMS --quiet); done
```

CPU 校验使用同机器项目自带解释器。下面的重算会重写派生统计，建议在副本运行。不要删除原始结果。

```bash
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
"$ref/.venv-gpu/bin/python" -Bu I08/test.py
python -Bu src/verify.py
python -B src/assess.py
python -B src/report.py
```

从头复跑使用本目录的独立 Git，在同一 experiments 目录下另建干净副本，沿用冻结名单。需要原项目相对目录、历史实时数据和两套虚拟环境，单张 RTX 4090、CPU 核号 0,2,…,16。运行包含限额内真实重构和短训。

```bash
git clone --local . ../innovation2-replay03
cd ../innovation2-replay03
bash src/reproduce.sh
```

封存名单在实验开始前用 CPU 解释器运行 `python -B src/rosters_new.py` 获得。之后新增历史目录会改变排除集合，复跑按 config/live-seal.json 中的哈希核验，不能重新抽样。开发逐块计时会有噪声。原始程序入口、训练和推理参数、顺序见 [批脚本](src/reproduce.sh)、[配对执行](src/series.py) 及 [门槛](config/protocol.json)。核对原生解析与缓存见 raw/screen，核对每次候选及 B3 输出见 raw/live-*。筛查重复相同随机带只做相同池回放，未合并、替换候选或重复送入 B3。模型预计算在训练阶段共享，冷启动计时每次重新加载模型。


I11 的 CPU 特化验证使用上一批开发组中原六候选的 P0 输入共 93 条，重放仅做数值核对。先在 CPU 环境运行 `CUDA_VISIBLE_DEVICES="" python -Bu I11/energy.py`。使用最新完成批称谓作为目录名会影响旧代码引用，因此保留原来的 Batch01 和 Batch02 目录，复跑到旁边的新目录。P0 由独立进程执行，同一份冻结模型重新装载的成本计入全程，B3 不走特化。日志 energy.log 和 energy1–3.log 保留读取空池、查找被冻结内联子模块的调试失败，energy4.log 为成功版本。extra.log 记录首次额外检查跑在短训结束之前，等 checkpoint 写出后 extra-after.log 通过。所有官方对照以实际生成时的输出签名为准。

## 第三批附加核查

重算派生文件时在批次副本依次执行下列命令。复刻原有 D 组停止时才可用 src/diagnostic.py 按封存顺序补齐 E、F。不同计时结果可能引起不同停止位置。不能据此重复试验直到通过。review.py 核对原始判定及 CIF 文件所在的原始绝对路径。

```bash
python -B src/assess.py
python -B src/timing.py
python -B src/speedproof.py
python -B src/report.py
python -B src/recap.py
python -B src/b2_note.py
python -B src/effects.py
python -B src/explorer.py
node src/check_explorer.js
python -B src/review.py
```

另可在 CPU 环境运行同一计算器上的三臂机制归因。该步骤会覆盖派生的 raw/p0-paired.json，应在副本运行。

```bash
CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c 12 python -Bu I11/pair_cpu.py
```
