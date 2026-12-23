# Batch04 复跑与核验

本机需要原项目、历史 Batch01–03、CPU/GPU/ALIGNN 三个已有环境和原硬件。原始输出引用了当前主机的绝对路径。先在本批根目录核对哈希。

```bash
git log --oneline
sha256sum --quiet -c Batch04_SHA256SUMS
for x in I*/SHA256SUMS; do (cd "$(dirname "$x")" && sha256sum --quiet -c SHA256SUMS); done
```

独立复跑使用空目录，保持同一级相对路径。在实验项目目录层级内保留原批次与历史依赖。封存名单不得重新抽取。

```bash
git clone --local . ../innovation2-replay04
cd ../innovation2-replay04
bash src/reproduce.sh
```

原名单在开始前由 CPU 环境运行 src/rosters_new.py 生成，过滤已暴露组成，以 2、4、2 的比例取二、三、四元体系。新建批次后排除集合会改变，复跑使用 config/live-seal.json、config/roster-*.json。预注册提交见 logs/prereg.git。门槛、更新和采样预算见 config/protocol.json。每个候选都有 test.py、run.py，前者只运行 CPU 局部检查。切勿在封存结果上覆盖运行。

仅重算派生表时在原目录的副本上按以下顺序执行。不会训练、启动显卡或运行 B3。涉及 CIF 的字节核验会读取原位置文件。

```bash
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
python -Bu src/verify.py
python -Bu src/assess.py
python -Bu src/timing.py
python -Bu src/speedproof.py
python -Bu src/report.py
python -Bu src/recap.py
python -Bu src/b2_note.py
python -Bu src/effects.py
python -Bu src/summarize.py
python -Bu src/review.py
python -Bu src/explorer.py
node src/check_explorer.js
```

## 额外归因

```bash
taskset -c 10 python -B src/mechanism.py full
taskset -c 10 python -B -X importtime src/mechanism.py lazy
taskset -c 14 "$ref/.venv-alignn/bin/python" -B -X importtime src/probe_attr.py
taskset -c 14 "$ref/.venv-alignn/bin/python" -B -X importtime src/probe_attr.py lazy
```

使用上一批已公开开发结构核对 ALIGNN 输出和模型身份。首个导入实现只拦截 SLICES 入口，仍由 torchmetrics 触发绘图导入，见 logs/lazy.log 和 lazy.imports。最终实现及真实首次调用解析见 logs/lazy3.log、attr.log。logs/align.imports 记录最初在普通 CPU 环境找不到 ALIGNN，切换原 .venv-alignn 后通过。logs/cpu.log 记录 I06 全位置惩罚未通过梯度方向检查，限定到困难词元并同步保护 I09 后 CPU 全部通过，见 cpu2.log。修改早于 GPU 实验，未放宽阈值。logs/fit-env.log 记录一次设备不可见，未进入优化步骤。首次执行主控返回 143 时 dev-a 的第二随机带 fixed 子进程已完成全组回执。原流程追加续跑，已有 runtime.json 的阶段只读校验、不重构。日志重复打印为读取已完成记录，真实启动次数按 starts 和独立目录统计。原始 arm 字段 ancestor 代表上一批 I11，energy 代表单独延迟导入。

## 超时与补齐边界

原始 A 在第一个六候选对照满 180 秒后停止，见 logs/series.log 的返回码 124。物理工作进程由共享几何服务在独立会话派生，主控停止后需核实其释放。logs/formal-a-watch.log 为只读采样，logs/cleanup-watch.log 记录在确认本批绝对输出路径、会话工作者和超时代码后终止的进程。src/cleanup_watch.py 绑定本次历史 PID，仅留档，不得复跑。A 已有 24 个请求，不追加、不改种子。不能把未测臂推算成任何速度。

本次在原目录运行一次 src/continue_formal.py 完成 B–F，输出在 logs/formal-other.log。该脚本保持每个组原顺序、名单、核和预算，只对已确认 A 超时且独立确认 GO 的情形有效。禁止在本次封存运行上重试。src/block.py 从本次记录复算采样峰值及缺失请求，复核历史时可先运行该 CPU 脚本。全新复跑若遇到任何超时应先保留失败现场并确认没有残留进程，不应以当前 PID 或措辞套用到新运行。src/review.py 是针对本次历史阻断的专门复算，完整无阻断的新运行以 src/series.py 的原门槛为准。

本轮校验命令另外对 R2 使用原 RELEASE_SHA256SUMS，对原模型检查 raw/features.json 的权重 SHA 与恢复目录中实际文件。表格中只计完整回执。未计入的 A 组 24 个请求仍占预算。
