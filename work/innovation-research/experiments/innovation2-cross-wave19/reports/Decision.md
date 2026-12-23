# 第十九轮　MatterGPT 整段提示并行预填

把原先逐词元填充双条件流 KV 改为逐层整段因果计算。冻结权重、原子声明似然门控、开始采样后的 C2、B3、E3、D4 保持。CPU 的 50 个数值用例没有改变首动作 Top-p 支持。GPU 的 144 条提议、24 个组三候选的入槽顺序和存档 CIF 摘要均与逐词元预填一致。没有额外完成或丢弃候选。

| 新开发组 | 固定共享 CIF／s | 原六候选 CIF／s | 逐词元提示 CIF／s | 并行提示 CIF／s |
| --- | ---: | ---: | ---: | ---: |
| A | 21／11.888 | 23／12.135 | 23／11.682 | 23／12.015 |
| B | 15／12.591 | 19／11.525 | 21／13.197 | 21／13.221 |
| C | 16／10.518 | 21／11.192 | 22／11.386 | 22／11.119 |

与同规则逐词元提示相比，生成调用三组合计少用约 **1.34 秒**。完整冷启动到 D4 三组变化为 A 慢 0.333 秒、B 慢 0.025 秒、C 快 0.266 秒。生成端提速未稳定落到关键路径。相对原六候选，数量 **63 → 66（+4.76%）**，完整吞吐 **+0.43%**，质量护栏通过。固定共享实际三提议／三 B3 槽。其余同六对照和试验各六提议／三 B3 槽。

**STOP。** 真实算法节省了 Transformer 生成调用耗时，但该系统的正式开发双门槛未通过，正式六组不启动。 [50项CPU数值对照](Search_50.md) · [4090完整对照](../raw/audit-dev.json) · [实际阶段时间差](../raw/timing-audit.json)

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave19
export CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/probe_parallel.py"
python3 -B "$exp/src/audit.py" dev
python3 -B "$exp/src/compare_timing.py"
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
```
