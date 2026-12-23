# CPU 复现说明

从项目根目录执行。也可直接在解压后的目录进入同一冻结环境再执行最后两行。

```bash
cd /PROJECT_ROOT
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-recovery-strain
sha256sum --quiet -c SHA256SUMS
bash replay.sh
```

- 复现脚本用新临时目录，读取只读快照，在 CPU 单核重算 W45 尺度与形变上界。随后只复制独立输入和模型所用的统计库。预测文件必须与原始预测逐字节相同才复制 W46 真值并计算评分。最后重新核验配对区间及后验诊断，逐文件比较 results。无需访问网络或重新运行 B3。[实际复现日志](logs/replay.log)
- [软件与核心源码指纹](config/environment.json)包含 Python 3.10.22、pymatgen 2025.6.14、NumPy 2.2.6、SciPy 1.15.3。固定哈希用于实验追溯，未做外部时间戳公证。原始预测与评分在同一工作区分步执行，独立复放额外隔离了标签文件。
- 数据采集见 [common.py](src/common.py) 中的 pack。它读取 W45、W46 原有 SHA256 清单与原生 A3 结构，逐条核对三轮重复的原始文件哈希。保留 [W45 名单](raw/W45_manifest.csv)、[W46 名单](raw/W46_manifest.csv)，各自的输入文件只保留 ID、元素系统、分档和 B3 输出。原始结构真值单独保存。W46 先查看了数据格式、样本身份和排除清单，没有根据匹配结果选取或替换样本。分档和 ID 只用于记录与统计。
- [参考库构建](src/bank.py)使用本地 JARVIS 2021 压缩包，SHA256 为 `03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925`。包内附 [排除名单](raw/exclusion.csv)、[20,000 条来源清单](raw/reference.csv)及距离表 shells.npz。日常复现直接读取这份统计库。重建统计库和重新扫描项目才需要相邻的历史归档目录。不要在原始实验目录内重采集或重做封存。
- config 内 screen、shape、blind、predictions 各自的 sha256 文件对应筛查、形变上界、独立算法和盲预测四步。历史查重用 history.py 和 scan.py。test.py 内 prepare、predict、evaluate、stats 分离。变化明细中 gain=1 为新增，−1 为丢失。post.py 是独立评分后的诊断，所有事后候选并集和真实晶格见证均不进入预测。
- 新研究门槛为本次探索自定，不替代用户既有系统验收。阶段二的固定常数由 W45 决定。独立面板按整个元素组合有放回重采样，簇内样本保持在一起，覆盖 84 个目标、83 个簇，10,000 次，种子 151225。未按分档重新选择方法。

[研究决策](Decision.md) · [数学说明](Method.md) · [逐例诊断](results/case_audit.csv)
