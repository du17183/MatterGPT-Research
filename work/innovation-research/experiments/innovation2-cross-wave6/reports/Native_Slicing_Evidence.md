# 原生校验依赖切片与联合冷启动

**程序切片保持本轮实测输出，端到端吞吐仍未达到创新点 2 标准。** 从冻结 SLICES 原生校验函数沿 self 方法引用求调用闭包。保留原 check_SLICES、from_SLICES、_first_element_index、convert_graph 的 AST，以及冻结 Grammar.native 的 NumPy 随机数保护和缓存策略。用 Python 符号表提取可达的全局依赖并校验源码 SHA256。原模块保留。新的执行入口只载入校验真正使用的库，模型生成、C2 词元规则和 B3/E3/D4 的调用入口保持原合同。

CPU 每次核对 720 条，包含 Q01 的 384 条、Q07 开发的 144 条以及 192 条短序列或格式挑战。两个冷进程交替顺序的比较均为 720/720 相同，原生通过数为 572。切片校验器的 CPU 就绪中位数提前 **1.90 秒**。GPU 用现有 24 个开发组成复现第五轮发现的等待，复用组成是刻意控制输入与 B3 工作量，结果属于开发消融。每组对照固定共享快版、只切片以及切片加等价加载三个独立冷进程。候选和重构预算均为三个。三个臂之间 72/72 个原生成请求及其 CIF 摘要完全一致。

| 组 | 固定快版 s | 只切片 s | 联合启动 s | 联合首条 B3 入队提前 s | 联合完整吞吐 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 12.253 | 12.181 | 11.922 | 0.658 | +2.78% |
| B | 12.262 | 12.089 | 12.274 | 0.682 | −0.10% |
| C | 11.397 | 11.546 | 10.430 | 0.568 | +9.28% |

三个组各自交付数量相同。只切片合并吞吐从 85.21 提至 85.44 CIF/min，联合启动达到 88.38 CIF/min，较固定基线合并提高约 3.72%。联合方案稳定提前首池，但模型准备与原生准备两项节省有重叠。B 组最后一个 B3 返回几乎未提前，完整吞吐随之持平。当前合同下，冷启动前段单独加速没有足以支持六组各自超过 10% 的系统证据。 [CPU 逐条证据](../raw/native-probe.json) · [4090 消融](../raw/audit-live.json) · [相关权重装载试验](../../innovation2-cross-wave5/reports/Cold_Start_Evidence.md) · [原始程序切片工作](https://faculty.cc.gatech.edu/~harrold/6340/cs6340_fall2009/Readings/Weiser.Slicing.TSE.pdf)

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave6
py=slices-inverse-generation/.venv-gpu/bin/python
env CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  "$py" -B "$exp/src/native_probe.py"
python3 -B "$exp/src/audit_live.py"
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
```
