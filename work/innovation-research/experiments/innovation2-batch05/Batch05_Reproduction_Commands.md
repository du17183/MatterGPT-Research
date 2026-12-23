# Batch05　复现与校验

原始证据留在同级创新实验目录中。在解压的批次根目录执行校验。

```bash
sha256sum --quiet -c Batch05_SHA256SUMS
for p in I??; do (cd "$p" && sha256sum --quiet -c SHA256SUMS); done
```

本机具备历史项目目录时，可继续检查外部引用。原始冻结模型、SLICES、求解器、物性评价器、Python 环境、受限依赖均不随实验包重发。需要保留原实验目录层级。符号链接目标见 report/references.tsv。样本来源与抽样种子见 config/live-seal.json。配置中的原始目标行仅用于声明和条件，模型只读取首个索引之前的提示、目标属性与晶系。

```bash
sha256sum --quiet -c config/archived.sha256
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/run.sha256
```

## 原始结果复核

从 Batch05 目录执行，重算时在同级新副本中操作。完整重算读取旧项目的 E3 匹配器与本机路径。只复算吞吐、槽位和统计效应时直接使用 src/verify.py 即可。该脚本不运行模型或 B3。独立核验见 src/independent.py。

```bash
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
python -B src/verify.py
python -B src/speedproof.py
python -B src/c2check.py
python -B src/independent.py
python -B src/mechanism_tests.py
python -B src/report5.py
```

## 从头执行

本地 Git 仓库用下列命令复跑。只有压缩包时用包内 report/Batch05.bundle 替代 git clone 的源路径。须在原主机的 experiments 下使用新的同级目录，保留历史实验、Batch04 的已检验冻结状态及三套环境。请勿在原始产出目录原地覆盖。以下为再次实验的命令，本次没有多运行一轮。

```bash
git clone --local . ../innovation2-replay05
cd ../innovation2-replay05
bash src/reproduce.sh
```

脚本复用原封存名册和状态。src/rosters_new.py 及 src/history.py 仅用于初始封存，后续历史暴露集合会变化。原始拟合数据构建方法见 src/data.py。CUDA 重新训练可能造成浮点或序列化差异，复跑副本会另存初始权重清单并检查选择集合，禁止自行更换方法。完整运行由 src/series.sh 依据 config/selected.json 串行执行，单臂单块 180 秒。没有对已完成的块重复抽样。实验目录的 config/task.md 保留早期通用要求，本次遵从仅第五批的最新范围。

单独运行仅用于新副本。先拷贝只读状态。可将 I13 换成任一编号。测试和驱动会在副本内写独立输出，CUDA 实际解码需执行 src/screen.py 0 和 src/screen.py 1，依赖完整筛查权重。

```bash
mkdir -p raw logs
cp ../innovation2-batch04/raw/{features.json,frozen.pt,reliability.json} raw/
python -B I13/test.py
"$ref/.venv-gpu/bin/python" -Bu I13/run.py cuda
```

## 结果口径

封存提交 a604d57，配对顺序提交 145a9c5。各项具体平衡准确率、校准误差、两种重复口径、耗时和峰值在逐项 CSV 和 record.json 中。完整吞吐以历史冷启动 runtime.start 到末个 D4 delivered 为准，未额外加入进程外命令准备时间。screen 与 live 的 dev-a 共用随机带，初筛没有 B3，完整实验按真实生成重新计时，未把两次生成计为两个独立样本。按需捕获在解码内的部分已单独移至 capture，墙钟无需再加。归档中含原始逐次日志、执行次序、保存的独立模型和汇总。Git bundle 保留源程序与配置，原始日志由归档清单校验。

