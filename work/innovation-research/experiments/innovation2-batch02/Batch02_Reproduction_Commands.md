# 复核与复跑

在 Batch02 根目录执行。先核实代码，再看冻结证据。

```bash
git log --oneline
sha256sum -c Batch02_SHA256SUMS --quiet
for f in I*/SHA256SUMS; do (cd "$(dirname "$f")" && sha256sum -c SHA256SUMS --quiet); done
```

CPU 校验使用同机器项目自带解释器。下面的重算会重写派生统计，建议在副本运行。不要删除原始结果。

```bash
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
"$ref/.venv-gpu/bin/python" -Bu I03/test.py
python -Bu src/verify.py
python -B src/assess.py
python -B src/report.py
```

从头复跑使用本目录的独立 Git，在同一 experiments 目录下另建干净副本，沿用冻结名单。需要原项目相对目录、历史实时数据和两套虚拟环境，单张 RTX 4090、CPU 核号 0,2,…,16。运行包含限额内真实重构和短训。

```bash
git clone --local . ../innovation2-replay02
cd ../innovation2-replay02
bash src/reproduce.sh
```

封存名单在实验开始前用 CPU 解释器运行 `python -B src/rosters_new.py` 获得。之后新增历史目录会改变排除集合，复跑按 config/live-seal.json 中的哈希核验，不能重新抽样。开发逐块计时会有噪声。原始程序入口、训练和推理参数、顺序见 [批脚本](src/reproduce.sh)、[配对执行](src/series.py) 及 [门槛](config/protocol.json)。核对原生解析与缓存见 raw/screen，核对每次候选及 B3 输出见 raw/live-*。筛查重复相同随机带只做相同池回放，未合并、替换候选或重复送入 B3。模型预计算在训练阶段共享，冷启动计时每次重新加载模型。

Batch02 的 I11 从 [上一批计时](../innovation2-batch01/raw/timing.csv) 读取先验。原始成本通过 CPU 环境 `bash src/imports.sh` 测定，已封存到 config/import-costs.json。重跑性能不要覆盖先验。I11 复用冻结原六候选执行器，独立运行算法命令含 CPU 共享及选择路径。新标注数据为 W40–42 A0，前缀保留头声明与两条边。与前批的 E3 失败任务分开。短程首个 CPU 尝试发现 I09 相位损失与目标词反向梯度冲突，保护真词梯度后重试。I17 预留名冲突在上卡前删除。初始日志与最终 CPU 检查分别保留。
