# 复现命令与证据说明

## 一　最短离线验证

在解压后的 Phase 2 目录运行，Python 3.12.3、NumPy 2.2.6、pandas 2.3.3 为已验证版本。统计脚本不导入模型、材料库或求解器。本机可先 source src/env.sh 选定已有解释器，异机可用 PY 指向已具备依赖的可执行文件。

```bash
sha256sum -c --quiet SHA256SUMS
PY=python3 bash src/offline.sh
```

脚本从 raw 重算并逐个比对 results 中的 CSV，成功以 OFFLINE_CSV_REPLAY_OK 结尾。不同依赖导致最后几位的 CSV 文本变化，需要数值复核。已验证版本使用逐字节比对。压缩包另有独立摘要。

## 二　本机完整的 CPU 复验路径

完整诊断依赖原项目源码、W44 环境、W46 已保存的输入及 D01 轨迹、W47 构建库、B3 专项和 Phase 1 的冻结文件。包内有全部新增源码、日志、逐项结果和统计输入，没有复制多套环境、全部历史模型与私有原件。config/input.sha256 按项目根记录实际输入及关键源码。原始 pkl 仅用于本地可信已校验资产。不要载入不明来源的 pickle。下列命令建立独立副本，避免覆盖封存计时。

```bash
cd /PROJECT_ROOT
orig="$PWD/outputs/Thesis_Phase2_20261222"
sha256sum --quiet -c "$orig/config/input.sha256"
replica=$(mktemp -d "$PWD/outputs/phase2_replica.XXXXXXXX")
cp -r "$orig"/{src,config,raw,results} "$replica/"
cd "$replica"
source src/env.sh
sha256sum -c config/lock.sha256
sha256sum -c config/addendum.sha256
sha256sum -c config/c2.sha256
taskset -c 8 "$PY" -B src/bench.py fixed
taskset -c 4 "$PY" -B src/bench.py time
taskset -c 4 "$PY" -B src/minimal.py
"$PY" -B src/witness.py
taskset -c 8 "$CP" -B src/c2.py
taskset -c 0,2,4,6,8,10 "$CP" -B src/teacher.py
"$PY" -B src/check_gate.py
"$CP" -B src/c2_proof.py
"$PY" -B src/statistics_phase2.py
"$PY" -B src/crosscheck.py
```

CP 为已有 CPU PyTorch 2.9.0。PY 负责已有 SciPy 1.16.3、NumPy 2.2.6 的求解与统计。计算核 4 用于计时、核 8 用于首次定点核验。原执行首轮有部分重叠。离线重跑按顺序执行避免并发噪声。性能值预期随机器变化。重新执行的核秒与墙钟不可原样替换封存值。定点的首个误差见证绑定本机已测样例，其他平台如无同一误差，保留差异并单独报告。只读命令按原 P116 的前缀与随机带复放，代码不生成新候选的新后缀。

排版使用 src/brief.py，ReportLab 4.4.10 和系统 Droid Sans Fallback、DejaVu Sans。原封存摘要的文字为人工定稿，不能作为任意新实验的自动摘要。运行 source src/pdfenv.sh 后用 "$RP" -B src/brief.py 可重新排版。PDF 已逐页渲染检查。

## 三　追溯表

|问题|输入|核算|输出|
|---|---|---|---|
|B3 定点错值|W46 原生输入、专项原生输入|bench.py fixed、witness.py|[定点表](results/fixed_identity.csv)、[十六进制例](raw/square.csv)|
|B3 同核竞争|[初始 2,880 次](raw/solver.csv)、[追加 2,304 次](raw/minimal.csv)|statistics_phase2.py|[一致性](results/solver_identity.csv)、[效应与区间](results/effects.csv)|
|历史完整 P96|W46_raw、W47_raw、new_raw、p406_per_case|统计与 crosscheck|[P406](results/P406_audit.csv)、[阶段分解](results/W47_decomposition.csv)、[样本复用](results/overlap.csv)|
|替代求解器|P351 与 N14-DEEP 的原始表格及协议|按原顺序重算 N14 配对，旧几何匹配读取已存双向标志|[P351](results/P351_audit.csv)、[TRF](results/TRF_audit.csv)|
|C2 原效果|old_endpoints、P116 生成收据|c2.py、crosscheck|[逐目标](results/C2_target.csv)、[分层](results/C2_effects.csv)|
|C2 局部机制|[条件回放](raw/teacher.csv)、[证书](raw/gate_witnesses.csv)|teacher.py、check_gate.py|[逐目标识别界](results/C2_bounds_per_target.csv)、[原留存 logits 对照](results/C2_check_logits.csv)|
|阈值正确性|冻结 mask30.py|c2_proof.py|[抽象状态覆盖](raw/c2_verified.csv)|

N14 的数据是原外部技术面板。P351 是早期方法试验。W46、W47 与专项的原生和严格不合并。计时对照箭头均按 control 为分母、treatment 为分子计算。step、point、coordinate、slot 等代码定位按零基。未加入本轮预算的结果不以零填充。

## 四　验收边界

config/plan.md 锁定总体安排。config/addendum.md 和 config/c2_extension.md 给出查看部分数据后的新增检查。历史选择偏差不会因封存哈希消失。第四章的全程 P96、第二阶段的仅求解、模型与系统冷启动至 D4 是三个不同口径。报告使用中文写明所指范围。未取得学校或导师对第二项资格的决定。
