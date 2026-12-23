# W41 复现命令与产物

在恢复工作区根目录执行。全部基线使用各附属实验原实现与权重，W41 文件在独立 Git 分支 w41-graph-edit。训练和开发执行提交分别写入原始目录。环境由本机冻结重建工作区提供。冷启动 B3 所有对照使用同一绑核、同一原生检查、B3/E3/D4 和属性模型。相同组的两套种子按配置执行。

## 原始证据与 CPU 复算

~~~bash
root=work/innovation-research/experiments/innovation2-graph-edit-wave41
cpu=slices-inverse-generation/.venv-rebuild/bin/python
(cd "$root" && sha256sum --quiet -c W41_SHA256SUMS)
sha256sum --quiet -c "$root/config/frozen-components.sha256"
(cd outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp OPENBLAS_NUM_THREADS=1 "$cpu" -Bu "$root/src/validate.py"
~~~

训练数据由已认证的 Q09 MP-20 源 CSV、逐行 CIF 重编码和历史排除名册形成。可在同级实验目录的独立副本中重生成编辑样本，保留原名单、SHA256 与已写原始文件。[构造脚本](../src/build_dataset.py) · [锁定划分](../data/splits.json)

~~~bash
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp OPENBLAS_NUM_THREADS=1 "$cpu" -Bu "$root/src/build_dataset.py"
~~~

## GPU 与开发复跑

运行前复制实验至同级的独立目录，保留 src、config、data 和 CPU 正确性收据，以保证相对路径和封存配置一致，并避免覆盖 W41 证据。训练副本须去除副本中的既有训练启动收据与模型输出，训练脚本拒绝覆盖已有启动收据。后续推理可直接复用已保存模型。GPU 脚本会检查其他计算进程，同一时刻只用一张 4090。无权限访问 GPU 设备时需要在原工作站允许读写对应设备的环境运行。

~~~bash
replay=work/innovation-research/experiments/innovation2-graph-edit-wave41-replay
mkdir -p "$replay/raw" "$replay/reports"
cp -a "$root/src" "$root/config" "$root/data" "$replay/"
cp "$root/raw/cpu-validation.json" "$root/raw/train-result.json" "$replay/raw/"
# 复跑冻结推理与配对开发，用归档的编辑 checkpoint
bash "$replay/src/run_benchmark.sh"
bash "$replay/src/run_development.sh" repeat01
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp OPENBLAS_NUM_THREADS=1 "$cpu" -Bu "$replay/src/evaluate_development.py" repeat01
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -B "$replay/src/audit_editor_routing.py" repeat01
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp "$cpu" -B "$replay/src/report_development.py"
~~~

复跑训练时使用同样副本，执行 bash "$replay/src/run_training.sh"。训练从协议固定的种子开始，用单独验证集选择 checkpoint。硬件前向/算子波动与系统时钟波动分别报告。正式持出未使用。

## 产物定位

- 原编解、候选、尝试、C2 与 B3 各阶段收据在 raw 下 live 模式目录，逐候选与选择槽在 proposal-ledger，冻结结果在 pool 目录。
- 完整学习曲线和合成/真实图逐项结果在 raw。data/editor-best.pt 是本轮唯一交付的新增编辑权重。
- W41F_Per_Composition.csv 是开发独立逐组成、逐种子、逐臂原始指标。cross-arm-results.json 保留每一对匹配状态。
- 归档 SHA256 覆盖源、配置、数据、权重、实验日志与报告。运行中使用的冻结外部资源软链接有单独登记。Git 提交用于定位代码和协议版本。
