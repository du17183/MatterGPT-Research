# 冻结 checkpoint 的精确恢复审计

原模型的启动路径先按正常训练模型方式初始化，再从锁定 checkpoint 拷贝全部参数。试验保留原始权重文件 SHA256、模型定义、严格 state_dict 键检查和数值精度。比较两种优化。第一种在 Meta 设备创建模型并映射权重；第二种只在隔离的启动进程里跳过稍后必被覆盖的初始化，然后直接赋值。记录 CPU 首次就绪、真实首次推理以及检查点和前向散列。新旧方法轮流先运行，三个权重各做两次配对，Linux 系统缓存按正常方式保留。

Meta 通路对六对检查点状态和输出逐字节一致，但额外中位启动时长约 **1.87 秒**，主要在模型构造，已关闭。直接赋值版本的六对状态和同一批三条输入的 CPU 前向散列同样完全一致，CPU 模型就绪中位数提前 **0.570 秒**，首次输出提前 **0.570 秒**，六次首次输出节省约 0.550–0.646 秒。此处的 CPU 首次输出时间已经包括可能的惰性触页。CPU 结果只作为 GPU 完整流程试验依据。 [Meta 证据](../raw/checkpoint-audit.json) · [直接赋值证据](../raw/checkpoint-direct_assign.json) · [装载方式参考](https://docs.pytorch.org/tutorials/recipes/recipes/module_load_state_dict_tips.html)

## RTX 4090　模型先就绪与整链交付

以三个新开发组、24 个组成进行真正冷启动配对。两臂均为固定共享快版的三候选、三个 B3 槽。唯一变化为权重恢复方式。72/72 条生成请求字段、随机带和全部 CIF 摘要（包括双方无 CIF 的状态）一致。每组合理、唯一与属性命中数量相等。

| 组 | 模型启动节省 s | 首条 B3 入队节省 s | 完整 D4 固定／新 s | 完整吞吐变化 |
| --- | ---: | ---: | ---: | ---: |
| A | +0.583 | −0.049 | 12.234／12.329 | −0.77% |
| B | +0.580 | +0.016 | 12.253／12.338 | −0.69% |
| C | +0.584 | −0.010 | 11.582／10.338 | +12.02% |

典型的 0.58 秒模型准备收益几乎没有传到首个 B3。A 组第一次原生请求的等待加服务从约 0.139 秒变为 0.726 秒。B 组相应从约 0.127 秒变为 0.668 秒。计时包括原生进程就绪等待，不能称单次解析算法慢了同样的量。C 组较早完成的最后 B3 不能仅由权重恢复解释。当前版本没有稳定端到端增益，保留等价加载模块及阶段证据。 [逐组证据](../raw/audit-live.json) · [实验协议](../config/live-protocol.md)

```bash
exp=work/innovation-research/experiments/innovation2-cross-wave5
py=slices-inverse-generation/.venv-gpu/bin/python
env CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  "$py" -B "$exp/src/checkpoint.py" --against meta_assign
env CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  "$py" -B "$exp/src/checkpoint.py" --against direct_assign
python3 -B "$exp/src/audit_live.py"
```
