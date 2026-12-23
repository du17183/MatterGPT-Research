# 复现及审计说明

封存版本为 4106811f7d8471a7c1c026dda34b8a770ef86222，见 [预注册配置](../config/protocol.json)、[封存清单](../config/pre.sha256)、[外部机制源码清单](../config/mechanisms.sha256)。工作目录为 work/innovation-research/experiments/innovation2-i11-factorial。所有命令从此处执行。

## 只读核验

```bash
sha256sum --quiet -c SHA256SUMS
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/mechanisms.sha256
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
```

首份清单可在独立压缩包内校验。其他步骤须使用原工程目录和环境。未复制外部模型文件、JARVIS 数据或历史项目。运行目录的符号链接另见 references.tsv。归档保留完整统计所需的回执。

## 使用已有回执重算

在实验副本中执行。只读取历史数据、生成与物理回执，重写派生表和图表。不要把历史库中后来新增的名单当作抽样当天的排除集。

```bash
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
python -B src/audit.py --full
python -B src/factors.py
python -B src/crosscheck.py
python -B src/slot_effects.py
python -B src/publish.py
python -B src/figure.py
```

audit.py 核对同预算提议、轨迹、物理、代理与最终选择；crosscheck.py 不依赖该统计模块，直接读每臂 runtime.json 和 D4 的 selected_unique、delivered，并检查时段无交叠、重复种子提议不变。完整包中的主结论、技术对照说明与讨论是作者分析文件，统计程序生成其依据表。

## 研究复跑

仅在新的同层空目录复制 src 和 config，建立空 raw、logs、report 后进行。复制的策略必须与上一轮 policy.json 字节一致。需要主机 RTX 4090、原有三套虚拟环境、原冻结模型及恢复数据。CPU 工作核固定，生成进程绑定 16，P0 和 ALIGNN 绑定 12、14，B3 使用 0、2、4、6、8、10，D4 与最后一条 CPU 通道共享 10。使用全新工作进程，未清系统页缓存。

```bash
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
sha256sum --quiet -c config/pre.sha256
python -Bu src/run.py >>logs/series.log 2>&1
bash src/micro.sh
```

运行后再执行统计命令。上述操作会真实调用生成与重构。每臂超时 180 秒。队列以文件锁串行，回执已齐的运行不重复，存在不完整目录时会停止。若独立重放完全相同的名单，应使用原 roster 和 live-seal.json。panels.py 和 independence.py 是初次抽样与核查程序，重复抽样会随历史排除集变化。

## 实施细节

* [三位开关](../src/switches.py) 按 D、P、C 编码。所有版本均通过相同的代理包装入口，关闭时直接执行原始评分函数。每个阶段记录实际导入事件、是否装入 pyplot 和 sklearn，核验 D4 派生进程 PID 和 P0 专用计算标记。
* [启动](../src/launch.py) 与 [代理](../src/proxy.py) 引用 Batch02 的共享执行、Batch03 的专用评分和上轮冻结的导入计划。主系统通过对照程序读取真实生成脚本与选中三槽，原代码、生成器和权重都保留。独立 D4 已有预加载。D 开启时会从几何进程派生并使用已有共享通道。
* 组序为第一轮 A、E、C、B、D、F，第二轮 F、D、B、C、E、A。每组按预先确定的顺序串行运行，第二轮倒序执行该组的十种方法，每臂在两轮的位置互补。重复冷启按 C、A、E 使用第一套种子，每档一个，不参与调参或主分析。
* [原始计划与抽样](../config/live-seal.json)、[逐组成种子](../raw/roster.csv)、[原始日志](../logs/series.log)、[逐臂回执复算](../raw/independent_check.json)。实际时长会随主机负载波动。CPU 小实验是主试验后的探索性归因，未将其结果计入正式验收。

