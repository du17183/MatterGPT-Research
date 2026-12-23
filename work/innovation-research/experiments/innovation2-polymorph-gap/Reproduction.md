# 如何复核同组成带隙差分研究

本机在项目根目录激活原 CPU 环境，进入本实验目录。若使用压缩包，可在解压后的 innovation2-polymorph-gap 目录使用同等 Python 环境直接运行最后两行。版本见 [environment.json](config/environment.json)。纯回放用 CPU，不调用 SLICES 重构、外部服务或 GPU。

```bash
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-polymorph-gap
sha256sum --quiet -c SHA256SUMS
bash replay.sh
```

默认在新临时目录核对已锁定的预测，然后加入外部得分标签。重新计算信息边界、分层结果、五套配对估计、重抽样区间、Q01 限制上界、18 项等价检查和 24 个结构的六步直接前推校验。对比 results 除 input_exceptions.csv 之外的全部文件。预测文件和折次清单按原件复制，未重新拟合。输入异常单独依赖原始外部几何库。

```bash
bash replay.sh --refit
```

此选项另从留档的编码与双向匹配结果生成三套特征和配对，按固定种子重新拟合 CPU 极端随机树与岭回归。验证迁移输出摘要后才复制 J、X 外部评分表。新平台上若底层浮点或版本差异导致字节比较失败，原文件仍保留。交付前实跑了首次完整拟合、独立特征重建和压缩包默认回放。没有重复执行整套 --refit。树模型逐折拟合后销毁，保留种子、折构成、逐对预测与重训代码，无需加载其他预训练权重。

## 结果索引

- M、J、X 分别代表 MP20、JARVIS、MP 2020。首字母是训练来源，次字母是评价来源。同字母为同库分组交叉验证。不同字母仅评分通过元素组合隔离的对。外部预测矩阵中无资格位置为 NaN。
- raw/records*.jsonl 和 match*.csv 为送检、编码或失败记录、双向匹配结果。roster、pairs、gap 分别为最终结构、顺序、带隙。features 保存分层特征。results/*_support.csv 为加入标签后的表示区分度，*_bound.csv 不使用标签。optimistic 只记每一对碰撞半分和非碰撞满分的宽松界。
- results/train_* 保存折、种子与规模，blind_* 保存方向分数及中点。metrics_* 为均值及逐种子结果，ci_* 为置信区间，traces_* 为逐对结果，strata.csv 复核零值及小差异。primary 为同晶系且差至少 0.50 eV。转移任务已先按 ext 限制数据。
- raw/q01_combos.csv 含 1,280 组组合加 128 条参照，slots 为有记录的 378 个候选，另 6 个空终止，未填属性。results/conditional_ceiling.json 中 time 后缀为逐池 B3 服务时间限制。margin_frontier 和 sorted_distances 按替换边际与另一种排序实现核算。早期 Q10 与 Q01 的联合诊断快照见 raw/earlier_q01_q10_counts.json。
- config/design、learn、sealed_J、sealed_X 的 SHA 文件记录本机锁定批次，并非第三方时间戳。已有源数据先用于非负且有限的标签可用性过滤。外部打分标签表在各自的预测保存后生成。库内交叉验证是在本库标签可用后完成。

## 从上游重建的额外要求

便携包包含派生数据和验证所需的行级记录，未捆绑外部原始数据库、历史实验全库及本机环境。仅在原工程副本中执行以下上游步骤。先在 experiments 下建立新的同级目录并复制本实验的 src、config，创建空 raw、logs、results。保留现有历史子目录。脚本通过相对路径查找历史数据。完整原始来源见 [方法](Method.md) 与 [来源清单](config/sources.sha256)。J 的压缩原件存于同级 innovation2-multifidelity/raw/jarvis2025.zip。X 存于本实验 raw/mp2020.zip，摘要见 [archive.sha256](config/archive.sha256)，在新目录复制或链接该文件。原始资料按各自分发条款取得。

```bash
export CUDA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD/src" MPLCONFIGDIR="$PWD/mpl"
(cd .. && sha256sum --quiet -c "$OLDPWD/config/sources.sha256")
sha256sum --quiet -c config/archive.sha256
python src/history.py
python src/intake.py
python src/prepare.py
python src/extension.py
python src/diagnose_inputs.py
python src/featurize.py M J X
python src/support.py M J X +M
python src/learn.py MM MJ MX
sed 's|  src/score.py$|  config/score_initial.py|' config/sealed_J.sha256 | sha256sum --quiet -c -
sha256sum --quiet -c config/sealed_X.sha256
python src/support.py +J +X
python src/learn.py JJ XX
python src/score.py MM MJ MX JJ XX
python src/action_audit.py
python src/margins.py
python src/crosscheck.py
```

原始下载曾有连接中断，恢复后验证了 ZIP 完整性与 SHA256。X 源文件的无关字段 n 含非标准 NaN，最初 orjson 解码中断，现仅对这类记录回退到 Python JSON，带隙仍要求非负有限。J 的预测锁定后首次打分在 M 自检中断。组成基线带有晶系信息，原检查错误要求跨晶系也恒为平局，已把这项自检限定在同晶系。保留 config/extension_initial.py、score_initial.py 和两项变动校验。模型、评分表达式、阈值、分组与预测均未因这两处变更调整。
