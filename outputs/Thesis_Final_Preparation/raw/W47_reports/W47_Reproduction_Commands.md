# W47　原始数据与复现

所有命令都在当前恢复工程中执行。需要保留 W44 的 E1、W46 的证据目录、历史源码和冻结 CPU 模型。证据包没有复制整个 Python 环境、W46 全量原件或模型权重。仅对已验证的本地 pickle 解包。原件不覆盖。以下命令依次执行，复验使用同层新目录。

## 检查原件与重新统计

```bash
set -euo pipefail
cd /PROJECT_ROOT
E="$PWD/work/innovation-research/experiments"
S="$E/innovation2-b3-ablation-wave47"
F="$E/innovation2-b3-confirmation-wave46"
(cd "$S" && sha256sum -c W47_evidence.tar.gz.sha256 && sha256sum --quiet -c W47_SHA256SUMS)
(cd "$F" && sha256sum --quiet -c W46_SHA256SUMS)
sha256sum --quiet -c "$S/config/external.sha256" "$S/config/history.sha256"
A=$(mktemp -d "$E/recheck47.XXXXXXXX")
cp -a "$S"/{config,raw,reports,env,src} "$A/"
(
  cd "$A"
  bash src/analysis47.sh
  diff -qr "$S/raw/stats" raw/stats
  cmp "$S/reports/W47_Tables.md" reports/W47_Tables.md
  bash src/integrity47.sh
)
```

## 重新执行测量

保留相同初值及排程，采用本机逻辑核编号和封存二进制。若硬件或 CPU 编号不同，须另立协议，不可沿用相同环境的声明。为避免争用，完整重构、三轮固定梯度重放、预算和历史复测依次执行。封存的冒烟与构建日志要按原路径复制，复跑日志另存。

```bash
D=$(mktemp -d "$E/repeat47.XXXXXXXX")
cp -a "$S"/{config,env,src,reports} "$D/"
mkdir "$D/raw"
cp "$S"/raw/{smoke,build}.log "$D/raw/"
(
  cd "$D"
  bash src/integrity47.sh >raw/integrity-before.log 2>&1
  bash src/run45.sh smoke47.py >raw/smoke-new.log 2>&1
  bash src/main47.sh >raw/main.log 2>&1
  bash src/replay_secondary47.sh all >raw/secondary.log 2>&1
  sha256sum -c config/prior-control.sha256
  bash src/run45.sh catalog47.py >raw/catalog.log 2>&1
  sha256sum -c config/matched.sha256
  bash src/run45.sh matched47.py >raw/matched.log 2>&1
  bash src/analysis47.sh >raw/analysis.log 2>&1
  bash src/integrity47.sh >raw/integrity.log 2>&1
)
```

复验结果看新目录 raw/stats 和自动生成的 W47_Tables.md，其他随副本复制的文字描述本次原始结果。仅在另一个新副本中运行 `bash src/build47.sh` 复核严格 C 构建。该命令要求正向重建与封存的二进制字节一致。seal47.py 只用于正式开跑前锁定，不用来覆盖既有配置。

## 文件索引

- [始发协议](W47_Protocol.md) · [二级测量协议](W47_Secondary_Protocol.md) · [历史补充](W47_Prior_Control.md) · [方法](W47_Methods.md)
- [方法封存](../config/seal.json) · [样本](../config/locked-inputs.json) · [完整排程](../config/plan.json) · [源码](../src/)
- [L 通道](../raw/L/) · [R 通道](../raw/R/) · [逐请求](../raw/stats/requests.csv) · [逐组成配对](../raw/stats/pairs.csv) · [敏感性](../raw/stats/sensitivity.csv)
- [主结果](../raw/stats/full-totals.csv) · [主效应](../raw/stats/full-effects.csv) · [跨协议](../raw/stats/protocols.csv) · [状态与结构例外](../raw/stats/full-detail.json)
- [同点重放](../raw/stats/fixed-times.csv) · [同点效应](../raw/stats/fixed-effects.csv) · [中间值](../raw/stats/intermediates.json) · [历史同点](../raw/stats/prior-times.csv)
- [预算成本](../raw/stats/budget-times.csv) · [容量边界](../raw/stats/boundary.csv) · [边界汇总](../raw/stats/boundary-totals.csv)
- [完整性](../raw/integrity.log) · [重新统计](../raw/recheck.log) · [SHA256 清单](../W47_SHA256SUMS) · [包校验](../W47_evidence.tar.gz.sha256)

## 过程变更与补充核对

- [第一次通用包装边界日志 L](../raw/budget47-L.log) 与 [R](../raw/budget47-R.log) 记录了容量低于首次完整梯度时的 IndexError。两条通道各自 126 个三轮成本文件均已完成，发生异常时还没有写出首个边界汇总。原始 [secondary47.sh](../src/secondary47.sh) 保留该版本。
- 仅修复返回收据中第二处 nfev 对空列表的读取，首步即拒绝时记零。没有更改计算函数、拒绝逻辑或主试验。修订后的 [入口](../src/budget_checked47.py) 由原函数源码在进程内替换这一处字段。实际运行 `bash src/replay_secondary47.sh edges`，只重跑 420 个容量场景的五臂，分开存入 raw/edges-L、raw/edges-R。请用上面的 all 模式从空目录全程复验，完整重构驱动不使用此修订。[修订日志](../raw/edge-fix.log)。
- [快速几何补充设计](W47_Matched_Solver_Protocol.md) · [配对求解时间](../raw/stats/matched-times.csv) · [归约与驱动效应](../raw/stats/matched-effects.csv) · [汇总](../raw/stats/matched-totals.csv)。补充对照按单独测得的三轮计算，不和主试验的全程时间拼接。
- 初始封存与各补充观测的哈希分别保留，没有第三方时间戳。数据包由 [pack47.sh](../src/pack47.sh) 生成并检查每个成员。未改变 W46 的原件及判定。
