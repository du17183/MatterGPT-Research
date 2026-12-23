# 4　复核与复现

本轮目录为 outputs/Charge_Audit_20261223。时间按秒或列名标出的纳秒、毫秒计。实测 Python 3.12.3，NumPy 2.2.6，pandas 2.3.3，NetworkX 3.4.2，SciPy 1.16.3，GCC 13.3。纯统计回放只需 Python、NumPy、pandas、NetworkX。所有训练、GPU、新 B3 重构均未执行。

## 离线校验

在本机结果目录或解压后的同名目录执行。使用前述相同版本以逐字节比较浮点 CSV 和图映射。

```bash
sha256sum --quiet -c SHA256SUMS
python3 src/replay.py
```

本机也可在结果目录执行下列命令使用既有实验环境。

```bash
source env.sh
"$PY" src/replay.py
```

[离线回放程序](src/replay.py)在临时目录按[4,061 条记录](results/solve_index.csv)展开索引并核对所有 NPZ 的 SHA256，再复算 11 份结果表和映射，无需外部服务、训练权重或重新构建 GFN-FF。本机保留 raw/dev、raw/hold、raw/gen 各次原始 NPZ。便携包仅保存相同文件的一个副本，200 份放在 data/systems。经比对，同一输入每次 NPZ 连压缩文件摘要也相同。其他原始计时、警告、独立样本及开发数据均在包内。完整历史项目、外部数据库和 vendor 库不随包重新分发。

## 复查历史环境

以下命令从本机结果目录运行，依赖原工作区。环境脚本会定位项目根，历史输入哈希相对于该根。

```bash
source env.sh
for f in config/*.lock; do sha256sum --quiet -c "$f"; done
(cd "$R" && sha256sum --quiet -c "$Z/config/assets.sha256" && sha256sum --quiet -c "$Z/config/history.sha256")
bash src/integrity.sh
```

[实验前](logs/pre.log)和[实验后](logs/post.log)校验一致。验证 Phase 2 输入、C2、B3 专项包、R2 发布文件、P96 与三轮短环成果以及原仓库已跟踪文件。原生产库未重编译，观察器仅存在于单独的测量进程。真实计时依赖指定 NBF 入口和版本。任何版本、ABI、参数来源或线程语义变更都须重新证明适用性。

## 重新做独立 CPU 计时

从原工作区的结果目录建立新的同级临时目录，避免覆盖本轮原始记录。下列命令使用锁定 NBF，不会运行 B3。若还想从数据库重新生成面板，在执行 fresh.sh 前，在新目录单独执行括号中的可选行。脚本使用已有本地数据，不联网。

```bash
source env.sh
copy=$(mktemp -d "$R/outputs/Charge_repeat_XXXXXXXX")
cp -r env.sh config src data "$copy/"
cd "$copy"
# (source src/paths.sh && "$PY" src/panel.py && sha256sum --quiet -c config/input.lock)
bash src/fresh.sh
```

[数据构造](src/panel.py) · [历史扫描](src/history.py) · [只读方程采集](src/tap.cpp) · [不改库存档的对照代码](src/cpu.cpp) · [配对实验](src/trial.py) · [统计](src/stats.py) · [上界](src/bounds.py) · [投影](src/project.py) · [同构反证](src/match.py)

统计回放应产生相同文件。重新计时仅要求输出与实验协议可核对，不应要求墙钟相同。所有原始时钟均保留，未对较慢结果做筛除。系统总吞吐不可通过本轮局部计时相加推算。
