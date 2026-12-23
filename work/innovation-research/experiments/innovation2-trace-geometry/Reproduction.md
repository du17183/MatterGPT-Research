# CPU 复现

在本机项目根目录执行以下命令。完整离线包也可在同版本环境解压后运行其中的 `bash replay.sh`。

```bash
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-trace-geometry
bash replay.sh
```

- [环境指纹](config/environment.json)锁定 Python 3.10.22、NumPy 2.2.6、SciPy 1.15.3 和 pymatgen 2025.6.14。原历史优化器的 SciPy 环境和本次 CPU 几何评分环境不同。本次不重新跑优化器。
- 脚本检查 SHA256，在临时目录先用端点与轨迹生成全部备选。此时不复制原晶体。然后逐批只用另一批的离线评分和两批无标签特征重建近邻动作。之后再复制原晶体，复算全部匹配、连续区间、跨批统计和逐例校验。重新生成的所有 results 文件与归档逐字节比较。[复跑记录](logs/replay.log)。
- 评分最多 10 个 CPU 进程，连续区间最多 9 个，数值库单线程，禁用 CUDA。整个流程不需要加载 MatterGPT、运行势模型或 B3。复跑保留临时目录供检查。
- [筛查定义](config/screen.json)、[筛查摘要](config/locked.sha256)、[盲备选摘要](config/options.sha256)分别记录开发门槛和评分前锁定的动作。它们是本地追溯记录，没有第三方时间戳。连续区间检查在离散结果后追加，不用于修改主指标。
- `raw/W*_sources.csv` 对应 W45 和 W46 各自根目录下的三轮路径和原始哈希。`src/extract.py` 依据各自的 W45_SHA256SUMS 与 W46_SHA256SUMS 校验，保留统一化数值轨迹、三轮证据及原始终点。完整原始归档仍在两个旧实验目录。`src/history.py` 依赖本地历史索引。二者仅用于追溯，独立包复跑不需要未打包的历史文件。
- `W*_scores.csv` 中 ab 和 ba 是严格双向结果，cd 和 dc 是 P65 双向结果。回退行按原端点评分。`W*_fixed.csv` 是每个动作始终启用时的统计。`W*_policies.csv` 的 changed 为选择非默认动作的次数，可能含零位移或回退。`W*_targets.csv` 保存跨批近邻、票数、动作和所有逐例救回见证。`W*_continuous.csv` 中 grid 和 witness 是有正例，excluded 是区间必要条件已排除，unresolved 要求保留未知。
- [C2、B3 和后端关键文件清单](config/frozen.sha256)以 slices-inverse-generation 为校验根目录。R2 发布清单保留在 outputs/thesis-r2。结果见 [核心文件](logs/frozen.log) 和 [R2](logs/r2.log)。摘要只覆盖列明的文件。
