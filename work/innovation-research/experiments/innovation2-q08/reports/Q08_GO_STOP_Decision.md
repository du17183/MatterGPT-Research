# Q08 GO / STOP 决策

**Q08 CPU 审计完成。决定 STOP，RTX 4090 训练未放行。** 冻结模型在部分目标上的生成集中已有直接证据。最后一轮训练集的图频次尚无法认证，当前可部署的模式表示也没有证明能在低产出组成上引导多个可交付结构。

## 历史方向核对

| 既有实验 | 与 Q08 的边界 |
| --- | --- |
| 第 236 项、固定并发上界 | GPU 解码、并行校验和 GFN‑FF 调度改变墙钟，未稳定满足逐组门槛。本轮不再优化这些部件。 |
| Q01 与 Q07 | 同六池择优只剩 161→165；Q07 周期边协同调权 57→57。以此作为把研究转向概率分布的依据。 |
| EOS、末边、前四边与定向分叉 | 改变原分布支持内的采样动作。已关闭，Q08 仅回放其原始实验数据及冻结权重。 |
| P68 条件 Transformer‑VAE | 训练过类似的结构潜变量，潜变量机制门失败。重跑同类无监督连续潜变量不提供新证据。 |
| P102–P105、P63 | 已查过周期图表示、序列化等价、REVA 和有限视图等价似然。P104 平均合理唯一率差为负；P105 未放行变分与重要性目标。Q08 若今后重新启动，具体主张应落在可预测的周期拓扑条件与端到端六候选收益上。 |
| P79 与第 103–116 项 | 档案已有 LoRA 及基于当前合法动作的学习型残差。LoRA 属于训练工具，本轮设计的假设是解码前即给定可部署的图模式。 |

[P68 裁决](../../../../../slices-inverse-generation/archive/project/experiments/P68_conditional_transformer_vae/reports/P68_final_decision.md) · [P104 裁决](../../../../../slices-inverse-generation/archive/project/experiments/P104_equivalence_aware_transformer_pilot/reports/P104_final_decision.md) · [P105 裁决](../../../../../slices-inverse-generation/archive/project/experiments/P105_equivalence_class_marginal_likelihood/reports/P105_final_decision.md) · [历史动作残差](../../innovation2-wave3/reports/model_module.md) · [定向分叉上界](../../innovation2-risk-targeted-fork/reports/Risk_Targeted_Fork_Upper_Bound.md)

## 三阶段结果

| 阶段 | 核心证据 | 放行结论 |
| --- | --- | --- |
| A 系统可行性 | 每组最多 24 份。在六提议控制臂的历史用时下，A、J 两组都需要 25 份，若能填满则分别需要把全程减少约 0.11、0.41 秒。 | 有提高产出的数学空间，逐组吞吐有额外时间条件。 |
| B 训练与概率 | 从冻结 checkpoint 在 CPU 回放 37,134 次动作无分歧，10/17 个未满额组成的单图概率下界在截断前就超过 50%。P81 的 20,000 个 ID 和绑定性质可核验，D20000 训练词元字节尚未找到。 | 已定位冻结模型的集中现象。完整训练分布成因和 M2/M4 的有效加权靶点未证实。 |
| C 模式表示 | Z1 条件预测优于全局频数，仍把 51.62% 的 E3 不同对归入同一模式，且 17 个受限组成只有 2 个观察到至少两种可产出合理结构的模式。Z2、Z3 代理对三维结构合并更多。 | 已测试表示未支撑模式条件化训练，真实可学习 Z3 未训练。 |

**本轮仅完成可行性研究，M1–M4 的质量、吞吐及训练时间没有实测结果。** 前置结论不足以开新训练。C2、B3、E3、D4 保持冻结，原 R2 已保留，R3 暂缓。正式要求仍为固定共享快版主基线、同六候选受控对照、三 B3 槽、独立六组逐组**严格超过 10%**。本轮没有对保护持出样本拟合参数、挑选模型或调整门槛，没有生成新的 CIF 或提交新的 B3 作业。

## 交付与 CPU 复现

[Q08-A 吞吐上界](Q08_Feasibility_Ceiling.md) · [Q08-B 分布审计](Q08_Training_Distribution_Audit.md) · [Q08-C 模式表示](Q08_Graph_Mode_Representation.md) · [条件化设计与对照](Q08_Transformer_Design.md) · [审计协议](../config/CPU_Protocol.md)

从 MatterGPT 工作根目录运行。CPU 程序使用已有 Python 环境，`CUDA_VISIBLE_DEVICES` 导出为空，保持同样的冻结权重和历史路径。

```bash
q08=work/innovation-research/experiments/innovation2-q08
py=slices-inverse-generation/.venv-gpu/bin/python
export CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
"$py" -B "$q08/src/feasibility.py"
OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 taskset -c 0,2,4,6,8,10,12,14 \
  "$py" -B "$q08/src/probability.py" > "$q08/raw/probability.log"
"$py" -B "$q08/src/distribution.py" > "$q08/raw/distribution.log"
"$py" -B "$q08/src/modes.py" > "$q08/raw/modes.log"
(cd "$q08" && sha256sum -c reports/EVIDENCE_SHA256SUMS)
```
