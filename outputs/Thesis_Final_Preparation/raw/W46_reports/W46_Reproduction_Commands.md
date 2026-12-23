# W46 复现与证据索引

2026-12-13，CPU。以 [预注册](W46_Preregistration.md)、[首次锁定](../config/prereg.sha256) 和 [输入与排程封存](../config/seal46.json) 为准。统计实现、补充串行核对和作图工具在测量排程锁定后编写，没有将这些工具称为预先锁定的实现。哈希可校验内容，无第三方时间戳。

## 检查与重新统计

在原目录校验，只在同层副本执行。需要本机冻结工程、W44 的 E1 和历史库。包内附 W46 使用的严格编译归约库、原始计时、CIF、初值和源码，没有复制大型模型、虚拟环境和 JARVIS 整库。pickle 仅可从已核验来源加载。

```bash
set -euo pipefail
cd /PROJECT_ROOT
E="$PWD/work/innovation-research/experiments"
S="$E/innovation2-b3-confirmation-wave46"
(cd "$S" && sha256sum -c W46_evidence.tar.gz.sha256 && sha256sum --quiet -c W46_SHA256SUMS && sha256sum -c config/prereg.sha256)
sha256sum --quiet -c "$S/config/external.sha256"
A=$(mktemp -d "$E/recheck46.XXXXXXXX")
cp -a "$S"/{src,config,raw,env,reports} "$A/"
(
  cd "$A"
  bash src/run45.sh analyze46.py
  bash src/run45.sh crosscheck46.py
  bash src/run45.sh diagnostics46.py
  bash src/run45.sh decompose46.py
  bash src/run45.sh match46.py
  bash src/run45.sh tables46.py
  diff -qr "$S/raw/stats" raw/stats
  bash src/run45.sh figure46.py
  bash src/integrity46.sh
)
```

## 重跑两种完整重构协议

沿用已封存的 84 个组成、种子、排程和求解器初值。在一台具有相同 CPU 拓扑的机器上运行。单独执行以下步骤，避免与其他数值任务争用。每个服务独占自己的进程和核集合，未隔离整机。新计时会随环境变化。检查没有开启 GPU，先核验依赖。每次重跑新建目录，脚本不续写已完成的主排程。

```bash
D=$(mktemp -d "$E/repeat46.XXXXXXXX")
cp -a "$S"/{config,reports,env,src} "$D/"
mkdir "$D/raw"
cp -a "$S/raw/admission" "$S/raw/smoke.log" "$D/raw/"
(
  cd "$D"
  bash src/main46.sh
  bash src/run45.sh serial46.py >raw/serial.log 2>&1
  bash src/run45.sh analyze46.py >raw/analysis.log 2>&1
  bash src/run45.sh crosscheck46.py >raw/crosscheck.log 2>&1
  bash src/run45.sh diagnostics46.py
  bash src/run45.sh decompose46.py
  bash src/run45.sh match46.py
  bash src/run45.sh tables46.py
  bash src/run45.sh figure46.py
  bash src/integrity46.sh >raw/integrity.log 2>&1
  cat raw/stats/gate.json
)
```

复制 reports 是为了校验预注册。新一轮的判定以新目录 raw/stats 的结果为准，随副本带入的文字只描述首次确认。沿用 W45 启动器名称，实际运行 W46 驱动。[环境](../src/base.sh) 禁用 CUDA，固定 Python 哈希和数值线程数。图需要 Noto Sans CJK 字体。

## 独立重建入组

```bash
B=$(mktemp -d "$E/selection46.XXXXXXXX")
cp -a "$S"/{src,env} "$B/"
mkdir "$B/config" "$B/raw"
cp "$S"/config/{candidate-order,exclusion}.json "$B/config/"
(
  cd "$B"
  bash src/run45.sh admit_checked46.py >raw/admission.log 2>&1
  cmp config/locked-inputs.json "$S/config/locked-inputs.json"
)
```

抽样构造见 [roster46.py](../src/roster46.py)。如需重建候选次序，另选同层空目录，复制 src、env 并创建 config、raw，按相同启动方式在入组前运行 roster46.py。它会读取当时可见的历史数据，历史变化可能改变排除集，优先核对原始 [prior.json](../config/prior.json) 和 [归档哈希](../config/exclusion.json)。[样本量计算](../src/power46.py) 基于 W45 开发数据。seal46.py 仅用于首次封存，不在副本重建签名。

## 证据索引

- [输入](../config/locked-inputs.json) · [排程](../config/order.json) · [初次预检](../raw/preflight0.log) · [实际入组](../raw/admission.log) · [历史输入冒烟测试](../raw/smoke.log)
- [L 收据](../raw/L/) · [R 收据](../raw/R/) · [请求表](../raw/stats/requests.csv) · [逐组成](../raw/stats/by-case.csv) · [三轮中位数](../raw/stats/medians.csv)
- [数值对照](../raw/stats/pairs.csv) · [原生数组](../raw/stats/native-raw.csv) · [串行对照](../raw/stats/d01-audit.csv) · [预算边界](../raw/serial/edges.json)
- [效应量与区间](../raw/stats/effects.csv) · [全量汇总](../raw/stats/summary.json) · [独立核对](../raw/stats/crosscheck.json) · [判定](../raw/stats/gate.json)
- [完整性核验](../raw/integrity.log) · [总清单](../W46_SHA256SUMS) · [证据包校验](../W46_evidence.tar.gz.sha256)

## 额外核对

[分解脚本](../src/decompose46.py) 逐组成读取全程居中请求后再作分解。[跨协议结构核对](../src/match46.py) 对复用版按组成调用双向匹配，单列跨协议变化。[统计重放记录](../raw/recheck.log) 对所有 14 个统计文件、附表和图逐一核验。可在副本运行 `bash src/verify_stats46.sh` 进行两次结果对照。该脚本会更新副本中的 raw/statistics.sha256。原始清单应先按文件开头的命令核验。

其他数据包括 [全程居中请求](../raw/stats/at-median-wall.csv)、[分项差值及区间](../raw/stats/decomposition.json)、[跨协议比较](../raw/stats/across-protocol.json) 和 [补充汇总](../raw/stats/diagnostics.json)。[封包脚本](../src/pack46.sh) 生成 W46_SHA256SUMS 后封包，并重读每个成员的 SHA256。仅在新的复验目录封包，原件保持只读。
