# 材料逆向生成研究

[English](README.md) · [算法索引](docs/algorithm_catalog.md) · [论文证据](docs/thesis_evidence.md) · [恢复指南](Repository_Restore_Guide.md)

一个周期图序列可以符合词法规则，却引用了不存在的节点。即使引用正确，重构也可能因几何代价或求解失败而无法交付。这个私有研究归档把生成、数值求解和三维评价放在同一条路径上，保留影响研究结论的失败实验。

MatterGPT 在条件提示下逐词预测 SLICES。提示可以包含原子声明、顺序和对称信息。先检查序列，再由 SLICES 重构晶体。形成能和带隙命中来自冻结代理，不能替代独立物理验证。

## 两项研究工作

* [C2 解码](slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/src/mask30.py)在各前缀维护已声明节点、端点引用与未覆盖集合。用剩余长度约束下一步，覆盖未完成时屏蔽提前终止。
* [B3 重构](slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py)并行组织扰动点之间的几何求值，单点内部保持 FP64 归约次序。梯度按原变量回填，严格协议先预留再执行物理求值。

~~~mermaid
flowchart TD
  A[Composition and property conditions] --> B[MatterGPT autoregressive logits]
  B --> C[C2 endpoint and coverage mask]
  C --> D{EOS allowed and sampled?}
  D -->|No| E[Advance graph state and KV cache]
  E --> B
  D -->|Yes| F[SLICES and native checks]
  F --> G[B3 ordered batched perturbations]
  G --> H[Reconstruction and relaxation]
  H --> I[E3 matching and proxy evaluation]
  I --> J[D4 quality filter and MaxMin]
~~~

## 实验读数

|问题|历史结果|对照范围|
|---|---|---|
|P116 合理 CIF|2,130 → 2,765 / 3,072，+20.67 个百分点|128 个目标，3 份权重，每目标 8 条|
|B3 完整重构降时|原生 7.05%，严格 5.14%|P406 相对串行 D01，58 个组成|
|复用版对常驻 SciPy workers|6.16%，4.44%|W46，84 个组成，三轮|
|D4 同组成结构距离|+52.60%|P116 固定 C2，D 与 C 配对|
|P410 合理唯一 CIF/min|70.50 → 52.92|联合配置。固定 C2 后为 46.94 → 52.92|

固定几何调用的 28.07% 降时只适用于该局部对照。强化数组、同核回调以及 I11 的强基线对照见[证据表](docs/thesis_evidence.md)。原始系统门槛保持不变。

## 快速开始

在 Linux 上准备 Python 3.10、Git 和 GCC。下列离线测试不下载数据或调用 GPU。第一条命令在干净克隆中运行，最后一条复算 P115、P116、P406、W46、W47、P410 和 I11。

~~~bash
python3 scripts/verify_tree.py
python3 -I scripts/recheck.py
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
PY="$(command -v python)" bash scripts/reproduce.sh
~~~

## 训练、推理与重构

先阅读[环境分离](docs/environment_setup.md)、[数据](docs/dataset_guide.md)和[权重](docs/model_checkpoints.md)。还原授权数据后可对照[双条件训练](vendor/SLICES-v4.0.2/MatterGPT/1_train_generate/5_train_eform_bandgap.sh)、[原始采样](vendor/SLICES-v4.0.2/MatterGPT/1_train_generate/generate.py)、[P116 对齐推理](slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/src/run116_aligned.py)和[单例至八选三重构](slices-inverse-generation/.rebuild_local/run-pipeline-smoke.sh)。历史入口需要特定目录、模型、代理和环境，见[复现实验](docs/reproduction_guide.md)。

## 研究档案

[完整清单](Complete_Algorithm_Catalog.csv) · [P、Q、W 及批次](docs/experiment_history.md) · [220 个原型](results/Batch01_11_220.csv) · [失败实验](docs/failed_experiments.md) · [第三方来源与引用](docs/third_party_dependencies.md) · [缺失项](Missing_Assets.md)

只将有源码和运行证据的阶段计入相应实验。R5 由多处资产汇编，无法认定单一原始提交。大文件、学校材料、商业字体和原始历史不可从这份 Git 克隆单独恢复。
