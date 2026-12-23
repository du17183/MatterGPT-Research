# B3 专项复现与原始证据目录

2026-12-18。以 Bash 在专项根目录运行。完整重构 **已用 144/144**。以下默认流程只读原始数据，不会创建新的重构请求。归档含本地研究材料和历史源码摘录，仅供项目内部核验。冻结权重、原生产环境及受限外部依赖继续通过原项目访问，不作公开分发。

## 1　校验交付物

```bash
cd /PROJECT_ROOT/outputs
sha256sum -c B3_Special_20261218.tar.gz.sha256
cd B3_Special_20261218
sha256sum -c --quiet B3_SHA256SUMS
```

内部清单以当前目录为基准，覆盖交付物、源文件、原始记录和日志。清单本身及可再生的 build 临时目录除外。外部压缩包校验还覆盖内部清单。原机另可运行 `sha256sum -c --quiet config/before.sha256` 核对预先锁定的本地源码、环境描述、名单、调度顺序及外部原件。该清单含绝对路径。

## 2　推荐先离线复算

```bash
source src/env.sh
bash src/offline.sh
```

离开原工作区也可以解压后在根目录指定 `PY=/path/to/python bash src/offline.sh`。实际环境为 Python 3.12.3、NumPy 2.2.6、pandas 2.3.3。该入口不需要 SLICES、权重或联网。它在 build/check.* 临时目录内读取 raw/history 中封存的历史收据、结构、数值数组及边界日志，复算 P402、P403、P406、W44–47 对照及新增配对，重做组成级 Bootstrap，并与发布表格逐字节比较。随后核验新增 144 份结构文件的两个散列及已存逐位、轨迹和匹配检查。执行记录见 [离线核验](logs/offline.log)。不同数值库和 CSV 格式版本可能造成末位或序列化差异。

该流程使用已存参考比较表及代理结果作为输入，不重新执行 D01、三维匹配器或代理网络。对 `quality.csv` 只重算去重后的汇总及验证新结构散列。历史 B1 的逐行截断是对已存请求前缀的模拟。B2 和 B3 是真实历史记录。预算故障与并发交错为独立状态机测试。所有这些步骤都不属于新增完整求解。

## 3　在原机另建空白副本核验上游及冻结评价

仅对自己校验过的项目归档载入序列化求解输入。下列命令在 outputs 下创建与原目录平级的新目录，避免覆盖收据。需要保留工作区中 W43–47 环境、原项目、CPU 扩展与 ALIGNN 运行目录。

```bash
ORIG="$PWD"
COPY=$(mktemp -d "$ORIG/../B3_replay.XXXXXXXX")
mkdir -p "$COPY"/{raw,results,logs,build}
cp -a "$ORIG"/{src,config,B3_03_Algorithm_Pseudocode.tex,B3_08_*.tex,B3_08_References.bib} "$COPY/"
cp -a "$ORIG"/raw/{trial,rss.csv,R2_chapter4.ref} "$COPY/raw/"
cd "$COPY"
source src/env.sh
sha256sum -c --quiet config/before.sha256
bash src/verify.sh >logs/verify.log
"$PY" src/stats.py >logs/stats.log
"$PY" src/budget.py >logs/budget.log
taskset -c 2,4,6,12 "$PY" -Bu src/reference.py >logs/reference.log 2>&1
DGLBACKEND=pytorch taskset -c 2,4,6,12 "$ref/.venv-alignn/bin/python" -Bu src/quality.py >logs/quality.log 2>&1
"$PY" src/components.py >logs/components.log
"$PY" src/extra.py >logs/extra.log
"$PY" src/check.py
"$PY" src/evidence.py >logs/evidence.log
"$PY" src/collect.py >logs/collect.log
bash src/offline.sh
for f in B3_04_Paired_Statistics.csv B3_05_Budget_Boundary_Tests.csv results/new_{state,perturb,match}.csv results/quality_summary.csv; do
  cmp "$f" "$ORIG/$f"
done
```

`reference.py` 只读取 12 份已保存的初值、参数和上下界，重放 D01 求解及 P65 双向匹配，不进入完整 P96。它以 W47 环境及 W46 参考驱动为基准。严格协议与原生协议各对自己的参考。代理评价用 P76/P110 冻结 CPU 推理，P111 的组成检查与命中阈值不变。2,160 行对应新面板 144 和 W47 的 2,016 份记录，结构和 CIF 双散列得到 208 组输入。没有训练或新增 DFT。原机外部清单由 [原始核验日志](logs/verify.log)记录。

## 4　单独编译正文与两页摘要

在原工作区的上一步副本运行。只要有相同 TeX 工具链也可直接以 XeLaTeX、BibTeX、XeLaTeX 两次的顺序编译。环境使用本地 TinyTeX、Fandol、ctexrep、TikZ、algorithm、booktabs、enumitem、fancyhdr、hyperref 和 Poppler。

```bash
bash src/tex.sh Chapter_Draft Supervisor_Summary
pdfinfo B3_08_Chapter_Draft.pdf | grep Pages
pdfinfo B3_08_Supervisor_Summary.pdf | grep Pages
```

预期为 9 页和 2 页。方法章引用 B3_03_Algorithm_Pseudocode.tex 和 B3_08_References.bib。输出为独立文档，不依赖 R2 主文件。编译日期和 PDF 元数据可变，不以重编译后的 PDF 哈希作为科学结果一致的判据。

## 5　完整重构的原执行顺序，仅作方法留档

最初在干净专项目录中放入 src 和 config/plan.md，创建 logs、results、build、raw。以下命令全部注释，以免复核时重复消耗预算。已完成的配对不重跑。src/seal.sh 要求 raw/trial 尚不存在，watch.py 独占创建 RSS 表。复核历史时以封存 config 为准，后续目录变化可能改变 plan.py 的排除表。

```bash
# source src/env.sh
# "$PY" src/plan.py
# bash src/seal.sh
# "$PY" -Bu src/watch.py >logs/trial.log 2>&1
```

[预先协议](config/plan.md) · [输入与种子](config/roster.json) · [排除表](config/exclusion.json) · [配对顺序](config/order.json) · [硬件](config/machine.txt) · [启动](raw/trial/startup.json) · [全程日志](logs/trial.log)。排程使用 181260，统计种子 470505。服务固定 CPU 2、4、6、12，单进程，BLAS 一线程。CPU 20 仅采样 RSS。没有重试和剔除。墙钟为一次常驻请求的 execute 至返回，散列收据落盘及首次启动分开。

## 6　数据索引

|路径|含义|
|---|---|
|raw/source、results/history_index.csv|关键历史源码、版本对照和检索路径。索引记录原始 SHA256，关键词只用于定位。|
|raw/history、raw/W43|离线统计所需的历史原始证据子集、W43 审计函数和重算结果。W44–47 原 SHA 清单指向原实验目录，不应当在子集内直接验证全清单。|
|raw/trial、raw/serial、raw/rss.csv|本轮各请求收据、CIF、JSON、保存的起点、参考数值、RSS 时序。|
|results/W*_checks.csv、results/W*_raw.csv|历史收据路径、散列和原始指标。固定点、快速求解和预算场景分别见 fixed_raw、matched_raw、w47_boundary_raw。|
|results/per_composition.csv、results/by_round.csv、B3_04_Paired_Statistics.csv|每组成的配对值、各轮总量、全体与规模分层估计、去一敏感性和区间。正值代表节约。|
|results/new_raw.csv、new_total.csv、new_state.csv、new_perturb.csv、new_match.csv|新 144 次收据展开、实耗、轨迹、逐点和双向结构核查。|
|results/quality.csv、results/quality_summary.csv、raw/proxies.json|冻结代理的预测、目标、结构散列和汇总。|
|B3_05_Budget_Boundary_Tests.csv、raw/budget_test.json|压力场景、通用对照、异常和预约所有权边界。|

W46 原裁决沿用当时的重抽实现。专项脚本按排序后的组成和规模生成配对索引，点估计一致，置信区间端点略有差异。新面板每个协议仅 12 个统计单元。原生与严格配对、跨协议比较、重新抽样与三轮重复均不能增加独立样本数。
