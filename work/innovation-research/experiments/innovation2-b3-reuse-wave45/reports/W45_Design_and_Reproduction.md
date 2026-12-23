# W45　SLICES 对象复用的设计与复现

## 要回答的问题

在固定求解目标、算术路径和物理预算下，仅改变两个 SLICES 对象的生命周期，能否从完整 P96 重构中获得净收益。W44 的 46.34% 是历史 375 个固定 FG 的局部墙钟降时，无法直接外推到 W45 的新组成。

本轮是 CPU 开发复验。48 个组成是独立于 W44 的新组成，进入实验前依据可恢复历史排重。既有系统的六组逐组超过 10% 门槛不变，本轮不制定新的正式验收线。计时终点为 P96 返回，并未计入候选生成、跨候选 E3 或 D4。

## 改动边界

A3 是原冻结 P401 validated 驱动的 original 路径。它每次请求都建 Kernel，父类 GeometryDerivatives 构造两次 SLICES(relax_model="none")，而 SLICES 初始化会显式调用 gc.collect()。A5 在进程开始时创建同样的两个对象，一次仅允许一个求解器占用。每一请求仍创建独立 Kernel、Context、坐标树、几何静态数组、C 函数绑定、L-BFGS-B 状态和物理求值账本。

[resident45.py](../src/resident45.py) 通过私有 Python 函数命名空间给原构造函数提供常驻对象。原驱动和构造函数共享各自原始的代码对象，原模块文件及其全局构造器保持不变。仅限这些已核验的类与当前源版本。此处没有缓存上次的目标值、梯度、结构、解向量、预算或优化器历史。没有关闭 GC 或忽略计算成本。

```text
进程准备时构造 plain 和 ordered 两个无松弛对象，保存初始字段
每次请求先验证所属进程、线程、空闲状态和初始字段
    用本次输入新建上下文与 Kernel
    原初始化的两次构造分别借用 plain 和 ordered
    绑定本次树路径，执行原受限差分、归约和求解器
无论正常、拒绝或异常，均清除临时字段并恢复初始快照
核验两个对象不再保存本次 get_coordinates 闭包
```

初始快照只适用于本版本的无松弛对象。创建时显式检查没有列表、字典、集合、数组或已加载的松弛器。原目标从本次参数取得几何数据。不能把该方式直接套到携带模型、可变图或并发求解的解码器。进程或线程改变、重入以及额外构造均会被拒绝。冻结驱动本身临时接管 SciPy 方法，单进程内同时运行多个求解器没有得到验证。

[封存前测试](../raw/precheck/checks.json)使用 W44 历史输入 1→0→3→1，含 36 维见证，比较 D01、A3、A5 的物理目标、梯度、轨迹、终点与停止状态。还检查了跨线程拒绝、重入、异常后复位以及对象未持有旧 Context。未使用新名单的效果选择机制。W45 继承 W44 的严格编译归约库，SHA256 前缀 ceb89c9a7a20。生产目录现存构建与此不同，不能把本次逐位结论直接外推到该二进制。

## 选样与配对

[历史排除集合](../config/prior.json)共 22,374 个约分组成键，包括 W44 的全部 30 个候选键。候选来自已有 JARVIS 2021 本地档，使用原 SLICES 转换、词表和准入条件。种子 45027193，先按站点数 3–5、7–10、12–18 分档并取每档 36 个候选，保留源结构、Token、初始配置和哈希。新颖性限于可读取的历史组成。未运行神经生成。

初次预检发现 JVASP-19734 的源结构有 4 个站点，约化后只有 2 个。保留了该批未执行优化的预检日志，在主排程前改为要求源结构和实际输入的站点数均落在原档。按原随机次序每档取最先到达求解器的 16 个，合计预检 58 个，9 个未到达求解器、1 个约化后越档，未据用时、成败或效果选样。实际维度为 11–15、19–30、36–54。正式排程前的 capture 仅捕获初始化并退出，不运行该求解器。48 个组成均未用于预先调参。

[主排程](../config/schedule.json)固定随机种子 450273，四臂每轮按每四个组成构成的位置平衡随机拉丁方，3 轮共 576 次。每次按同一组成的固定种子和初始签名运行。相同组成的 3 次仅估计计时波动。主比较为 A5 对 A1，另列 A3 和 A2。[主封存](../config/sealed.json)列出程序、输入、顺序、库和统计口径。没有将预检、边界试验或独立进程补充计入主效应。

|臂|求解器及目标|对象生命周期|
|---|---|---|
|A1|SciPy 1.16.3 workers，原 D01 标量按序 map|父进程基点，3 个持久工作进程处理扰动|
|A2|同一 SciPy 驱动，普通 NumPy 向量项和顺序累加|复用主解码器和本次 Context|
|A3|原 B3，批内 FP64 几何和指定标量顺序归约|每次重新构造两个 SLICES|
|A5|原 B3 加对象复用|每个服务进程建立对象对，仅借出一次完整求解|

统一 CPU 2、4、6、12，四个物理核，OMP、MKL、BLAS 等限制为一线程。复用 W44 独立 E1 的 Python 3.12.3、NumPy 2.2.6、SciPy 1.16.3、torch 2.9.0+cpu。保持原 eps=10⁻⁸、maxfun=maxiter=15000、m=10、factr=10⁷、pgtol=10⁻⁵、maxls=20。服务加载 CPU NequIP S+L。运行前禁用 CUDA，后端初始化检查 Torch 是 CPU 构建。监测器固定在逻辑核 20。后台负载记录在各收据，未独占整机。

## 统计与验证层次

- 主试验在共享已启动服务中随机交错。计时从调用 P96 至返回，包括几何准备、原始求解、松弛、检查及 CIF 写盘，向量压缩与收据另写。核秒包含父进程、已回收子进程及持久进程 CPU 差值。约每 5 ms 采样的活跃 RSS 和会重复计算进程共享页，非 A1 时不累加闲置工作池，不能据此报告物理内存独占节省。
- 降时率为 1−Σ每组成 A5 中位秒/Σ对应基线中位秒。报告以组成为单位的 20,000 次配对 bootstrap 百分位区间，每次小中大档各保留 16 项，随机种子 450278。轮次、去一组成和含一次建立费用的结果仅检验敏感性。吞吐相对变化按倒数另算，只在同分母 P96 任务内解释。
- 数值审计逐次读回 FP64 物理目标、请求点、f、g、最终点与梯度，核对 setulb 返回后的记录状态和 SHA。比较范围限于可观测状态，未导出全部求解器工作区。另报告 rtol=10⁻⁷、atol=10⁻⁹ 的数组容差，长度不同不算通过。CIF 直接读字节，三维结构使用原 P65 双向 matcher，未放宽判据。
- 严格预算在相同冻结初始化上单测，不计入主速度。新组成独立运行 D01 串行参照。对每个 d，在 H=d、d+1、2d+1、2d+2 和 15000 时运行 A1 加父进程整组预留包装、原 A3、A5。36 维历史见证另测 1、100、3000。容量解析使用历史 P401 与 P407 对应驱动。检查每个未缓存 FG 的 d+1 个物理行、预约、完成、拒绝、退出和整个事件序列。比较 worker 行实计。未测跨进程崩溃后恢复。
- 为排除交错运行中 A3 的强制 GC 对常驻组的影响，主试验期间另行锁定[补充设计](../config/block45.json)。同一 48 个组成每档随机均分，两批各 24 个，每批每臂启动全新独立进程，次序为 A1→A5、A5→A1。每臂在本批按相同顺序完成 24 次 P96，记录从解释器启动前到最后一次返回。没有在 A5 进程中创建闲置 workers 或 A3。只做两批启动，不能估计跨机器冷启动分布，不能作为独立持出。

## 复现步骤

在恢复后的工作区执行，依赖 W44 的只读 E1、冻结工程和已恢复资产。W45 证据包不复制虚拟环境、模型权重、原始 JARVIS 大档与其他历史目录。仅加载已核验来源的 pickle。硬件其他逻辑核号需要重新配置并标记为不同环境。

### 核验原件并从原始收据重新统计

```bash
set -euo pipefail
cd /PROJECT_ROOT
E="$PWD/work/innovation-research/experiments"
S="$E/innovation2-b3-reuse-wave45"
(cd "$S" && sha256sum --quiet -c W45_SHA256SUMS)
(cd "$E/innovation2-b3-baselines-wave44" && sha256sum --quiet -c W44_SHA256SUMS)
sha256sum --quiet -c "$S/config/external.sha256"
A=$(mktemp -d "$E/recheck45.XXXXXXXX")
cp -a "$S"/{src,config,raw,env,reports} "$A/"
(
  cd "$A"
  bash src/run45.sh analyze45.py
  bash src/run45.sh strict_analysis45.py
  diff -qr "$S/raw/summary" raw/summary
)
```

### 单独重新运行

沿用封存输入、顺序和已捕获的求解器初值，不在证据原目录覆盖写入。按顺序执行各段，避免几个实验争用 CPU。新计时和进程号会不同。

```bash
D=$(mktemp -d "$E/repeat45.XXXXXXXX")
cp -a "$S"/{src,config,env} "$D/"
mkdir -p "$D/raw"
cp -a "$S/raw/admission" "$D/raw/"
cd "$D"
bash src/run45.sh precheck45.py >raw/precheck.log 2>&1
bash src/run45.sh compare45.py main paired >raw/paired.log 2>&1
bash src/run45.sh budget45.py >raw/budget.log 2>&1
bash src/blocks45.sh >raw/isolated.log 2>&1
bash src/run45.sh analyze45.py >raw/analysis.log 2>&1
bash src/integrity45.sh >raw/integrity.log 2>&1
```

如需重建入组记录，在等深空目录复制 src、env、config/candidate-order.json 和 config/exclusion.json，创建 raw 子目录，运行 `bash src/run45.sh inputs45.py`。主样本名单以原封存文件为准，历史目录变化时重新执行 roster45.py 得到的排除集合可能发生变化。seal45.py 和 blockplan45.py 仅用于首次锁定新实验，不应用来覆盖既有清单。源版本、命令与原始数据按 SHA256 记录，未引入第三方时间戳。

[封存及名单](../config/) · [代码](../src/) · [原始 P96 日志](../raw/paired/) · [逐条预算日志](../raw/budget/) · [统计](../raw/summary/) · [完整性检查](../raw/integrity.log)

### 补充严格协议实测

在预算诊断之后追加，和封存主分析分别报告。先对所有实际原生超支的组成运行一次三种硬上限实现到 CIF 的检查，另按 [固定排程](../config/strict-p96.json) 全量重构一轮。两项均在上面的复验目录 D 中执行，先完成 analyze45.py，以便识别自然超支。不要在原目录重跑。

```bash
cd "$D"
bash src/run45.sh witness45.py >raw/witness.log 2>&1
bash src/run45.sh strict_p96.py >raw/strict-p96.log 2>&1
bash src/run45.sh strict_analysis45.py >raw/strict-analysis.log 2>&1
```

补充四臂在相同的 48 个组成上实行 H=15,000 的整组准入。A1 和 A2 在共同父进程包装器中，分别按有序 map 和 NumPy 批实现原目标。A3 与 A5 保持原 hard_original 协议。统一关闭求解中间的磁盘日志，仅保留计数、状态与目标摘要。A1、A3、A5 每次必须与之前边界试验对应的目标、状态、端点、迭代和预算逐项对得上。补充设计的顺序种子 450512，按组成分层重采样种子 450513。每臂仅一轮，未拿它增加独立样本数或与主试验直接作时差归因。
