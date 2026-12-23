# Batch16　CPU 复现

在解压后的 innovation2-batch16 目录运行。本次使用 Bash、Python 3.10.22 和 NumPy 2.2.6。脚本依赖原生标准库和 NumPy，复放使用归档的三维数值和冻结代表，不下载模型。不要使用会禁用断言的 Python 优化模式。

```bash
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum --quiet -c Batch16_SHA256SUMS
python -B src/validate.py
bash src/reproduce.sh
```

本机可预先执行下列命令激活 CPU 环境。

```bash
workspace=/PROJECT_ROOT
repo="$workspace/slices-inverse-generation"
source "$repo/.rebuild_local/activate-cpu.sh"
cd "$workspace/work/innovation-research/experiments/innovation2-batch16"
```

## 各步含义

1. [计划](config/plan.json) 的散列在 [precheck](logs/precheck.sha256)。这是内部分析约定，未进行外部注册或新独立验证。
2. [audit.py](src/audit.py) 用原 select111、replay118 和原始选择账本重放 P111、P115、P116 和 P118。P115 的公开数值包内含原 P113 MLE 的 C2 部分。P116 用 ledger 恢复训练种子，单独保留 pool_seed。原 P118 的随机排列使用原池种子。
3. [run.py](src/run.py) 对每一完整池执行 9 个选择器和 56 套组合，输出 [selection](results/selection.csv)、[combinations](results/combinations.csv)、[Pareto 前沿](results/pareto.csv) 与 [分池上界](results/oracle.csv)。draws 是从 0 开始的原索引。A6 标志表示满足可行条件，只有 method=A6 的选择行是该池赢家。
4. [stats.py](src/stats.py) 聚合 [算法结果](results/summary.csv)、[区间](results/effects.csv)、[护栏](results/guards.csv)、[种子](results/seeds.csv)、[目标](results/targets.csv)、[分层](results/strata.csv)、[上界](results/ceilings.csv)。比例以 0–1 为单位，unique_ratio_count 为池内合理 E3 数之和。涉及未定义值的次指标报实际分母，不做填补。新增比较的 p 和区间仅作描述。
5. [sensitivity.py](src/sensitivity.py) 从存档抽取 P135、P163 的纯函数而不执行其管线，核对原三维指标及新增规则消融。[validate.py](src/validate.py) 直接按阈值和支配关系重新检验每个集合，交叉核对 P117 留存的逐对三维证据。覆盖选择的早期版本误查了列表本身是否包含 cluster 键，已改成逐成员取簇。最终每个 A4C 输出均通过与 F 中最大几何簇数的直接比较。
6. [reproduce.sh](src/reproduce.sh) 在新临时目录重跑并逐文件对照，保留原结果。仅忽略四个随平台负载变化的延迟列。末尾输出 PASS。每次复现都不会发起 GPU 或重构任务。

## 需要本机原始档案的额外检查

以下操作与离线复算分开。仅在原目录结构完整时运行。原始选择重放与模型再生成严格区分。

```bash
source "$repo/.rebuild_local/activate-cpu.sh"
check_dir=$(mktemp -d)
python -B "$repo/scripts/replay_p115.py"
python -B "$repo/.rebuild_local/replay_original_p116.py" \
  "$repo"/recovery_assets/restored/experiments/P116_independent_target_generalization \
  "$check_dir/replay116.json"
```

[公共 P115](logs/public115.log) · [P116 核查](raw/replay116.json) · [项目文件来源](raw/provenance.csv) · [本地历史参考](raw/local_references.csv)。包内包含完整数值候选池、距离矩阵、选择账本和统计输入，未重复打包外部权重、受限原始资产或数千个 CIF 文件。历史报告原有相对链接按原项目目录解析。

[collect.py](src/collect.py) 接受仓库根目录作为参数，把所需数值和程序复制到脚本父目录的 raw 下。重新收集请在副本上完成。[history.py](src/history.py) 要求在原研究工作区的 experiments 下运行，扫描范围记录于脚本。本轮已保存 [代码索引](raw/source_index.csv) 和 [命中样本](raw/source_hits.csv)。重扫会随之后新增的历史实验而变化，独立复算只需包内快照。
