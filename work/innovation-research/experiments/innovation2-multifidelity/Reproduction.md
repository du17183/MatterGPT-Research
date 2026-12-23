# 跨精度带隙复验说明

## 本机运行

在项目根目录执行。使用归档时，激活具有[相同版本](config/env.json)的环境后切换到解压目录。

```bash
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-multifidelity
sha256sum --quiet -c SHA256SUMS
bash replay.sh --refit
```

完整回放使用 CPU，重算历史上界，三种子从头拟合、重建分配和校验，随后计分并执行补充消融。[完整回放日志](logs/refit.log)记录了本机运行。省略 `--refit` 可使用已存的预测矩阵，仍会复核上界并重建补充消融。两种模式都使用独立临时目录并且不覆盖存档。只有 `results/cost.csv` 的机器用时不参加重算后的字节比较。

`config/design.json` 为本次协议。`config/plan.json` 与 `config/previous_models.npz` 来自历史对照，前者只提供历史目标中心、区间半宽和旧随机种子。`config/screen.sha256` 先锁定输入与历史上界程序。`config/sealed.sha256` 再锁定测试评分代码、分配与所有种子预测。首次运行 `src/data.py release` 在两份清单核验通过以后才导出新目标值。回放将已归档的复核值延迟至锁定清单校验后复制。上述属于本地存证，没有外部可信时间戳。新数据现已使用，不能再次宣称首次确认。

## 输入来源与清单

- [JARVIS-DFT 公开数据系列](https://doi.org/10.6084/m9.figshare.6815699)。[2021 快照](https://ndownloader.figshare.com/files/29204826) 在旧项目的 `innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip`。[新版快照](https://ndownloader.figshare.com/files/64391379) 的内部文件名是 `jdft_3d-9-24-2025.json`。本机新实验目录下保留 `raw/jarvis2025.zip`，下载包不重复打包整库。两份文件哈希在 [split.json](raw/split.json)。
- 新版 93,902 条，具有双数值且编号唯一的记录 21,559 条。去掉旧编号及排除编号后 3,392 条，再剔除旧约化式后 2,462 条。继续剔除前轮所有带隙任务元素组合、历史排除配方后 1,811 条。按元素组合各取一个哈希代表，旧库全新元素组合 672 个、已见组合但新配方 817 个。两层分别剔除无法组成 36 条完整批次的末尾 24 个和 25 个，[未用名单](raw/remainder.csv)不参与评分。
- [数据脚本](src/data.py)只在数据准备时读取完整快照。筛选需判断两级字段是否都有有限数值，分组只依据编号、组成和元素特征。原始数据库文件本身有标签。模型训练从未接收新复核值。`raw/reference*` 为参照数据，`dev/confirm/test` 均为历史诊断。只有 `raw/fresh*` 是本次独立检验。
- 若在原项目复查完整数据库的提取，可使用以下命令。上一轮数据、Batch15 排除列表和 2021 快照需在项目中。脚本在临时目录写出提取结果，避免重新执行解封。

```bash
base=$PWD
tmp=$(mktemp -d)
mkdir "$tmp/raw"
cp -r src "$tmp/"
cp raw/{reference,dev,confirm,test,unused}.csv raw/{reference,dev,confirm,test}_labels.csv "$tmp/raw/"
export EXPDIR="$(dirname "$base")"
export NEW_ZIP="$base/raw/jarvis2025.zip"
python -B "$tmp/src/data.py" old split
for f in "$tmp"/raw/*; do cmp "$f" "raw/$(basename "$f")"; done
```

## 结果索引

[主决策](Decision.md)和[方法](Method.md)给出对照、数学边界及引用。[分配账本](results/actions.csv)的 129 项含多个种子及信息消融。实际为 31 个概率分数集成、对应的 93 个单种子检查，以及 5 个其他对照。上一轮的 MSE 方法以首次种子的原概率为基础，使用其冻结三套权重。所有对照共用一批材料，不能把单种子或不同方法的复核次数相加作为样本量。

[逐条结果](results/individual.csv)保留点预测、系数、带隙与介电缺失标记。[逐批统计](results/blocks.csv)包括零命中批次。[配对表](results/paired.csv)的不同预设比较可能指向同一方法，例如实际最强对照恰为固定迁移，重复行不能当作不同证据。Bootstrap 保留整个批次并按两层分开抽取，三套种子不增加独立批次数。

[补充归因](src/diagnosis.py)在主决策后进行，两个附加对照只给缺失标记或对可用的数值三元组作种子固定的随机置换。它们用于解释，未更改主结论。[冻结代码](logs/frozen.log)与 [R2](logs/r2.log)仅作校验。历史关键词扫描需完整工程，检索明细已归档。
