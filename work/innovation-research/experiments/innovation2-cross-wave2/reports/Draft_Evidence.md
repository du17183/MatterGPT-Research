# 精确草稿的 CPU 轮次审计

**当前证据不足以将精确草稿单独放行。** 384 条 Q01 候选按块交叉核对。另取 Q07 开发集 24 个不同组成、144 条候选，检索库仅用 Q01。保留了一条按原预算结束的 LENGTH_LIMIT 轨迹。每个真实词元用冻结 C2 规则核对。正式六组资料只用于读取原有计时包络。

每次离线模拟先按当前可见词元草拟，再读取归档目标采样。逐词命中就保留草稿，首次失配就保留目标真实词元并从新前缀继续。全段匹配时假设同一验证可额外采下一词。六条候选中最长的实际轮数作为该池乐观批轮数。作为条件性轮次估算，它假定六条序列可以独立推进，块验证无需比单 Token 付更高延迟，额外 draft、cache 与 GPU 数值一致性均需实测。

| 草稿 | Q01 开发轮次减少 | Q07 开发轮次减少 |
| --- | ---: | ---: |
| C2 仅允许一个合法动作 | 0.00% | 0.06% |
| 原始后缀检索，8 步 | 40.69% | 32.41% |
| 语法状态＋短后缀，8 步 | 27.59% | 18.12% |
| 当前端点＋边后缀，8 步 | 43.31% | 30.31% |
| 直接复制上一周期边，8 步 | **45.69%** | **45.22%** |

另有 2 步、4 步对照。Q07 的边状态检索甚至低于原始后缀检索。免训练前边复制优于三种带历史索引比较的候选。历史正式 B 组在原交付计数下需要约 67% 的已观察解码区间完全进入墙钟节省才能过线，压力 J 块在保持原交付时去掉整个实测解码区间也不足。45.22% 是开发组的轮次比例，不能当成 B 组或任意组的真实 GPU 提速。未启动新草稿 GPU 原型。 [逐池和逐方法统计](../raw/draft-replay.json) · [计时基准](../../innovation2-cross-domain/reports/Cross_Domain_Decision.md) · [REST](https://aclanthology.org/2024.naacl-long.88/)

从工作区根目录复现。

```bash
env CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  slices-inverse-generation/.venv-gpu/bin/python -B \
  work/innovation-research/experiments/innovation2-cross-wave2/src/draft_replay.py
```
