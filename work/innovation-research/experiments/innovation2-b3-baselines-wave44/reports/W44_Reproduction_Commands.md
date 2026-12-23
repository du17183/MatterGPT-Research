# W44 复现与校验

本轮基于当前恢复工作区、冻结标签 new-server-rebuild-20261210-v2，提交 2d6997998dbd9abfc72d74a716874d48c7a516f9。命令按 Bash 编写。统计复算不调用重构，不需要 GPU。完整复验只应在另建目录运行，保留本次封存目录。复现包包含 W44 源码、日志、CIF、轨迹、输入、环境锁、严格归约库和关键冻结源码快照。外部工程、模型权重、JARVIS 大档、虚拟环境与缓存按原路径引用，不重复打包。外部资产遵循其原使用条件。仅载入可信且已核验的 pickle。

## 1　核验当前交付

从工作区顶层执行。原始目录受 SHA 清单覆盖，不在其中重跑。

```bash
set -euo pipefail
cd /PROJECT_ROOT
S="$PWD/work/innovation-research/experiments/innovation2-b3-baselines-wave44"
(cd "$S" && sha256sum --quiet -c W44_SHA256SUMS && python3 -B src/check44.py)
sha256sum --quiet -c "$S/config/external.sha256"
sha256sum --quiet -c work/innovation-research/experiments/innovation2-pretrained-edit-wave42/config/*.sha256
(cd outputs/thesis-r2 && sha256sum --quiet -c RELEASE_SHA256SUMS)
(cd work/innovation-research/experiments/innovation2-historical-audit-wave43 && sha256sum --quiet -c W43_SHA256SUMS)
```

## 2　从收据重新计算统计

下面建立一次性同级目录，保持相同的工程目录深度。环境可用原 W44 已隔离 E1，生产环境不变。此段只重建统计和配对表，不覆盖原始试验。新机需先按第 3 段重建 E1，使用对应解释器。

```bash
C=$(mktemp -d "$(dirname "$S")/audit44.XXXXXXXX")
cp -a "$S"/{src,raw,config,reports,frozen-source} "$C/"
mkdir -p "$C/env"
cp -a "$S/env/strict" "$C/env/"
(
  cd "$C"
  source src/base.sh
  taskset -c 2,4,6,12 "$S/env/E1/bin/python" -Bu src/analyze44.py
  python3 -B src/paired_report44.py
  python3 -B src/check44.py
  diff -qr "$S/raw/summary" raw/summary
)
```

统计脚本从每份 receipt.json 读取计时和封存签名，从 trace0.npz 核实实际目标、位置、f、梯度和末态，从 CIF 原件读取字节并调用冻结双向 matcher。optimizer.json 为 setulb 每次返回后的可观测状态。分析脚本还重算 N14 与 P351 表、26 组硬预算相等性、三档配对 bootstrap 与功效。check44.py 是独立的计数和断言检查，不重新执行求解。

## 3　重新准备隔离环境

在工作区根目录、已设置 S 的同一个 shell 里执行。Eorig 使用拷贝目录下的解释器，不使用原激活脚本。E0/E1 从锁文件固定安装。复建依赖本地已有 uv、GCC 与 CPU wheel 缓存或相应包源。

```bash
D=$(mktemp -d "$(dirname "$S")/repro44.XXXXXXXX")
cp -a "$S"/{src,config,reports} "$D/"
mkdir -p "$D"/{raw,env/strict/build}
cp "$S"/env/{pinned-E0.txt,pinned-E1.txt,production.txt} "$D/env/"
cd "$D"
source src/base.sh
R="$ROOT/slices-inverse-generation"
UV="$ROOT/work/uv-bootstrap/uv-x86_64-unknown-linux-gnu/uv"
cp -a --reflink=auto "$R/.venv-rebuild" "$W/env/Eorig"
for E in E0 E1; do
  "$UV" venv --python /usr/bin/python3.12 "$W/env/$E"
  "$UV" pip install --python "$W/env/$E/bin/python" --no-deps -r "$W/env/pinned-$E.txt"
  "$UV" pip install --python "$W/env/$E/bin/python" --no-deps torch==2.9.0+cpu --index-url https://download.pytorch.org/whl/cpu
  "$UV" pip check --python "$W/env/$E/bin/python"
done
gcc -O3 -fPIC -shared -fno-fast-math -fno-builtin-pow -ffp-contract=off \
  "$R"/archive/project/experiments/P348*/src/batch_reduce.c -lm -o "$W/env/strict/build/batch_reduce.so"
cmp "$W/env/strict/build/batch_reduce.so" "$S/env/strict/build/batch_reduce.so"
```

如果编译产物 SHA 不同，先排查编译工具和依赖。原封存主试验会拒绝不匹配的文件，不能覆盖 SHA 或改写原库来绕过校验。CPU 绑定还要求可用的逻辑核 2、4、6、12、20。其他机器上的不同配置属于新实验。

## 4　用固定输入复验

以下列出计算路径供复现，本次仅运行了一次封存主排程。重用已锁定的入组前输入以避免历史扫描范围随时间漂移。W44_KERNEL 只改变当前 W44 进程寻找动态库的目录。预算测试、桥接与固定点回放不进入主样本计时。

```bash
cd "$D"
source src/base.sh
cp -a "$S/raw/check" "$S/raw/admission" "$W/raw/"
for E in Eorig E0 E1; do
  for build in installed strict; do
    tag=bridge
    if [ "$build" = strict ]; then tag=strict; fi
    export LAUNCH=$(python3 -c 'import time; print(time.perf_counter())')
    W44_KERNEL="$build" taskset -c 2,4,6,12 "$W/env/$E/bin/python" -Bu "$W/src/bridge44.py" bridge "$tag-$E" > "raw/$tag-$E.log" 2>&1
  done
done
export W44_KERNEL=strict
taskset -c 2,4,6,12 env/E1/bin/python -Bu src/drivercheck.py > raw/lean-check.log 2>&1
bash src/go.sh E1 main paired > raw/paired.log 2>&1
taskset -c 2,4,6,12 env/E1/bin/python -Bu src/budget44.py > raw/budget.log 2>&1
taskset -c 2,4,6,12 env/E1/bin/python -Bu src/gradient_replay44.py > raw/replay.log 2>&1
taskset -c 2,4,6,12 env/E1/bin/python -Bu src/analyze44.py > raw/analysis.log 2>&1
bash src/integrity44.sh > raw/integrity.log 2>&1
```

新运行的计时、日志、压缩文件时间戳、绝对路径允许变化。原报告与 check44.py 的主结果断言只供本批原始证据校验，避免把新机结果套用到旧结论。

## 5　入组与微基准的来源

原筛选使用 [roster44.py](../src/roster44.py) 扫描当时可读的历史目录，原排除集合大小和摘要在 [exclusion.json](../config/exclusion.json)。候选有序表保存了经筛选的每档 10 条。历史目录新增后以原表为准。以下另建目录可从该表重建入组与微基准，不修改主试验锁。各脚本使用上文 E1。

```bash
P=$(mktemp -d "$(dirname "$S")/probes44.XXXXXXXX")
cp -a "$S/src" "$P/"
mkdir -p "$P/config" "$P/raw"
cp "$S/config/candidate-order.json" "$P/config/"
(
  cd "$P"
  source src/base.sh
  taskset -c 2,4,6,12 "$D/env/E1/bin/python" -Bu src/runtime44.py test1
  taskset -c 2,4,6,12 "$D/env/E1/bin/python" -Bu src/inputs44.py
  taskset -c 2,4,6,12 "$D/env/E1/bin/python" -Bu src/pools_micro.py
  cmp config/locked-inputs.json "$S/config/locked-inputs.json"
  cmp config/schedule.json "$S/config/schedule.json"
)
```

从历史目录完全重新筛选时，在空 config、raw 的等深工作副本先运行 `env/E1/bin/python -Bu src/roster44.py`。原封存程序 `src/seal44.py` 仅供新目录在首次设计时执行，要求严格构建桥接先通过且封存文件不存在。固定复验沿用封存配置，不能根据新的微基准重选 workers。校验清单是 SHA256 完整性记录，不提供第三方时间戳证明。

## 6　文件对应

- [源码](../src/)和 [配置](../config/)含所有 W44 计算、观测、复算、样本与排程。
- [主试验](../raw/paired/)保留逐次 JSON、求解向量、CIF、日志。[统计表](../raw/summary/)为 CSV 和 JSON。
- [严格预算](../raw/budget/)保留本机事件与历史 P403 复算。[同点回放](../raw/fg-replay/)含独立局部计时及梯度。
- [环境](../env/)含锁文件、包对比、反汇编与硬件。源码快照位于 [frozen-source](../frozen-source/)，按 [外部清单](../config/external.sha256)定位原件。原生产目录与本机现存库均未替换。
